import { Link } from '@tanstack/react-router'

import { toast } from '@/components/ui/toast'
import { commentElementId } from '@/lib/comment-anchor'
import { getErrorMessage } from '@/lib/http/error-message'
import type { AssistantSource } from '@/services/assistant/assistant.types'
import { documentsService } from '@/services/documents/documents.service'
import { parseTaskNumber } from '@/services/tasks/tasks.mappers'

/** Where in the document the text is, named as the index names it. */
function documentLocation(metadata: Record<string, unknown>) {
  if (typeof metadata.page === 'number') return `p. ${metadata.page}`
  if (typeof metadata.slide === 'number') return `diap. ${metadata.slide}`
  if (typeof metadata.sheet === 'string') return `hoja «${metadata.sheet}»`
  if (typeof metadata.heading === 'string') return `«${metadata.heading}»`
  return null
}

function sourceLabel(source: AssistantSource) {
  if (source.sourceType === 'comment' && source.taskKey) return `${source.taskKey} · comentario`
  if (source.taskKey) return source.taskKey
  switch (source.sourceType) {
    case 'document': {
      const location = documentLocation(source.metadata)
      return location ? `Documento · ${location}` : 'Documento'
    }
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

async function openDocument(documentId: string, page?: number) {
  try {
    await documentsService.download(documentId, undefined, page)
  } catch (error) {
    toast.add({
      type: 'error',
      title: 'No se pudo abrir el documento',
      description: getErrorMessage(error),
    })
  }
}

/**
 * Link to the item an assistant answer is based on: the comment inside its task, the task,
 * the project, or the document at the cited page. `onNavigate` runs on click (e.g. close a panel).
 */
export function SourceRef({
  source,
  onNavigate,
}: {
  source: AssistantSource
  onNavigate?: () => void
}) {
  const taskNumber = source.taskKey ? parseTaskNumber(source.taskKey.split('-').pop() ?? '') : null

  if (source.commentId && source.projectId && taskNumber) {
    return (
      <Link
        to="/projects/$projectId/tasks/$taskNumber"
        params={{ projectId: source.projectId, taskNumber: String(taskNumber) }}
        search={{ tab: 'activity' }}
        hash={commentElementId(source.commentId)}
        className="hover:underline"
        onClick={onNavigate}
      >
        {sourceLabel(source)}
      </Link>
    )
  }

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
    const page = typeof source.metadata.page === 'number' ? source.metadata.page : undefined
    return (
      <button
        type="button"
        className="hover:underline"
        onClick={() => void openDocument(source.documentId!, page)}
      >
        {sourceLabel(source)}
      </button>
    )
  }

  return <span>{sourceLabel(source)}</span>
}
