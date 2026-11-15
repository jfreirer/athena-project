import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { localToday } from '@/lib/format'
import type { PageRequest } from '@/lib/http/pagination'
import { homeService } from '@/services/home/home.service'
import type { HomeTasksRequest } from '@/services/home/home.types'
import { homeKeys } from './home.keys'

/** Figures of the current user: unfinished, overdue and upcoming tasks, projects, time. */
export function useHomeSummary() {
  const organizationId = useActiveOrganizationId()
  const today = localToday()

  return useQuery({
    queryKey: homeKeys.summary(organizationId, today),
    queryFn: ({ signal }) => homeService.getSummary(today, signal),
    enabled: !!organizationId,
  })
}

/** Tasks assigned to the current user in any project, closest due date first. */
export function useHomeTasks(request: HomeTasksRequest) {
  const organizationId = useActiveOrganizationId()
  const today = localToday()

  return useQuery({
    queryKey: homeKeys.tasks(organizationId, today, request),
    queryFn: ({ signal }) => homeService.getTasks(today, request, signal),
    enabled: !!organizationId,
    // Keep the rows on screen while the tab or the page size changes. The key includes
    // the organization, so this never mixes tenants
    placeholderData: keepPreviousData,
  })
}

/** Projects the current user is a member of. */
export function useHomeProjects(request: PageRequest) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: homeKeys.projects(organizationId, request),
    queryFn: ({ signal }) => homeService.getProjects(request, signal),
    enabled: !!organizationId,
  })
}

/** Latest comments and changes in the projects the current user can see. */
export function useHomeActivity(request: PageRequest) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: homeKeys.activity(organizationId, request),
    queryFn: ({ signal }) => homeService.getActivity(request, signal),
    enabled: !!organizationId,
  })
}
