import { useCallback, useMemo, useState } from "react"
import { useNavigate, useSearch } from "@tanstack/react-router"

import type { DocumentSortField } from "@/services/documents/documents.types"
import type { DocumentSelection } from "./document-selection"

/** The levels the page of the organization can be narrowed to (`DocumentScope` of the API). */
export type LevelFilter = "all" | "organization" | "project" | "task"

/**
 * Everything that says where the user is on the documents page: the node of the tree, whether
 * it lists only itself, the search, the level filter, the order and the page. On the page of
 * the organization it lives in the URL (reload, "back" and links work); on the tab of a
 * project or a task, in the state of the component.
 */
export interface BrowserState {
  selection: DocumentSelection
  /** Only what is directly in the node, not in the folders below it. */
  here: boolean
  q: string
  level: LevelFilter
  page: number
  pageSize: number
  sort: DocumentSortField
}

export const DOCUMENT_PAGE_SIZES = [10, 20, 50] as const
export const DEFAULT_DOCUMENT_PAGE_SIZE = 20

export const initialBrowserState = (everyLevel: boolean): BrowserState => ({
  selection: everyLevel ? { kind: "all" } : { kind: "own", folderId: null },
  here: false,
  q: "",
  level: "all",
  page: 1,
  pageSize: DEFAULT_DOCUMENT_PAGE_SIZE,
  sort: "title",
})

export type BrowserPatch = Partial<BrowserState>
export interface ChangeOptions {
  /** Typing replaces the history entry instead of adding one per keystroke. */
  replace?: boolean
}
export type OnBrowserChange = (patch: BrowserPatch, options?: ChangeOptions) => void

const RESETS_PAGE = ["selection", "here", "q", "level", "pageSize", "sort"] as const

/** Applies a patch; changing what is listed goes back to the first page. */
export function mergeState(state: BrowserState, patch: BrowserPatch): BrowserState {
  const next = { ...state, ...patch }
  const changed = RESETS_PAGE.some(
    (key) => key in patch && JSON.stringify(patch[key]) !== JSON.stringify(state[key]),
  )
  return changed && patch.page === undefined ? { ...next, page: 1 } : next
}

/** State of a tab (project, task): not in the URL. */
export function useLocalBrowserState(everyLevel: boolean) {
  const [state, setState] = useState(() => initialBrowserState(everyLevel))
  const onChange = useCallback<OnBrowserChange>(
    (patch) => setState((current) => mergeState(current, patch)),
    [],
  )
  return [state, onChange] as const
}

// URL ------------------------------------------------------------------------------------

/** Search params of the documents page (`?node=project&project=…&folder=…&q=…`). */
export interface DocumentsSearch {
  node?: "own" | "projects" | "project"
  project?: string
  folder?: string
  here?: boolean
  q?: string
  level?: Exclude<LevelFilter, "all">
  page?: number
  pageSize?: number
  sort?: "updated_at"
}

const text = (value: unknown, max = 255) =>
  typeof value === "string" && value.trim() ? value.slice(0, max) : undefined

/** For the route's `validateSearch`: invalid values fall back to the defaults. */
export function validateDocumentsSearch(search: Record<string, unknown>): DocumentsSearch {
  const node =
    search.node === "own" || search.node === "projects" || search.node === "project"
      ? search.node
      : undefined
  const page = Number(search.page)
  const pageSize = Number(search.pageSize)
  return {
    node,
    // A project is only meaningful with the node of a project
    project: node === "project" ? text(search.project, 64) : undefined,
    folder: node === "own" || node === "project" ? text(search.folder, 64) : undefined,
    here: search.here === true || search.here === "true" || search.here === 1 ? true : undefined,
    q: text(search.q),
    level:
      search.level === "organization" || search.level === "project" || search.level === "task"
        ? search.level
        : undefined,
    page: Number.isInteger(page) && page > 1 ? page : undefined,
    pageSize: (DOCUMENT_PAGE_SIZES as readonly number[]).includes(pageSize)
      ? pageSize
      : undefined,
    sort: search.sort === "updated_at" ? "updated_at" : undefined,
  }
}

export function searchToState(search: DocumentsSearch): BrowserState {
  const base = initialBrowserState(true)
  let selection: DocumentSelection = { kind: "all" }
  if (search.node === "own") selection = { kind: "own", folderId: search.folder ?? null }
  else if (search.node === "projects") selection = { kind: "projects" }
  else if (search.node === "project" && search.project) {
    selection = { kind: "project", projectId: search.project, folderId: search.folder ?? null }
  }
  return {
    ...base,
    selection,
    here: !!search.here,
    q: search.q ?? "",
    level: search.level ?? "all",
    page: search.page ?? 1,
    pageSize: search.pageSize ?? DEFAULT_DOCUMENT_PAGE_SIZE,
    sort: search.sort ?? "title",
  }
}

/** The URL of a state; what is the default is left out to keep it clean. */
export function stateToSearch(state: BrowserState): DocumentsSearch {
  const { selection } = state
  return {
    node:
      selection.kind === "own"
        ? "own"
        : selection.kind === "all"
          ? undefined
          : selection.kind,
    project: selection.kind === "project" ? selection.projectId : undefined,
    folder:
      selection.kind === "own" || selection.kind === "project"
        ? (selection.folderId ?? undefined)
        : undefined,
    here: state.here || undefined,
    q: state.q || undefined,
    level: state.level === "all" ? undefined : state.level,
    page: state.page > 1 ? state.page : undefined,
    pageSize: state.pageSize === DEFAULT_DOCUMENT_PAGE_SIZE ? undefined : state.pageSize,
    sort: state.sort === "title" ? undefined : state.sort,
  }
}

/** State of the page of the organization, kept in the URL. */
export function useUrlBrowserState() {
  const search = useSearch({ strict: false }) as DocumentsSearch
  const navigate = useNavigate()
  const state = useMemo(() => searchToState(search), [search])

  const onChange = useCallback<OnBrowserChange>(
    (patch, options) => {
      void navigate({
        to: ".",
        search: ((previous: DocumentsSearch) =>
          stateToSearch(mergeState(searchToState(previous), patch))) as never,
        replace: options?.replace,
      })
    },
    [navigate],
  )
  return [state, onChange] as const
}
