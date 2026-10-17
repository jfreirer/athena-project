import { projectsKeys } from '@/hooks/queries/projects/projects.keys'

/** Under the project's detail key: removed with the project, like its tasks. */
export const workflowsKeys = {
  detail: (organizationId: string | null, projectId: string) =>
    [...projectsKeys.detail(organizationId, projectId), 'workflow'] as const,
}
