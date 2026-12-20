export type DocumentScope = 'organization' | 'project' | 'task'
/** `not_indexed`: uploaded, waiting for an admin to index it (Indexación screen). */
export type VersionStatus = 'not_indexed' | 'pending' | 'processing' | 'indexed' | 'failed'

interface UserRefDto {
  user_id: string
  email: string
  full_name: string | null
}

export interface DocumentVersionDto {
  document_version_id: string
  version_number: number
  original_filename: string
  mime_type: string
  size_bytes: number
  checksum_sha256: string
  status: VersionStatus
  indexed_at: string | null
  created_by: UserRefDto | null
  created_at: string
}

export interface DocumentDto {
  document_id: string
  scope: DocumentScope
  project_id: string | null
  task_id: string | null
  project_key: string | null
  task_identifier: string | null
  folder_id: string | null
  title: string
  description: string | null
  current_version: DocumentVersionDto | null
  indexed_version_id: string | null
  excluded: boolean
  created_by: UserRefDto | null
  updated_by: UserRefDto | null
  created_at: string
  updated_at: string
}

/** `DocumentStatsRead` in the rag API. */
export interface DocumentStatsDto {
  documents: number
  folders: number
  size_bytes: number
  versions: number
  indexed: number
  not_indexed: number
  in_progress: number
  failed: number
  excluded: number
  recent: number
  recent_days: number
  last_updated_at: string | null
}

export interface DocumentStats {
  documents: number
  folders: number
  /** Latest version of every document. */
  sizeBytes: number
  /** Versions kept in the history, the latest ones included. */
  versions: number
  /** Searchable (processed). */
  indexed: number
  /** Uploaded, waiting for an admin to index them. */
  notIndexed: number
  inProgress: number
  failed: number
  /** Kept out of the index by an admin. */
  excluded: number
  /** Uploaded in the last `recentDays` days. */
  recent: number
  recentDays: number
  lastUpdatedAt: string | null
}

export interface FolderDto {
  folder_id: string
  project_id: string | null
  parent_id: string | null
  name: string
  created_at: string
  updated_at: string
}

export interface DocumentVersion {
  id: string
  number: number
  filename: string
  mimeType: string
  sizeBytes: number
  status: VersionStatus
  createdBy: string | null
  createdAt: string
}

export interface DocumentItem {
  id: string
  scope: DocumentScope
  projectId: string | null
  taskId: string | null
  /** Codes of where it lives ("ATH", "ATH-12"): none for what is not in a project (or task). */
  projectKey: string | null
  taskIdentifier: string | null
  folderId: string | null
  title: string
  description: string | null
  currentVersion: DocumentVersion | null
  /** The version searches use (null: not indexed yet). */
  indexedVersionId: string | null
  /** Kept out of the index by an admin (itself, its task or its project). */
  excluded: boolean
  updatedBy: string | null
  updatedAt: string
}

export interface Folder {
  id: string
  projectId: string | null
  parentId: string | null
  name: string
}

/** Where documents live: the organization, a project or a task. */
export type DocumentContainer =
  | { scope: 'organization' }
  | { scope: 'project'; projectId: string }
  | { scope: 'task'; projectId: string; taskId: string }

/**
 * What a list (or its figures) is about. A node of the tree lists everything it contains,
 * subfolders included, unless `here`: only what is directly in it.
 * - `all`: the organization, its projects and its tasks together; `scopes` narrows it;
 * - `projects`: the documents of the projects and of their tasks;
 * - `project`: those of one project and of its tasks (which have no folder), or of one of its
 *   folders;
 * - `container`: those of the container itself (the organization on its page, the project on
 *   its own), or of one of its folders.
 */
export type DocumentView =
  | { kind: 'all'; scopes?: DocumentScope[] }
  | { kind: 'projects' }
  | { kind: 'project'; projectId: string; folderId: string | null; here: boolean }
  | { kind: 'container'; folderId: string | null; here: boolean }

export type DocumentSortField = 'title' | 'updated_at'

export interface DocumentFilters {
  /** Text in the title, description, file name or code of the project or task. */
  search?: string
  view: DocumentView
  sort?: DocumentSortField
  page: number
  pageSize: number
}

/** `DocumentCountsRead` in the rag API. */
export interface DocumentCountsDto {
  total: number
  organization: number
  projects: Record<string, number>
  folders: Record<string, number>
}

/** How many documents each node of the tree holds. */
export interface DocumentCounts {
  total: number
  organization: number
  /** By project id, the documents of its tasks included. */
  projects: Record<string, number>
  /** By folder id, only what is directly in it. */
  folders: Record<string, number>
}

export interface DocumentUploadInput {
  /** Where it goes, when it is not the container of the hook (the page chooses). */
  container?: DocumentContainer
  file: File
  title?: string
  description?: string
  folderId?: string | null
}

export interface DocumentUpdateInput {
  title?: string
  description?: string | null
  folderId?: string | null
}

/** Being processed (text extraction and embeddings) by the worker. Excluded documents never are. */
export const isProcessing = (document: DocumentItem) =>
  !document.excluded &&
  (document.currentVersion?.status === 'pending' || document.currentVersion?.status === 'processing')

export const MAX_UPLOAD_MB = 50
export const ACCEPTED_FILES = '.pdf,.docx,.xlsx,.pptx,.md,.markdown,.txt,.csv'
