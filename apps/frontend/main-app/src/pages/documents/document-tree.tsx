import { useMemo, useRef, useState, type KeyboardEvent } from "react"
import {
  BuildingsIcon,
  CaretRightIcon,
  DotsThreeIcon,
  FilesIcon,
  FolderIcon,
  FolderOpenIcon,
  KanbanIcon,
  LockSimpleIcon,
  PencilSimpleIcon,
  TrashIcon,
} from "@phosphor-icons/react"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Spinner } from "@/components/ui/spinner"
import { cn } from "@/lib/utils"
import type { DocumentCounts, Folder } from "@/services/documents/documents.types"
import {
  ALL,
  folderKey,
  OWN,
  PROJECTS,
  projectKey,
  selectionKey,
  type DocumentSelection,
  type TreeProject,
} from "./document-selection"

const INDENT = 16

interface Node {
  key: string
  selection: DocumentSelection
  kind: "all" | "own" | "projects" | "project" | "folder"
  label: string
  /** "ATH": the key of a project, before its name. */
  code?: string
  level: number
  parentKey: string | null
  /** Shows a caret: it has (or may have) children. */
  expandable: boolean
  loading?: boolean
  /** The folder, for its menu (rename, delete). */
  folder?: Folder
  /** The user can change it (its menu is shown). */
  canWrite?: boolean
  /** Read-only for the user: shown with a lock. */
  locked?: boolean
  /** Documents it holds (what the list shows when it is selected). */
  count?: number
}

/** Documents of a folder and of every folder below it, from the direct counts. */
function folderCounts(folders: readonly Folder[], direct: Record<string, number>) {
  const children = childrenOf(folders)
  const totals = new Map<string, number>()
  const total = (id: string): number => {
    const known = totals.get(id)
    if (known !== undefined) return known
    let sum = direct[id] ?? 0
    for (const child of children.get(id) ?? []) sum += total(child.id)
    totals.set(id, sum)
    return sum
  }
  for (const folder of folders) total(folder.id)
  return totals
}

function byName(a: Folder, b: Folder) {
  return a.name.localeCompare(b.name)
}

function childrenOf(folders: readonly Folder[]) {
  const children = new Map<string | null, Folder[]>()
  for (const folder of folders) {
    const list = children.get(folder.parentId) ?? []
    list.push(folder)
    children.set(folder.parentId, list)
  }
  for (const list of children.values()) list.sort(byName)
  return children
}

interface TreeData {
  ownFolders: readonly Folder[]
  /** "Organización" above the projects, "Documentos" in a project's own page. */
  ownLabel: string
  withAll: boolean
  /** Without it, there is no "Proyectos" group. */
  projects?: readonly TreeProject[]
  projectFolders: ReadonlyMap<string, Folder[]>
  loadingProjects: ReadonlySet<string>
  expanded: ReadonlySet<string>
  canWriteOwn: boolean
  canWriteProject: (projectId: string) => boolean
  /** Without it, the nodes show no count. */
  counts?: DocumentCounts
}

/** The nodes on screen, in order: a branch is only listed while it is expanded. */
function visibleNodes(data: TreeData): Node[] {
  const nodes: Node[] = []
  const top = data.withAll ? 2 : 1

  if (data.withAll) {
    nodes.push({
      key: ALL,
      selection: { kind: "all" },
      kind: "all",
      label: "Todos los documentos",
      level: 1,
      parentKey: null,
      expandable: false,
      count: data.counts?.total,
    })
  }

  // The folders of the container (or of a project), as a branch from `parentId`
  const walk = (
    folders: readonly Folder[],
    parentKey: string,
    level: number,
    select: (folderId: string) => DocumentSelection,
    canWrite: boolean,
  ) => {
    const children = childrenOf(folders)
    const totals = data.counts ? folderCounts(folders, data.counts.folders) : undefined
    const branch = (parentId: string | null, parent: string, depth: number) => {
      for (const folder of children.get(parentId) ?? []) {
        const key = folderKey(folder.id)
        nodes.push({
          key,
          selection: select(folder.id),
          kind: "folder",
          label: folder.name,
          level: depth,
          parentKey: parent,
          expandable: children.has(folder.id),
          folder,
          canWrite,
          // The lock is on the root of the branch (the organization, a project), not on every folder
          count: totals?.get(folder.id),
        })
        if (data.expanded.has(key)) branch(folder.id, key, depth + 1)
      }
    }
    branch(null, parentKey, level)
  }

  nodes.push({
    key: OWN,
    selection: { kind: "own", folderId: null },
    kind: "own",
    label: data.ownLabel,
    level: top,
    parentKey: data.withAll ? ALL : null,
    // On the page of the organization it can fold its folders, as "Proyectos" does; on a
    // project's own page the folders are always there
    expandable: data.withAll && data.ownFolders.length > 0,
    // Only the administrators change what is in the organization
    locked: data.withAll && !data.canWriteOwn,
    count: data.withAll ? data.counts?.organization : undefined,
  })
  if (!data.withAll || data.expanded.has(OWN)) {
    walk(
      data.ownFolders,
      OWN,
      top + 1,
      (folderId) => ({ kind: "own", folderId }),
      data.canWriteOwn,
    )
  }

  if (data.projects && data.projects.length > 0) {
    const open = data.expanded.has(PROJECTS)
    nodes.push({
      key: PROJECTS,
      selection: { kind: "projects" },
      kind: "projects",
      label: "Proyectos",
      level: top,
      parentKey: data.withAll ? ALL : null,
      expandable: true,
      count: data.counts ? data.counts.total - data.counts.organization : undefined,
    })
    if (open) {
      for (const project of data.projects) {
        const key = projectKey(project.id)
        const folders = data.projectFolders.get(project.id)
        nodes.push({
          key,
          selection: { kind: "project", projectId: project.id, folderId: null },
          kind: "project",
          label: project.name,
          code: project.key,
          level: top + 1,
          parentKey: PROJECTS,
          // Not known until its folders are loaded (when it is opened)
          expandable: folders === undefined || folders.length > 0,
          loading: data.loadingProjects.has(project.id),
          locked: !data.canWriteProject(project.id),
          count: data.counts ? (data.counts.projects[project.id] ?? 0) : undefined,
        })
        if (data.expanded.has(key) && folders) {
          walk(
            folders,
            key,
            top + 2,
            (folderId) => ({ kind: "project", projectId: project.id, folderId }),
            data.canWriteProject(project.id),
          )
        }
      }
    }
  }
  return nodes
}

