import { useCallback, useState } from 'react'

import type { TaskSortField } from '@/services/tasks/tasks.types'

/** Columns of the backlog table that can be shown or hidden (key and title are always shown). */
export type BacklogColumn =
  | 'type'
  | 'progress'
  | 'status'
  | 'priority'
  | 'assignee'
  | 'due_date'
  | 'estimate'
  | 'logged'

export const BACKLOG_COLUMNS: { id: BacklogColumn; label: string; sort?: TaskSortField }[] = [
  { id: 'type', label: 'Tipo', sort: 'type' },
  { id: 'progress', label: 'Progreso' },
  { id: 'status', label: 'Estado', sort: 'status' },
  { id: 'priority', label: 'Prioridad', sort: 'priority' },
  { id: 'assignee', label: 'Responsable', sort: 'assignee' },
  { id: 'due_date', label: 'Fecha límite', sort: 'due_date' },
  { id: 'estimate', label: 'Estimado', sort: 'estimate' },
  { id: 'logged', label: 'Registrado', sort: 'logged' },
]

/** Hours are opt-in: shown only once the user turns them on. */
const DEFAULT_VISIBLE: BacklogColumn[] = [
  'type',
  'progress',
  'status',
  'priority',
  'assignee',
  'due_date',
]

const STORAGE_KEY = 'athena.backlog.columns'

function readStored(): ReadonlySet<BacklogColumn> {
  try {
    const stored: unknown = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? 'null')
    if (Array.isArray(stored)) {
      const known = new Set(BACKLOG_COLUMNS.map((column) => column.id))
      return new Set(stored.filter((id): id is BacklogColumn => known.has(id)))
    }
  } catch {
    // Corrupt or unavailable storage: fall back to the defaults
  }
  return new Set(DEFAULT_VISIBLE)
}

/**
 * Visible columns of the backlog table. The choice is remembered in this browser
 * (`localStorage`), for every project.
 */
export function useBacklogColumns() {
  const [visible, setVisible] = useState(readStored)

  const save = useCallback((next: ReadonlySet<BacklogColumn>) => {
    setVisible(next)
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify([...next]))
    } catch {
      // Not persisted (private mode, full storage): the choice lasts until reload
    }
  }, [])

  const toggle = useCallback(
    (id: BacklogColumn, shown: boolean) => {
      const next = new Set(visible)
      if (shown) next.add(id)
      else next.delete(id)
      save(next)
    },
    [visible, save],
  )

  const reset = useCallback(() => save(new Set(DEFAULT_VISIBLE)), [save])

  const isDefault =
    visible.size === DEFAULT_VISIBLE.length && DEFAULT_VISIBLE.every((id) => visible.has(id))

  return { visible, toggle, reset, isDefault }
}

export type BacklogColumns = ReturnType<typeof useBacklogColumns>
