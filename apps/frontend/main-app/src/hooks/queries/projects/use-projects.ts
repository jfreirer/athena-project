import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { projectsService, type ProjectsRequest } from '@/services/projects/projects.service'
import { projectsKeys } from './projects.keys'

/**
 * One page of the projects the current user can see in the active organization:
 * all of them for organization admins, only their own for everybody else.
 */
export function useProjects(request: ProjectsRequest, options?: { enabled?: boolean }) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: projectsKeys.list(organizationId, request),
    queryFn: ({ signal }) => projectsService.getProjects(request, signal),
    enabled: !!organizationId && (options?.enabled ?? true),
    // Keep the current page on screen while the next one loads, but never across organizations
    placeholderData: (previous, previousQuery) =>
      previousQuery?.queryKey[2] === organizationId ? previous : undefined,
  })
}
