import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { documentsService } from '@/services/documents/documents.service'
import {
  isProcessing,
  type DocumentContainer,
  type DocumentFilters,
  type DocumentUpdateInput,
  type DocumentUploadInput,
} from '@/services/documents/documents.types'

const documentsKeys = {
  all: (organizationId: string | null) => ['organizations', organizationId, 'documents'] as const,
  list: (organizationId: string | null, container: DocumentContainer, filters: DocumentFilters) =>
    [...documentsKeys.all(organizationId), 'list', container, filters] as const,
  count: (organizationId: string | null, container: DocumentContainer | null) =>
    [...documentsKeys.all(organizationId), 'count', container] as const,
  versions: (organizationId: string | null, documentId: string) =>
    [...documentsKeys.all(organizationId), 'versions', documentId] as const,
  folders: (organizationId: string | null, projectId: string | null) =>
    [...documentsKeys.all(organizationId), 'folders', projectId] as const,
}

/** Documents of a container; refetched every 5 s while some is being processed. */
export function useDocuments(container: DocumentContainer, filters: DocumentFilters) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: documentsKeys.list(organizationId, container, filters),
    queryFn: () => documentsService.list(container, filters),
    refetchInterval: (query) => (query.state.data?.items.some(isProcessing) ? 5000 : false),
  })
}

/**
 * How many documents a container has, whatever the folder: the counter of its tab.
 * `null`: the container is not known yet (nothing is requested).
 */
export function useDocumentCount(container: DocumentContainer | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: documentsKeys.count(organizationId, container),
    queryFn: () => documentsService.count(container!),
    enabled: !!organizationId && container !== null,
  })
}

export function useDocumentVersions(documentId: string | null) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: documentsKeys.versions(organizationId, documentId ?? ''),
    queryFn: () => documentsService.versions(documentId!),
    enabled: documentId !== null,
  })
}

export function useFolders(projectId: string | null, enabled = true) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: documentsKeys.folders(organizationId, projectId),
    queryFn: () => documentsService.folders(projectId),
    enabled,
  })
}

/** Every document and folder query of the organization: lists are cheap to refetch. */
function useInvalidateDocuments() {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  return () => queryClient.invalidateQueries({ queryKey: documentsKeys.all(organizationId) })
}

/** Errors are shown by the caller (dialogs). */
export function useDocumentMutations(container: DocumentContainer) {
  const invalidate = useInvalidateDocuments()
  const options = { meta: { inlineErrors: true }, onSuccess: invalidate }
  return {
    upload: useMutation({
      mutationFn: (input: DocumentUploadInput) => documentsService.upload(container, input),
      ...options,
    }),
    uploadVersion: useMutation({
      mutationFn: ({ documentId, file }: { documentId: string; file: File }) =>
        documentsService.uploadVersion(documentId, file),
      ...options,
    }),
    update: useMutation({
      mutationFn: ({ documentId, input }: { documentId: string; input: DocumentUpdateInput }) =>
        documentsService.update(documentId, input),
      ...options,
    }),
    remove: useMutation({ mutationFn: documentsService.remove, ...options }),
    download: useMutation({
      mutationFn: ({ documentId, versionId }: { documentId: string; versionId?: string }) =>
        documentsService.download(documentId, versionId),
    }),
    createFolder: useMutation({ mutationFn: documentsService.createFolder, ...options }),
    updateFolder: useMutation({
      mutationFn: ({ folderId, input }: { folderId: string; input: { name?: string; parentId?: string | null } }) =>
        documentsService.updateFolder(folderId, input),
      ...options,
    }),
    removeFolder: useMutation({ mutationFn: documentsService.removeFolder, ...options }),
  }
}
