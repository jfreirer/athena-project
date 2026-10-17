import type { StatusCategory, Workflow } from './workflows.types'

export const STATUS_CATEGORIES: StatusCategory[] = ['todo', 'in_progress', 'done']

export const STATUS_CATEGORY_LABELS: Record<StatusCategory, string> = {
  todo: 'Pendiente',
  in_progress: 'En curso',
  done: 'Terminado',
}

export const STATUS_CATEGORY_DESCRIPTIONS: Record<StatusCategory, string> = {
  todo: 'Trabajo que todavía no ha empezado.',
  in_progress: 'Trabajo en marcha: en curso, en revisión, bloqueado…',
  done: 'Trabajo terminado: cuenta como hecho en el progreso y nunca está vencido.',
}

/** Ids of the statuses a task in `fromId` can move to, according to the workflow. */
export function allowedTargets(workflow: Workflow | undefined, fromId: string): Set<string> {
  return new Set(
    workflow?.transitions
      .filter((transition) => transition.fromId === fromId)
      .map((transition) => transition.toId),
  )
}

export const transitionKey = (fromId: string, toId: string) => `${fromId}>${toId}`
