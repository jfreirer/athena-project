import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import { getErrorMessage } from '@/lib/http/error-message'
import type { PageDto } from '@/lib/http/pagination'
import type {
  DocumentContainer,
  DocumentDto,
  DocumentFilters,
  DocumentItem,
  DocumentUpdateInput,
  DocumentUploadInput,
  DocumentVersion,
  DocumentVersionDto,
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

/** Documents shown at once (folders keep lists short). */
export const DOCUMENTS_PAGE_SIZE = 100

export const documentsService = {
  async list(container: DocumentContainer, filters: DocumentFilters) {
    const params: Record<string, string | number | boolean | undefined> = {
      scope: container.scope,
      page_size: DOCUMENTS_PAGE_SIZE,
      sort: 'title',
      search: filters.search || undefined,
    }
    if (container.scope !== 'organization') params.project_id = container.projectId
    if (container.scope === 'task') params.task_id = container.taskId
    else if (!filters.search) {
      // Browsing a folder; a search looks in every folder
      if (filters.folderId) params.folder_id = filters.folderId
      else params.root_only = true
    }
    const page = await ragApiClient.get<PageDto<DocumentDto>>('/documents', { params })
    return { items: page.items.map(toDocument), total: page.total }
  },

  /** Every document of a container, folders included (for the counter of a tab). */
  async count(container: DocumentContainer) {
    const params: Record<string, string | number> = { scope: container.scope, page_size: 1 }
    if (container.scope !== 'organization') params.project_id = container.projectId
    if (container.scope === 'task') params.task_id = container.taskId
    const page = await ragApiClient.get<PageDto<DocumentDto>>('/documents', { params })
    return page.total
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

  /** Opens the file in a new tab through a temporary link. */
  async download(documentId: string, versionId?: string) {
    const path = versionId
      ? `/documents/${documentId}/versions/${versionId}/download`
      : `/documents/${documentId}/download`
    const link = await ragApiClient.get<{ url: string }>(path, { params: { redirect: false } })
    window.open(link.url, '_blank', 'noopener')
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
