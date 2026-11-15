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

export interface DocumentFilters {
  search?: string
  /** A folder; null: outside folders (top level). Ignored for task documents. */
  folderId?: string | null
}

export interface DocumentUploadInput {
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
