/** What the document tree selects, and the keys of its nodes. */

/**
 * What the list shows:
 * - `all`: every document the user can see ("Todos los documentos");
 * - `own`: the container's own, outside folders (`folderId` null) or in a folder: the
 *   organization on its page, the project on its own;
 * - `projects`: the documents of every project;
 * - `project`: those of one project, outside folders or in one of its folders.
 */
export type DocumentSelection =
  | { kind: "all" }
  | { kind: "own"; folderId: string | null }
  | { kind: "projects" }
  | { kind: "project"; projectId: string; folderId: string | null }

/** A project of the tree: only the ones where the user has permission. */
export interface TreeProject {
  id: string
  /** "ATH". */
  key: string
  name: string
}

// Keys of the nodes (`expanded` holds them too)
export const ALL = "all"
export const OWN = "own"
export const PROJECTS = "projects"
export const folderKey = (id: string) => `f:${id}`
export const projectKey = (id: string) => `p:${id}`
export const PROJECTS_KEY = PROJECTS

/** The key of the node a selection points to. */
export function selectionKey(selection: DocumentSelection): string {
  switch (selection.kind) {
    case "all":
      return ALL
    case "own":
      return selection.folderId ? folderKey(selection.folderId) : OWN
    case "projects":
      return PROJECTS
    case "project":
      return selection.folderId ? folderKey(selection.folderId) : projectKey(selection.projectId)
  }
}
