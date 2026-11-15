import { useMutation, useQueryClient } from '@tanstack/react-query'

import { homeKeys } from '@/hooks/queries/home/home.keys'
import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { projectsService } from '@/services/projects/projects.service'
import type { ProjectRole, ProjectUpdateInput } from '@/services/projects/projects.types'
import { projectsKeys } from './projects.keys'

const PROJECT_NOT_FOUND = 'El proyecto ya no existe o ya no tienes acceso. Recarga la página.'

/** Member counts and the user's role shown in the list depend on every project change. */
function useInvalidateProjectLists() {
  const queryClient = useQueryClient()
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: projectsKeys.lists() }),
      // My projects, and the projects and tasks counted on the home page
      queryClient.invalidateQueries({ queryKey: homeKeys.all }),
    ])
}

export function useCreateProject() {
  const invalidateLists = useInvalidateProjectLists()

  return useMutation({
    mutationFn: projectsService.createProject,
    // The project form panel shows its own errors
    meta: { inlineErrors: true },
    onSuccess: invalidateLists,
  })
}

export function useUpdateProject() {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const invalidateLists = useInvalidateProjectLists()

  return useMutation({
    mutationFn: ({ projectId, input }: { projectId: string; input: ProjectUpdateInput }) =>
      projectsService.updateProject(projectId, input),
    meta: { inlineErrors: true },
    onSuccess: (project) => {
      queryClient.setQueryData(projectsKeys.detail(organizationId, project.id), project)
      return invalidateLists()
    },
  })
}

export function useDeleteProject() {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const invalidateLists = useInvalidateProjectLists()

  return useMutation({
    mutationFn: (projectId: string) => projectsService.deleteProject(projectId),
    meta: { errorMessages: { 404: PROJECT_NOT_FOUND } },
    onSuccess: (_, projectId) => {
      // Drop it instead of refetching: it would answer 404
      queryClient.removeQueries({ queryKey: projectsKeys.detail(organizationId, projectId) })
      return invalidateLists()
    },
  })
}

/**
 * Member changes affect the project's members, the member counts and, when the
 * current user changes its own membership, its role in the project (detail and list).
 */
function useInvalidateProjectMembers() {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const invalidateLists = useInvalidateProjectLists()

  return (projectId: string) =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: projectsKeys.detail(organizationId, projectId) }),
      invalidateLists(),
    ])
}

export function useAddProjectMember() {
  const invalidateMembers = useInvalidateProjectMembers()

  return useMutation({
    mutationFn: ({
      projectId,
      userId,
      role,
    }: {
      projectId: string
      userId: string
      role: ProjectRole
    }) => projectsService.addProjectMember(projectId, userId, role),
    meta: {
      errorMessages: {
        404: PROJECT_NOT_FOUND,
        409: 'Esa persona ya participa en el proyecto.',
        422: 'Esa persona ya no pertenece a la organización.',
      },
    },
    onSuccess: (_, { projectId }) => invalidateMembers(projectId),
  })
}

export function useChangeProjectMemberRole() {
  const invalidateMembers = useInvalidateProjectMembers()

  return useMutation({
    mutationFn: ({
      projectId,
      userId,
      role,
    }: {
      projectId: string
      userId: string
      role: ProjectRole
    }) => projectsService.changeProjectMemberRole(projectId, userId, role),
    meta: { errorMessages: { 404: 'Esa persona ya no participa en el proyecto.' } },
    onSuccess: (_, { projectId }) => invalidateMembers(projectId),
  })
}

export function useRemoveProjectMember() {
  const invalidateMembers = useInvalidateProjectMembers()
  const invalidateLists = useInvalidateProjectLists()

  return useMutation({
    mutationFn: ({
      projectId,
      userId,
    }: {
      projectId: string
      userId: string
      /**
       * The current user leaves a project it can only see as a member: don't refetch
       * the project (it would answer 404), the caller navigates away instead.
       */
      losesAccess?: boolean
    }) => projectsService.removeProjectMember(projectId, userId),
    meta: { errorMessages: { 404: 'Esa persona ya no participa en el proyecto.' } },
    onSuccess: (_, { projectId, losesAccess }) =>
      losesAccess ? invalidateLists() : invalidateMembers(projectId),
  })
}
