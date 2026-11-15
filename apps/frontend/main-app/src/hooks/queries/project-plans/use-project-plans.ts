import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { projectsKeys } from '@/hooks/queries/projects/projects.keys'
import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { projectPlansService } from '@/services/project-plans/project-plans.service'
import { isGenerating, type PlanInput } from '@/services/project-plans/project-plans.types'

const draftsKey = (organizationId: string | null) =>
  ['organizations', organizationId, 'project-plan-drafts'] as const
const draftKey = (organizationId: string | null, draftId: string) =>
  [...draftsKey(organizationId), draftId] as const

/**
 * Proposals the user left open, to resume them. Optional: if rag-api is down the
 * list is simply empty (no retries, no error).
 */
export function useOpenProjectPlanDrafts(enabled: boolean) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: [...draftsKey(organizationId), 'open'],
    queryFn: projectPlansService.listOpen,
    enabled,
    retry: false,
    refetchInterval: (query) => (query.state.data?.some(isGenerating) ? 3000 : false),
  })
}

function useInvalidateDrafts() {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  return () => queryClient.invalidateQueries({ queryKey: draftsKey(organizationId) })
}

/** A draft; polled every 2 seconds while the worker generates it. */
export function useProjectPlanDraft(draftId: string) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: draftKey(organizationId, draftId),
    queryFn: () => projectPlansService.get(draftId),
    refetchInterval: (query) => (query.state.data && isGenerating(query.state.data) ? 2000 : false),
  })
}

export function useCreateProjectPlanDraft() {
  const invalidate = useInvalidateDrafts()
  return useMutation({
    mutationFn: projectPlansService.create,
    meta: { inlineErrors: true },
    onSuccess: invalidate,
  })
}

export function useDiscardProjectPlanDraft() {
  const invalidate = useInvalidateDrafts()
  return useMutation({ mutationFn: projectPlansService.discard, onSuccess: invalidate })
}

/** Creates the project with its planning, then marks the draft as applied (best effort). */
export function useApplyProjectPlan(draftId: string) {
  const queryClient = useQueryClient()
  const invalidateDrafts = useInvalidateDrafts()
  return useMutation({
    mutationFn: async (plan: PlanInput) => {
      const project = await projectPlansService.apply(plan)
      // The project already exists: a failure here only affects the draft's metrics
      await projectPlansService.markApplied(draftId, project.project_id, plan).catch(() => {})
      return project
    },
    meta: { inlineErrors: true },
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: projectsKeys.lists() }),
        invalidateDrafts(),
      ]),
  })
}