/**
 * Tree of the documents of a container (as the sidebar-11 block of shadcn: a caret that turns,
 * an icon and one indentation per level). On the page of the organization it has three
 * branches: "Todos los documentos", the organization with its folders and "Proyectos", with
 * a node per project (only the ones the user has permission in) and its folders, loaded when
 * the project is opened. The selected node decides which documents the list shows.
 *
 * Keyboard: up and down move, right opens (or enters), left closes (or goes to the parent),
 * Home and End jump, Enter selects.
 */
export function DocumentTree({
  ownFolders,
  ownLabel,
  withAll = false,
  projects,
  projectFolders,
  loadingProjects,
  selection,
  onSelect,
  expanded,
  onExpandedChange,
  canWriteOwn,
  canWriteProject,
  counts,
  onRename,
  onDelete,
  className,
}: Omit<TreeData, "withAll"> & {
  withAll?: boolean
  selection: DocumentSelection
  onSelect: (selection: DocumentSelection) => void
  onExpandedChange: (expanded: ReadonlySet<string>) => void
  onRename: (folder: Folder) => void
  onDelete: (folder: Folder) => void
  className?: string
}) {
  const nodes = useMemo(
    () =>
      visibleNodes({
        ownFolders,
        ownLabel,
        withAll,
        projects,
        projectFolders,
        loadingProjects,
        expanded,
        canWriteOwn,
        canWriteProject,
        counts,
      }),
    [
      ownFolders,
      ownLabel,
      withAll,
      projects,
      projectFolders,
      loadingProjects,
      expanded,
      canWriteOwn,
      canWriteProject,
      counts,
    ],
  )
  const selectedKey = selectionKey(selection)
  const [focusKey, setFocusKey] = useState<string>(selectedKey)
  const tree = useRef<HTMLDivElement>(null)

  // The focused node may have disappeared (a collapsed parent): fall back to the selected one
  const focusable = nodes.some((node) => node.key === focusKey) ? focusKey : selectedKey

  const toggle = (key: string, open: boolean) => {
    const next = new Set(expanded)
    if (open) next.add(key)
    else next.delete(key)
    onExpandedChange(next)
  }

  const moveTo = (key: string) => {
    setFocusKey(key)
    tree.current?.querySelector<HTMLElement>(`[data-node="${CSS.escape(key)}"]`)?.focus()
  }

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const index = nodes.findIndex((node) => node.key === focusable)
    const node = nodes[index]
    if (!node) return
    const isOpen = node.expandable && expanded.has(node.key)

    switch (event.key) {
      case "ArrowDown":
        if (nodes[index + 1]) moveTo(nodes[index + 1].key)
        break
      case "ArrowUp":
        if (index > 0) moveTo(nodes[index - 1].key)
        break
      case "Home":
        moveTo(nodes[0].key)
        break
      case "End":
        moveTo(nodes[nodes.length - 1].key)
        break
      case "ArrowRight":
        if (!node.expandable) return
        if (!isOpen) toggle(node.key, true)
        else if (nodes[index + 1]) moveTo(nodes[index + 1].key)
        break
      case "ArrowLeft":
        if (isOpen) toggle(node.key, false)
        else if (node.parentKey) moveTo(node.parentKey)
        break
      case "Enter":
      case " ":
        onSelect(node.selection)
        break
      default:
        return
    }
    event.preventDefault()
  }

  return (
    <div
      ref={tree}
      role="tree"
      aria-label="Carpetas y proyectos"
      onKeyDown={onKeyDown}
      className={cn("flex flex-col gap-0.5", className)}
    >
      {nodes.map((node) => {
        const selected = selectedKey === node.key
        const open = node.expandable && expanded.has(node.key)
        return (
          <div
            key={node.key}
            role="treeitem"
            data-node={node.key}
            aria-level={node.level}
            aria-selected={selected}
            aria-expanded={node.expandable ? open : undefined}
            tabIndex={node.key === focusable ? 0 : -1}
            onFocus={() => setFocusKey(node.key)}
            onClick={() => onSelect(node.selection)}
            style={{ paddingLeft: (node.level - 1) * INDENT + 6 }}
            className={cn(
              "group/tree-row relative flex h-8 cursor-pointer items-center gap-1.5 rounded-lg pr-1 text-sm outline-none hover:bg-muted/60 focus-visible:ring-2 focus-visible:ring-ring/40",
              selected && "bg-muted font-medium",
            )}
          >
            {/* Guides: a thin line at each level above this one */}
            {Array.from({ length: Math.max(0, node.level - 2) }, (_, depth) => (
              <span
                key={depth}
                aria-hidden
                className="pointer-events-none absolute inset-y-0 w-px bg-border/70"
                style={{ left: (depth + 1) * INDENT + 6 + 8 }}
              />
            ))}
            <span
              aria-hidden
              className={cn(
                "flex size-4 shrink-0 items-center justify-center rounded text-muted-foreground",
                node.expandable && "hover:bg-muted",
              )}
              onClick={(event) => {
                if (!node.expandable) return
                event.stopPropagation()
                toggle(node.key, !open)
              }}
            >
              {node.loading && open ? (
                <Spinner className="size-3" />
              ) : (
                node.expandable && (
                  <CaretRightIcon
                    className={cn("size-3 transition-transform duration-150", open && "rotate-90")}
                  />
                )
              )}
            </span>
            <NodeIcon node={node} open={open} />
            {node.code && (
              <span className="shrink-0 font-mono text-xs text-muted-foreground">{node.code}</span>
            )}
            <span className="min-w-0 flex-1 truncate" title={node.label}>
              {node.label}
            </span>
            {node.locked && (
              <LockSimpleIcon
                className="size-3 shrink-0 text-muted-foreground/70"
                aria-label="Solo lectura"
              >
                <title>Solo lectura</title>
              </LockSimpleIcon>
            )}
            {/* The count; a folder's menu takes its place while the row is hovered */}
            <span className="relative flex min-w-5 shrink-0 justify-end">
              {node.count !== undefined && (
                <span
                  className={cn(
                    "text-xs text-muted-foreground tabular-nums",
                    node.canWrite &&
                      node.folder &&
                      "group-hover/tree-row:opacity-0 group-focus-within/tree-row:opacity-0",
                  )}
                  title={`${node.count} documentos`}
                >
                  {node.count}
                </span>
              )}
            {node.canWrite && node.folder && (
              <DropdownMenu>
                <DropdownMenuTrigger
                  render={
                    <Button
                      variant="ghost"
                      size="icon-xs"
                      aria-label={`Acciones de ${node.label}`}
                      className="absolute top-1/2 right-0 -translate-y-1/2 opacity-0 group-hover/tree-row:opacity-100 focus-visible:opacity-100 aria-expanded:opacity-100"
                      onClick={(event) => event.stopPropagation()}
                    />
                  }
                >
                  <DotsThreeIcon />
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-fit">
                  <DropdownMenuGroup>
                    <DropdownMenuItem onClick={() => onRename(node.folder!)}>
                      <PencilSimpleIcon />
                      Renombrar
                    </DropdownMenuItem>
                    <DropdownMenuItem variant="destructive" onClick={() => onDelete(node.folder!)}>
                      <TrashIcon />
                      Eliminar
                    </DropdownMenuItem>
                  </DropdownMenuGroup>
                </DropdownMenuContent>
              </DropdownMenu>
            )}
            </span>
          </div>
        )
      })}
    </div>
  )
}

function NodeIcon({ node, open }: { node: Node; open: boolean }) {
  const className = "size-4 shrink-0 text-muted-foreground"
  switch (node.kind) {
    case "all":
      return <FilesIcon className={className} weight="fill" />
    case "own":
      // "Organización" has its own icon; a project's page keeps the folder
      return node.label === "Organización" ? (
        <BuildingsIcon className={className} weight="fill" />
      ) : (
        <FolderIcon className={className} weight="fill" />
      )
    case "projects":
    case "project":
      return <KanbanIcon className={className} weight="fill" />
    case "folder":
      return open && node.expandable ? (
        <FolderOpenIcon className={className} weight="fill" />
      ) : (
        <FolderIcon className={className} weight="fill" />
      )
  }
}
