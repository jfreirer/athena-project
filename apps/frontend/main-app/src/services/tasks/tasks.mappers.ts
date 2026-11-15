import { localToday } from '@/lib/format'
import type { StatusCategory } from '@/services/workflows/workflows.types'
import type { BugResolution, BugSeverity, TaskPriority, TaskSortField, TaskType, TaskUser } from './tasks.types'

/** From most to least urgent. */
export const TASK_PRIORITIES: TaskPriority[] = ['urgent', 'high', 'medium', 'low']

export const TASK_PRIORITY_LABELS: Record<TaskPriority, string> = {
  urgent: 'Urgente',
  high: 'Alta',
  medium: 'Media',
  low: 'Baja',
}

export const TASK_TYPE_LABELS: Record<TaskType, string> = {
  epic: 'Épica',
  task: 'Tarea',
  bug: 'Bug',
  subtask: 'Subtarea',
}

/** Types created from the backlog or the board (subtasks are created inside their parent). */
export const TOP_LEVEL_TYPES = ['task', 'bug', 'epic'] as const

const MASCULINE: ReadonlySet<TaskType> = new Set(['bug'])

/** Agreement with the type: "Tarea creada" / "Bug creado", "Nueva épica" / "Nuevo bug". */
export const taskTypeWords = (type: TaskType) => {
  const masculine = MASCULINE.has(type)
  const noun = TASK_TYPE_LABELS[type].toLowerCase()
  return {
    created: `${TASK_TYPE_LABELS[type]} ${masculine ? 'creado' : 'creada'}`,
    deleted: `${TASK_TYPE_LABELS[type]} ${masculine ? 'eliminado' : 'eliminada'}`,
    new: `${masculine ? 'Nuevo' : 'Nueva'} ${noun}`,
    /** "la tarea" / "el bug". */
    the: `${masculine ? 'el' : 'la'} ${noun}`,
  }
}

/** From most to least severe. */
export const BUG_SEVERITIES: BugSeverity[] = ['blocker', 'critical', 'major', 'minor', 'trivial']

export const BUG_SEVERITY_LABELS: Record<BugSeverity, string> = {
  blocker: 'Bloqueante',
  critical: 'Crítica',
  major: 'Mayor',
  minor: 'Menor',
  trivial: 'Trivial',
}

export const BUG_SEVERITY_DESCRIPTIONS: Record<BugSeverity, string> = {
  blocker: 'Impide usar el producto o una parte esencial, sin alternativa.',
  critical: 'Fallo grave o pérdida de datos en una función importante.',
  major: 'Una función no se comporta como debe, pero hay alternativa.',
  minor: 'Problema menor que no impide trabajar.',
  trivial: 'Detalle visual o de texto.',
}

export const BUG_RESOLUTIONS: BugResolution[] = [
  'fixed',
  'duplicate',
  'cannot_reproduce',
  'wont_fix',
  'works_as_designed',
]

export const BUG_RESOLUTION_LABELS: Record<BugResolution, string> = {
  fixed: 'Corregido',
  duplicate: 'Duplicado',
  cannot_reproduce: 'No se puede reproducir',
  wont_fix: 'No se corregirá',
  works_as_designed: 'Funciona según lo previsto',
}

/** A date-only value (`YYYY-MM-DD`) is due before today. Done work is never overdue. */
export function isOverdue(dueDate: string | null, category: StatusCategory) {
  if (!dueDate || category === 'done') return false
  return dueDate < localToday()
}

/** Task number of a URL segment (`/tasks/12`). Null if it is not a positive integer. */
export function parseTaskNumber(value: string) {
  return /^[1-9]\d{0,8}$/.test(value) ? Number(value) : null
}

/** Full name, or the email when there is none. */
export const userDisplayName = (user: Pick<TaskUser, 'fullName' | 'email'>) =>
  user.fullName?.trim() || user.email

export const TASK_SORT_FIELDS: readonly TaskSortField[] = [
  'number',
  'title',
  'type',
  'status',
  'priority',
  'assignee',
  'due_date',
  'logged',
  'estimate',
]
