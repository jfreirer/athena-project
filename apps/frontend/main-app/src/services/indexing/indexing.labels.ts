import type { IndexItemStatus, IndexSourceType } from './indexing.types'

export const SOURCE_TYPES: readonly IndexSourceType[] = [
  'project',
  'task',
  'task_history',
  'comment',
  'document',
]

export const ITEM_STATUSES: readonly IndexItemStatus[] = [
  'indexed',
  'pending',
  'failed',
  'not_indexed',
  'excluded',
]

export const SOURCE_TYPE_LABELS: Record<IndexSourceType, string> = {
  project: 'Proyectos',
  task: 'Tareas',
  task_history: 'Historial de tareas',
  comment: 'Comentarios',
  document: 'Documentos',
}

/** Singular, to name one item ("este comentario"). */
export const SOURCE_TYPE_SINGULAR: Record<IndexSourceType, string> = {
  project: 'proyecto',
  task: 'tarea',
  task_history: 'historial',
  comment: 'comentario',
  document: 'documento',
}

/** Name of the type on an item (capitalized singular). */
export const SOURCE_TYPE_NAMES: Record<IndexSourceType, string> = {
  project: 'Proyecto',
  task: 'Tarea',
  task_history: 'Historial',
  comment: 'Comentario',
  document: 'Documento',
}

export const ITEM_STATUS_LABELS: Record<IndexItemStatus, string> = {
  indexed: 'Indexado',
  pending: 'En cola',
  failed: 'Error',
  not_indexed: 'Sin indexar',
  excluded: 'Excluido',
}
