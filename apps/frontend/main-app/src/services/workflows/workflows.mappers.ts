import type { Workflow } from './workflows.types'

/** Ids of the statuses a task in `fromId` can move to, according to the workflow. */
export function allowedTargets(workflow: Workflow | undefined, fromId: string): Set<string> {
  return new Set(
    workflow?.transitions
      .filter((transition) => transition.fromId === fromId)
      .map((transition) => transition.toId),
  )
}
