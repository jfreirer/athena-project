import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import { getErrorMessage } from '@/lib/http/error-message'
import { toPage, type PageDto } from '@/lib/http/pagination'
import type {
  DocumentContainer,
  DocumentDto,
  DocumentCounts,
  DocumentCountsDto,
  DocumentFilters,
  DocumentItem,
  DocumentStats,
  DocumentStatsDto,
  DocumentUpdateInput,
  DocumentUploadInput,
  DocumentVersion,
  DocumentVersionDto,
  DocumentView,
  Folder,
  FolderDto,
} from './documents.types'

const userName = (user: { full_name: string | null; email: string } | null) =>
  user ? user.full_name || user.email : null

function toVersion(dto: DocumentVersionDto): DocumentVersion {
  return {
    id: dto.document_version_id,
    number: dto.version_number,
    filename: dto.original_filename,
    mimeType: dto.mime_type,
    sizeBytes: dto.size_bytes,
    status: dto.status,
    createdBy: userName(dto.created_by),
    createdAt: dto.created_at,
  }
}

function toDocument(dto: DocumentDto): DocumentItem {
  return {
    id: dto.document_id,
    scope: dto.scope,
    projectId: dto.project_id,
    taskId: dto.task_id,
    projectKey: dto.project_key,
    taskIdentifier: dto.task_identifier,
    folderId: dto.folder_id,
    title: dto.title,
    description: dto.description,
    currentVersion: dto.current_version && toVersion(dto.current_version),
    indexedVersionId: dto.indexed_version_id,
    excluded: dto.excluded,
    updatedBy: userName(dto.updated_by),
    updatedAt: dto.updated_at,
  }
}

const toFolder = (dto: FolderDto): Folder => ({
  id: dto.folder_id,
  projectId: dto.project_id,
  parentId: dto.parent_id,
  name: dto.name,
})

type Params = Record<string, string | number | boolean | string[] | undefined>

/** The filters of a view, the same for a list and for its figures. */
function viewParams(container: DocumentContainer, view: DocumentView): Params {
  const params: Params = {}
  // The folder of a node: its documents and, unless `here`, those of the folders below it
  const inFolder = (folderId: string | null, here: boolean) => {
    if (folderId) {
      params.folder_id = folderId
      if (!here) params.subfolders = true
    } else if (here) {
      params.root_only = true
    }
  }
  switch (view.kind) {
    case 'all':
      // Every level, whatever the folder: all of them unless some were chosen
      if (view.scopes?.length) params.scope = view.scopes
      break
    case 'projects':
      params.scope = ['project', 'task']
      break
    case 'project':
      // Its own documents and those of its tasks (they have no folder)
      params.project_id = view.projectId
      inFolder(view.folderId, view.here)
      break
    case 'container':
      params.scope = container.scope
      if (container.scope !== 'organization') params.project_id = container.projectId
      if (container.scope === 'task') params.task_id = container.taskId
      else inFolder(view.folderId, view.here)
      break
  }
  return params
}

