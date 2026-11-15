import { Link } from '@tanstack/react-router'

import { parseTaskNumber } from '@/services/tasks/tasks.mappers'
import type { AssistantSource } from '@/services/assistant/assistant.types'

function sourceLabel(source: AssistantSource) {
  if (source.taskKey) return source.taskKey
  switch (source.sourceType) {
    case 'document':
      return 'Documento'
    case 'project':
      return 'Proyecto'
    case 'task':
      return 'Tarea'
    case 'comment':
      return 'Comentario'
    case 'task_history':
      return 'Historial'
  }
}

/** Link to the item an assistant answer is based on. `onNavigate` runs on click (e.g. close a panel). */
export function SourceRef({
  source,
  onNavigate,
}: {
  source: AssistantSource
  onNavigate?: () => void
}) {
  const taskNumber = source.taskKey ? parseTaskNumber(source.taskKey.split('-').pop() ?? '') : null

  if (source.projectId && taskNumber) {
    return (
      <Link
        to="/projects/$projectId/tasks/$taskNumber"
        params={{ projectId: source.projectId, taskNumber: String(taskNumber) }}
        className="hover:underline"
        onClick={onNavigate}
      >
        {sourceLabel(source)}
      </Link>
    )
  }

  if (source.projectId) {
    return (
      <Link
        to="/projects/$projectId"
        params={{ projectId: source.projectId }}
        className="hover:underline"
        onClick={onNavigate}
      >
        {sourceLabel(source)}
      </Link>
    )
  }

  if (source.documentId) {
    return (
      <Link to="/documents" className="hover:underline"
        onClick={onNavigate}>
        {sourceLabel(source)}
      </Link>
    )
  }

  return <span>{sourceLabel(source)}</span>
}
