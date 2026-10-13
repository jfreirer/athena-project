import { useMutation, useQueryClient } from '@tanstack/react-query'

import { membersKeys } from '@/hooks/queries/members/members.keys'
import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { teamsService } from '@/services/teams/teams.service'
import type { TeamInput } from '@/services/teams/teams.types'
import { teamsKeys } from './teams.keys'

const TEAM_NOT_FOUND = 'El equipo ya no existe. Recarga la página.'

/** Team list, KPIs and the teams shown in member details depend on every team change. */
function useInvalidateTeamLists() {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()

  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: teamsKeys.lists() }),
      queryClient.invalidateQueries({ queryKey: teamsKeys.stats(organizationId) }),
      queryClient.invalidateQueries({ queryKey: membersKeys.details() }),
    ])
}

export function useCreateTeam() {
  const invalidateLists = useInvalidateTeamLists()

  return useMutation({
    mutationFn: teamsService.createTeam,
    // The team form dialog shows its own errors
    meta: { inlineErrors: true },
    onSuccess: invalidateLists,
  })
}

export function useUpdateTeam() {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const invalidateLists = useInvalidateTeamLists()

  return useMutation({
    mutationFn: ({ teamId, input }: { teamId: string; input: Partial<TeamInput> }) =>
      teamsService.updateTeam(teamId, input),
    meta: { inlineErrors: true },
    onSuccess: (team) => {
      queryClient.setQueryData(teamsKeys.detail(organizationId, team.id), team)
      return invalidateLists()
    },
  })
}

export function useDeleteTeam() {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const invalidateLists = useInvalidateTeamLists()

  return useMutation({
    mutationFn: (teamId: string) => teamsService.deleteTeam(teamId),
    meta: { errorMessages: { 404: TEAM_NOT_FOUND } },
    onSuccess: (_, teamId) => {
      // Drop it instead of refetching: it would answer 404
      queryClient.removeQueries({ queryKey: teamsKeys.detail(organizationId, teamId) })
      return invalidateLists()
    },
  })
}

/** Member changes affect the team's members, the team sizes and "members without team". */
function useInvalidateTeamMembers() {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const invalidateLists = useInvalidateTeamLists()

  return (teamId: string) =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: teamsKeys.members(organizationId, teamId) }),
      invalidateLists(),
    ])
}

export function useAddTeamMember() {
  const invalidateMembers = useInvalidateTeamMembers()

  return useMutation({
    mutationFn: ({ teamId, userId }: { teamId: string; userId: string }) =>
      teamsService.addTeamMember(teamId, userId),
    meta: {
      errorMessages: {
        404: TEAM_NOT_FOUND,
        409: 'Esa persona ya pertenece al equipo.',
        422: 'Esa persona ya no pertenece a la organización.',
      },
    },
    onSuccess: (_, { teamId }) => invalidateMembers(teamId),
  })
}

export function useRemoveTeamMember() {
  const invalidateMembers = useInvalidateTeamMembers()

  return useMutation({
    mutationFn: ({ teamId, userId }: { teamId: string; userId: string }) =>
      teamsService.removeTeamMember(teamId, userId),
    meta: { errorMessages: { 404: 'Esa persona ya no pertenece al equipo.' } },
    onSuccess: (_, { teamId }) => invalidateMembers(teamId),
  })
}
