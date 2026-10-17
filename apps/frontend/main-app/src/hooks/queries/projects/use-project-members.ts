import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { projectsService } from '@/services/projects/projects.service'
import { projectsKeys } from './projects.keys'

/** Every member of a project of the active organization, with their project role. */
export function useProjectMembers(projectId: string, options?: { enabled?: boolean }) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: projectsKeys.members(organizationId, projectId),
    queryFn: ({ signal }) => projectsService.getProjectMembers(projectId, signal),
    enabled: !!organizationId && (options?.enabled ?? true),
  })
}
