import type { DocumentVersion, Folder } from "@/services/documents/documents.types"

export function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

/** "Políticas / RRHH" for every folder (to choose one in a flat select). */
export function folderPaths(folders: Folder[]): Map<string, string> {
  const byId = new Map(folders.map((folder) => [folder.id, folder]))
  const path = (folder: Folder, seen = new Set<string>()): string => {
    const parent = folder.parentId ? byId.get(folder.parentId) : undefined
    if (!parent || seen.has(parent.id)) return folder.name
    seen.add(folder.id)
    return `${path(parent, seen)} / ${folder.name}`
  }
  return new Map(folders.map((folder) => [folder.id, path(folder)]))
}

export const VERSION_STATUS_LABELS: Record<DocumentVersion["status"], string> = {
  not_indexed: "Sin indexar",
  pending: "En cola",
  processing: "Procesando",
  indexed: "Indexado",
  failed: "Error al procesar",
}

