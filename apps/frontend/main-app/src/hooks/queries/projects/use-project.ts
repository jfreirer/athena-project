import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { projectsService } from '@/services/projects/projects.service'
import { projectsKeys } from './projects.keys'

/**
 * A project of the active organization, with the current user's role in it.
 * 404 if it belongs to another organization, was deleted or the user cannot see it.
 */
export function useProject(projectId: string) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: projectsKeys.detail(organizationId, projectId),
    queryFn: ({ signal }) => projectsService.getProject(projectId, signal),
    enabled: !!organizationId,
  })
}