export const documentsService = {
  async list(container: DocumentContainer, filters: DocumentFilters) {
    const params: Params = {
      ...viewParams(container, filters.view),
      page: filters.page,
      page_size: filters.pageSize,
      // The most recently modified first, or by title
      sort: filters.sort ?? 'title',
      order: filters.sort === 'updated_at' ? 'desc' : undefined,
      search: filters.search || undefined,
    }
    const page = await ragApiClient.get<PageDto<DocumentDto>>('/documents', { params })
    return toPage(page, toDocument)
  },

  /** Every document of a container, folders included (for the counter of a tab). */
  async count(container: DocumentContainer) {
    const params: Record<string, string | number> = { scope: container.scope, page_size: 1 }
    if (container.scope !== 'organization') params.project_id = container.projectId
    if (container.scope === 'task') params.task_id = container.taskId
    const page = await ragApiClient.get<PageDto<DocumentDto>>('/documents', { params })
    return page.total
  },

  /** Figures of the documents of a view (not just the first page of the list). */
  async stats(
    container: DocumentContainer,
    view: DocumentView,
    signal?: AbortSignal,
  ): Promise<DocumentStats> {
    const dto = await ragApiClient.get<DocumentStatsDto>('/documents/stats', {
      params: viewParams(container, view),
      signal,
    })
    return {
      documents: dto.documents,
      folders: dto.folders,
      sizeBytes: dto.size_bytes,
      versions: dto.versions,
      indexed: dto.indexed,
      notIndexed: dto.not_indexed,
      inProgress: dto.in_progress,
      failed: dto.failed,
      excluded: dto.excluded,
      recent: dto.recent,
      recentDays: dto.recent_days,
      lastUpdatedAt: dto.last_updated_at,
    }
  },

  /** How many documents each node of the tree holds (what the user sees). */
  async counts(signal?: AbortSignal): Promise<DocumentCounts> {
    const dto = await ragApiClient.get<DocumentCountsDto>('/documents/counts', { signal })
    return dto
  },

  async upload(container: DocumentContainer, input: DocumentUploadInput) {
    const form = new FormData()
    form.append('file', input.file)
    form.append('scope', container.scope)
    if (container.scope === 'project') form.append('project_id', container.projectId)
    if (container.scope === 'task') form.append('task_id', container.taskId)
    if (input.folderId) form.append('folder_id', input.folderId)
    if (input.title?.trim()) form.append('title', input.title.trim())
    if (input.description?.trim()) form.append('description', input.description.trim())
    return toDocument(await ragApiClient.post<DocumentDto>('/documents', form))
  },

  async uploadVersion(documentId: string, file: File) {
    const form = new FormData()
    form.append('file', file)
    return toDocument(await ragApiClient.post<DocumentDto>(`/documents/${documentId}/versions`, form))
  },

  async update(documentId: string, input: DocumentUpdateInput) {
    const body: Record<string, unknown> = {}
    if (input.title !== undefined) body.title = input.title
    if (input.description !== undefined) body.description = input.description
    if (input.folderId !== undefined) body.folder_id = input.folderId
    return toDocument(await ragApiClient.patch<DocumentDto>(`/documents/${documentId}`, body))
  },

  remove: (documentId: string) => ragApiClient.delete<void>(`/documents/${documentId}`),

  async versions(documentId: string) {
    const dtos = await ragApiClient.get<DocumentVersionDto[]>(`/documents/${documentId}/versions`)
    return dtos.map(toVersion)
  },

  /** Opens the file in a new tab through a temporary link. `page` opens a PDF at that page. */
  async download(documentId: string, versionId?: string, page?: number) {
    const path = versionId
      ? `/documents/${documentId}/versions/${versionId}/download`
      : `/documents/${documentId}/download`
    const link = await ragApiClient.get<{ url: string }>(path, { params: { redirect: false } })
    window.open(page ? `${link.url}#page=${page}` : link.url, '_blank', 'noopener')
  },

  async folders(projectId: string | null) {
    const dtos = await ragApiClient.get<FolderDto[]>('/folders', {
      params: { project_id: projectId ?? undefined },
    })
    return dtos.map(toFolder)
  },

  createFolder: async (input: { name: string; projectId: string | null; parentId: string | null }) =>
    toFolder(
      await ragApiClient.post<FolderDto>('/folders', {
        name: input.name,
        project_id: input.projectId,
        parent_id: input.parentId,
      }),
    ),

  updateFolder: async (folderId: string, input: { name?: string; parentId?: string | null }) => {
    const body: Record<string, unknown> = {}
    if (input.name !== undefined) body.name = input.name
    if (input.parentId !== undefined) body.parent_id = input.parentId
    return toFolder(await ragApiClient.patch<FolderDto>(`/folders/${folderId}`, body))
  },

  removeFolder: (folderId: string) => ragApiClient.delete<void>(`/folders/${folderId}`),
}

export function getDocumentErrorMessage(error: unknown) {
  return getErrorMessage(error, {
    409: 'El fichero es igual que la versión actual.',
    413: 'El fichero es demasiado grande (máximo 50 MB).',
    415: 'Tipo de fichero no admitido (o la extensión no corresponde al contenido). Se admiten PDF, Word, Excel, PowerPoint, Markdown, texto y CSV.',
    422: 'El fichero está vacío o los datos no son válidos.',
  })
}

export function getFolderErrorMessage(error: unknown) {
  return getErrorMessage(error, {
    409: 'Ya hay una carpeta con ese nombre aquí, o la carpeta no está vacía.',
  })
}
