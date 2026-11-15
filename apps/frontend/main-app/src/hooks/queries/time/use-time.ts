import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { homeKeys } from '@/hooks/queries/home/home.keys'
import { tasksKeys } from '@/hooks/queries/tasks/tasks.keys'
import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { timeService } from '@/services/time/time.service'
import type { TimeEntryInput, TimeRange } from '@/services/time/time.types'
import { timeKeys } from './time.keys'

/** Entries of a task and of everything below it, with their total. */
export function useTaskTime(projectId: string, number: number) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: timeKeys.task(organizationId, projectId, number),
    queryFn: ({ signal }) => timeService.getTaskTime(projectId, number, signal),
    enabled: !!organizationId,
  })
}

/** Time report of the project in a period. */
export function useTimeReport(projectId: string, range: TimeRange) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: timeKeys.report(organizationId, projectId, range),
    queryFn: ({ signal }) => timeService.getReport(projectId, range, signal),
    enabled: !!organizationId,
    placeholderData: keepPreviousData,
  })
}

/** Logged time shows up in the entries, the task totals (and its parents') and the report. */
function useInvalidateTime(projectId: string) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: tasksKeys.all(organizationId, projectId) }),
      // The hours of the week on the home page
      queryClient.invalidateQueries({ queryKey: homeKeys.all }),
    ])
}

const ERRORS = {
  403: 'Solo su autor o un administrador del proyecto puede cambiar este registro.',
  404: 'El registro o la tarea ya no existen. Recarga la página.',
}

/** Errors are shown by the caller (the entry form panel). */
export function useLogTime(projectId: string) {
  const invalidate = useInvalidateTime(projectId)
  return useMutation({
    mutationFn: ({ number, input }: { number: number; input: TimeEntryInput }) =>
      timeService.logTime(projectId, number, input),
    meta: { inlineErrors: true },
    onSuccess: invalidate,
  })
}

export function useUpdateTimeEntry(projectId: string) {
  const invalidate = useInvalidateTime(projectId)
  return useMutation({
    mutationFn: ({ entryId, input }: { entryId: string; input: Partial<TimeEntryInput> }) =>
      timeService.updateEntry(projectId, entryId, input),
    meta: { inlineErrors: true },
    onSuccess: invalidate,
  })
}

export function useDeleteTimeEntry(projectId: string) {
  const invalidate = useInvalidateTime(projectId)
  return useMutation({
    mutationFn: (entryId: string) => timeService.deleteEntry(projectId, entryId),
    meta: { errorMessages: ERRORS },
    onSuccess: invalidate,
  })
}

export const TIME_ERROR_MESSAGES = {
  ...ERRORS,
  422: 'Los datos no son válidos: la duración va de 1 minuto a 24 horas y la fecha no puede ser futura.',
}
