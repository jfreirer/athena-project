import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import { Link } from "@tanstack/react-router"
import {
  CaretDownIcon,
  DotsThreeIcon,
  DownloadSimpleIcon,
  FileIcon,
  FilePdfIcon,
  FileTextIcon,
  FileDocIcon,
  FileXlsIcon,
  FilePptIcon,
  FolderPlusIcon,
  ClockCounterClockwiseIcon,
  KanbanIcon,
  ListChecksIcon,
  LockSimpleIcon,
  MagnifyingGlassIcon,
  PencilSimpleIcon,
  ProhibitIcon,
  TrashIcon,
  UploadSimpleIcon,
  WarningCircleIcon,
  XIcon,
} from "@phosphor-icons/react"

import { ConfirmDialog } from "@/components/confirm-dialog"
import { ItemScope, taskNumberOf } from "@/components/item-scope"
import { ListPagination } from "@/components/list-pagination"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { Switch } from "@/components/ui/switch"
import { toast } from "@/components/ui/toast"
import {
  useDocumentCounts,
  useDocumentMutations,
  useDocuments,
  useFolders,
  useProjectsFolders,
} from "@/hooks/queries/documents/use-documents"
import { useProjects } from "@/hooks/queries/projects/use-projects"
import { usePermissions } from "@/hooks/use-permissions"
import { formatRelative } from "@/lib/format"
import { cn } from "@/lib/utils"
import {
  getDocumentErrorMessage,
  getFolderErrorMessage,
} from "@/services/documents/documents.service"
import {
  ACCEPTED_FILES,
  isProcessing,
  type DocumentContainer,
  type DocumentItem,
  type DocumentScope,
  type DocumentSortField,
  type DocumentView,
  type Folder,
} from "@/services/documents/documents.types"
import {
  EditDocumentDialog,
  FolderNameDialog,
  UploadDocumentDialog,
  VersionsDialog,
  type Destination,
} from "./document-dialogs"
import { formatBytes, VERSION_STATUS_LABELS } from "./document-format"
import { OWN, PROJECTS_KEY, projectKey, type DocumentSelection } from "./document-selection"
import { DocumentStatsCards } from "./document-stats-cards"
import { DocumentTree } from "./document-tree"
import {
  useLocalBrowserState,
  type BrowserState,
  type LevelFilter,
  type OnBrowserChange,
} from "./documents-state"

function DocumentIcon({ mimeType }: { mimeType: string | undefined }) {
  const className = "size-5 shrink-0 text-muted-foreground"
  if (!mimeType) return <FileIcon className={className} />
  if (mimeType === "application/pdf") return <FilePdfIcon className={className} />
  if (mimeType.includes("wordprocessing")) return <FileDocIcon className={className} />
  if (mimeType.includes("spreadsheet") || mimeType === "text/csv")
    return <FileXlsIcon className={className} />
  if (mimeType.includes("presentation")) return <FilePptIcon className={className} />
  return <FileTextIcon className={className} />
}

function StatusBadge({ document }: { document: DocumentItem }) {
  // An excluded document is never processed: its version status says nothing useful
  if (document.excluded) {
    return (
      <Badge
        variant="secondary"
        title="Un administrador lo ha excluido del índice: no aparece en la búsqueda ni en las respuestas del agente"
      >
        <ProhibitIcon className="size-3" />
        Excluido del índice
      </Badge>
    )
  }
  const status = document.currentVersion?.status
  if (!status || status === "indexed") return null
  if (status === "not_indexed") {
    return (
      <Badge
        variant="outline"
        title="No se ha indexado: no aparece en la búsqueda ni en las respuestas del agente hasta que un administrador lo indexe desde Indexación"
      >
        {VERSION_STATUS_LABELS.not_indexed}
      </Badge>
    )
  }
  if (status === "failed") {
    return (
      <Badge
        variant="destructive"
        title="No se pudo extraer el texto (fichero dañado, protegido o escaneado sin texto)"
      >
        {VERSION_STATUS_LABELS.failed}
      </Badge>
    )
  }
  return (
    <Badge variant="secondary">
      <Spinner className="size-3" />
      {VERSION_STATUS_LABELS[status]}
    </Badge>
  )
}

/** What each level of the filter lists (`DocumentScope` of the API). */
const SCOPE_FILTERS: Record<LevelFilter, { label: string; scopes?: DocumentScope[] }> = {
  all: { label: "Todos los ámbitos" },
  organization: { label: "Organización", scopes: ["organization"] },
  project: { label: "Proyectos", scopes: ["project"] },
  task: { label: "Tareas", scopes: ["task"] },
}
const LEVEL_ITEMS = (Object.keys(SCOPE_FILTERS) as LevelFilter[]).map((value) => ({
  value,
  label: SCOPE_FILTERS[value].label,
}))

const SORT_ITEMS: { value: DocumentSortField; label: string }[] = [
  { value: "title", label: "Por título" },
  { value: "updated_at", label: "Última modificación" },
]

type Dialog =
  | { kind: "upload" }
  | { kind: "edit"; document: DocumentItem }
  | { kind: "versions"; document: DocumentItem }
  | { kind: "delete"; document: DocumentItem }
  | { kind: "new-folder" }
  | { kind: "rename-folder"; folder: Folder }
  | { kind: "delete-folder"; folder: Folder }
  | null

/**
 * Documents of the organization, of a project or of a task: folders (except for
 * tasks), upload, versions, download, edit and delete. Uploaded files are processed
 * by rag-api so the search and the AI features can use them.
 *
 * One rule for every node of the tree: it lists everything it contains, the folders below it
 * included ("Solo esta carpeta" narrows it to what is directly in it), and a search stays
 * inside the node (the chip widens it). On the page of the organization the tree has every
 * project the user can see, read-only ones with a lock, and the user chooses where to upload
 * among the places it can write in.
 */
export function DocumentsBrowser({
  container,
  canWrite,
  everyLevel = false,
  state: controlledState,
  onStateChange,
}: {
  container: DocumentContainer
  /** Upload, edit and delete in the container (the API checks it too). */
  canWrite: boolean
  /**
   * The page of the organization: it lists the documents of the organization, of its projects
   * and of its tasks together ("Todos los documentos"), each with its scope.
   */
  everyLevel?: boolean
  /** Where the user is, when the caller keeps it (the URL). Otherwise, the component does. */
  state?: BrowserState
  onStateChange?: OnBrowserChange
}) {
  const withFolders = container.scope !== "task"
  const ownProjectId = container.scope === "organization" ? null : container.projectId
  const { can, canInProject } = usePermissions()

  const [localState, localChange] = useLocalBrowserState(everyLevel)
  const state = controlledState ?? localState
  const change: OnBrowserChange = onStateChange ?? localChange
  const { selection, here, q: search, level, page, pageSize, sort } = state

  const [text, setText] = useState(search)
  const [dialog, setDialog] = useState<Dialog>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [treeOpen, setTreeOpen] = useState(false)
  // The organization starts open (its folders), "Proyectos" folded
  const [expanded, setExpanded] = useState<ReadonlySet<string>>(
    () => new Set(everyLevel ? [OWN] : []),
  )
  const versionInput = useRef<HTMLInputElement>(null)
  const versionTarget = useRef<DocumentItem | null>(null)

  // The box and the URL (back, forward, a link) say the same text
  useEffect(() => setText(search), [search])
  useEffect(() => {
    const timer = window.setTimeout(() => {
      if (text.trim() !== search) change({ q: text.trim() }, { replace: true })
    }, 300)
    return () => window.clearTimeout(timer)
  }, [text, search, change])

  // PROJECTS of the tree: every one the user can see (the API only lists those). The ones it
  // cannot change are shown with a lock; it writes where it is a member or owner, or admin
  const projectList = useProjects(
    { page: 1, pageSize: 100, sort: "key", order: "asc" },
    { enabled: everyLevel },
  )
  const treeProjects = useMemo(() => projectList.data?.items ?? [], [projectList.data])
  const projectRoles = useMemo(
    () => new Map(treeProjects.map((project) => [project.id, project.role])),
    [treeProjects],
  )
  const canWriteProject = useCallback(
    (projectId: string) => canInProject(projectRoles.get(projectId) ?? null, "tasks:write"),
    [canInProject, projectRoles],
  )
  const moreProjects = (projectList.data?.total ?? 0) - (projectList.data?.items.length ?? 0)

  // The places the user can upload to or create folders in (the page of the organization)
  const destinations = useMemo<Destination[] | undefined>(
    () =>
      everyLevel
        ? [
            ...(canWrite
              ? [{ key: "org", label: "Organización", container } satisfies Destination]
              : []),
            ...treeProjects
              .filter((project) => canWriteProject(project.id))
              .map(
                (project) =>
                  ({
                    key: project.id,
                    label: `${project.key} · ${project.name}`,
                    container: { scope: "project", projectId: project.id },
                  }) satisfies Destination,
              ),
          ]
        : undefined,
    [everyLevel, canWrite, container, treeProjects, canWriteProject],
  )
  /** Nothing to upload to: the buttons are not even shown. */
  const canWriteAnywhere = destinations ? destinations.length > 0 : canWrite

  // Where the user is
  const folderId =
    selection.kind === "own" || selection.kind === "project" ? selection.folderId : null
  const selectedProjectId = selection.kind === "project" ? selection.projectId : null
  const selectedProject = treeProjects.find((project) => project.id === selectedProjectId)
  const selectionId = JSON.stringify(selection)

  // Folders of the projects opened in the tree (and of the selected one), loaded on demand
  const openProjects = treeProjects
    .filter((project) => expanded.has(projectKey(project.id)) || project.id === selectedProjectId)
    .map((project) => project.id)
  const projectFolders = useProjectsFolders(openProjects)
  const folders = useFolders(ownProjectId, withFolders)
  const allFolders = folders.data ?? []
  // The folders of the branch the selection is in (the organization's, or a project's)
  const branchFolders =
    selection.kind === "project" ? (projectFolders.folders.get(selection.projectId) ?? []) : allFolders
  const byId = new Map(branchFolders.map((folder) => [folder.id, folder]))
  const trail: Folder[] = []
  for (let current = folderId ? byId.get(folderId) : undefined; current; ) {
    trail.unshift(current)
    current = current.parentId ? byId.get(current.parentId) : undefined
  }
  const branchLoaded =
    selection.kind === "project" ? projectFolders.folders.has(selection.projectId) : folders.isSuccess
  const hasSubfolders = branchFolders.some((folder) => folder.parentId === folderId)

  // What the list shows (one rule for every node) and the figures of the cards
  const view: DocumentView = !everyLevel
    ? { kind: "container", folderId, here }
    : selection.kind === "all"
      ? { kind: "all", scopes: SCOPE_FILTERS[level].scopes }
      : selection.kind === "projects"
        ? { kind: "projects" }
        : selection.kind === "project"
          ? { kind: "project", projectId: selection.projectId, folderId, here }
          : { kind: "container", folderId, here }
  const documents = useDocuments(container, { search, view, sort, page, pageSize })
  const counts = useDocumentCounts(withFolders)
  const mutations = useDocumentMutations(container)

  const nodeLabel = trail.length
    ? trail[trail.length - 1].name
    : selection.kind === "all"
      ? "Todos los documentos"
      : selection.kind === "projects"
        ? "Proyectos"
        : selectedProject
          ? `${selectedProject.key} · ${selectedProject.name}`
          : everyLevel
            ? "Organización"
            : "Documentos"
  /** What the figures are about: none for everything. */
  const statsScope = trail.length
    ? trail[trail.length - 1].name
    : selection.kind === "projects"
      ? "proyectos"
      : selectedProject
        ? selectedProject.key
        : selection.kind === "own" && everyLevel
          ? "la organización"
          : null

  const selectNode = (next: DocumentSelection) => {
    setNotice(null)
    change({ selection: next, here: false })
  }
  /** The root of the branch the selection is in. */
  const branchRoot = (): DocumentSelection =>
    selection.kind === "project"
      ? { kind: "project", projectId: selection.projectId, folderId: null }
      : { kind: "own", folderId: null }

  // The tree shows where the selection is, also when it comes from a link: its branch opens
  useEffect(() => {
    setExpanded((current) => {
      const next = new Set(current)
      if (selection.kind === "own" && everyLevel) next.add(OWN)
      if (selection.kind === "projects") next.add(PROJECTS_KEY)
      if (selection.kind === "project") {
        next.add(PROJECTS_KEY)
        next.add(projectKey(selection.projectId))
      }
      for (const folder of trail) next.add(`f:${folder.id}`)
      return next.size === current.size ? current : next
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectionId, trail.length])

  // A link to a project or a folder that is gone (or that the user cannot see)
  useEffect(() => {
    if (!everyLevel) return
    if (
      selection.kind === "project" &&
      projectList.isSuccess &&
      !treeProjects.some((project) => project.id === selection.projectId)
    ) {
      setNotice("Ese proyecto no existe o no tienes acceso a él.")
      change({ selection: { kind: "all" } }, { replace: true })
    } else if (folderId && branchLoaded && !byId.has(folderId)) {
      setNotice("Esa carpeta ya no existe.")
      change({ selection: branchRoot() }, { replace: true })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectionId, projectList.isSuccess, treeProjects, branchLoaded, branchFolders])

  /** Where the panels start: the place of the node, when the user can write there. */
  const nodeDestination =
    selection.kind === "project" ? selection.projectId : selection.kind === "own" ? "org" : undefined
  const defaultDestination =
    destinations?.find((destination) => destination.key === nodeDestination)?.key ??
    destinations?.[0]?.key
  const startFolder = !destinations || defaultDestination === nodeDestination ? folderId : null

  /** The node is read-only for the user (page of the organization). */
  const readOnlyNotice =
    !everyLevel
      ? null
      : selection.kind === "project" && !canWriteProject(selection.projectId)
        ? "Acceso de solo lectura en este proyecto."
        : selection.kind === "own" && !canWrite
          ? "Solo los administradores cambian los documentos de la organización."
          : null
  /** A document of the list: editable by whoever can write where it lives. */
  const canWriteDocument = (document: DocumentItem) =>
    !everyLevel || document.projectId === null ? canWrite : canWriteProject(document.projectId)
  /** Every document of the list carries its scope when the list mixes levels. */
  const showScope = everyLevel && (selection.kind === "all" || selection.kind === "projects" || (selection.kind === "project" && folderId === null && !here))

  /** The fields the text search looks at (the API's). */
  const searchFields = everyLevel
    ? "título, descripción, fichero o código"
    : "título, descripción o fichero"
  const searchWidened = search && (everyLevel ? selection.kind !== "all" : folderId !== null)

  const download = (documentId: string, versionId?: string) =>
    mutations.download.mutate(
      { documentId, versionId },
      {
        onError: (error) =>
          toast.add({
            type: "error",
            title: "No se pudo descargar",
            description: getDocumentErrorMessage(error),
          }),
      },
    )

  const onVersionFile = (file: File | undefined) => {
    const document = versionTarget.current
    if (!file || !document) return
    mutations.uploadVersion.mutate(
      { documentId: document.id, file },
      {
        onSuccess: () =>
          toast.add({
            type: "success",
            title: "Nueva versión subida",
            description: `${document.title}: se está procesando.`,
          }),
        onError: (error) =>
          toast.add({
            type: "error",
            title: "No se pudo subir la versión",
            description: getDocumentErrorMessage(error),
          }),
      },
    )
  }

  const items = documents.data?.items ?? []
  const listedPage = documents.data
  const empty = !documents.isPending && items.length === 0

  /** The documents of the selected node (or the search results, or the ones of a task). */
  const list = (
    <>
      {documents.isError ? (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertDescription>{getDocumentErrorMessage(documents.error)}</AlertDescription>
        </Alert>
      ) : documents.isPending ? (
        <div className="flex flex-col gap-2">
          <Skeleton className="h-12 w-full" />
          <Skeleton className="h-12 w-full" />
        </div>
      ) : empty ? (
        <Empty>
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <FileIcon />
            </EmptyMedia>
            <EmptyTitle>
              {search
                ? "Sin resultados"
                : everyLevel && selection.kind !== "all"
                  ? `Sin documentos en ${nodeLabel}`
                  : withFolders && folderId
                    ? "Sin documentos en esta carpeta"
                    : "No hay documentos"}
            </EmptyTitle>
            <EmptyDescription>
              {search
                ? "Ningún documento coincide con la búsqueda."
                : canWriteAnywhere
                  ? "Sube políticas, especificaciones o actas: la búsqueda y la IA podrán usarlas."
                  : "Todavía no se ha subido ningún documento aquí."}
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <ul className="flex flex-col divide-y">
          {items.map((document) => (
            <li key={document.id} className="flex items-center gap-3 px-3 py-2">
              <DocumentIcon mimeType={document.currentVersion?.mimeType} />
              <div className="flex min-w-0 flex-1 flex-col">
                <div className="flex min-w-0 flex-wrap items-center gap-2">
                  <button
                    type="button"
                    className="truncate text-left text-sm hover:underline"
                    onClick={() => download(document.id)}
                    title="Descargar"
                  >
                    {document.title}
                  </button>
                  <StatusBadge document={document} />
                </div>
                <span className="truncate text-xs text-muted-foreground">
                  {document.currentVersion &&
                    `v${document.currentVersion.number} · ${document.currentVersion.filename} · ${formatBytes(document.currentVersion.sizeBytes)} · `}
                  {formatRelative(document.updatedAt)}
                  {document.updatedBy && ` · ${document.updatedBy}`}
                  {document.description && ` · ${document.description}`}
                </span>
              </div>
              {showScope && (
                <div className="hidden shrink-0 @2xl/main:block">
                  <ItemScope
                    projectKey={document.projectKey}
                    taskIdentifier={document.taskIdentifier}
                    isDocument
                    links={{
                      onOrganization: () => selectNode({ kind: "own", folderId: null }),
                      onProject: document.projectId
                        ? () =>
                            selectNode({
                              kind: "project",
                              projectId: document.projectId!,
                              folderId: null,
                            })
                        : undefined,
                      task:
                        document.projectId && document.taskIdentifier
                          ? {
                              projectId: document.projectId,
                              number: taskNumberOf(document.taskIdentifier),
                            }
                          : undefined,
                    }}
                  />
                </div>
              )}
              <DropdownMenu>
                <DropdownMenuTrigger
                  render={
                    <Button variant="ghost" size="icon" aria-label={`Acciones de ${document.title}`} />
                  }
                >
                  <DotsThreeIcon />
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-fit">
                  <DropdownMenuGroup>
                    <DropdownMenuItem onClick={() => download(document.id)}>
                      <DownloadSimpleIcon />
                      Descargar
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => setDialog({ kind: "versions", document })}>
                      <ClockCounterClockwiseIcon />
                      Versiones
                    </DropdownMenuItem>
                    {everyLevel && document.projectId && document.taskIdentifier && (
                      <DropdownMenuItem
                        render={
                          <Link
                            to="/projects/$projectId/tasks/$taskNumber"
                            params={{
                              projectId: document.projectId,
                              taskNumber: String(taskNumberOf(document.taskIdentifier)),
                            }}
                            search={{ tab: "documents" }}
                          />
                        }
                      >
                        <ListChecksIcon />
                        Abrir la tarea
                      </DropdownMenuItem>
                    )}
                    {everyLevel && document.projectId && (
                      <DropdownMenuItem
                        render={
                          <Link
                            to="/projects/$projectId/documents"
                            params={{ projectId: document.projectId }}
                          />
                        }
                      >
                        <KanbanIcon />
                        Abrir en el proyecto
                      </DropdownMenuItem>
                    )}
                  </DropdownMenuGroup>
                  {canWriteDocument(document) && (
                    <>
                      <DropdownMenuSeparator />
                      <DropdownMenuGroup>
                        <DropdownMenuItem
                          disabled={isProcessing(document) || mutations.uploadVersion.isPending}
                          onClick={() => {
                            versionTarget.current = document
                            versionInput.current?.click()
                          }}
                        >
                          <UploadSimpleIcon />
                          Subir nueva versión
                        </DropdownMenuItem>
                        <DropdownMenuItem onClick={() => setDialog({ kind: "edit", document })}>
                          <PencilSimpleIcon />
                          Editar
                        </DropdownMenuItem>
                        <DropdownMenuItem
                          variant="destructive"
                          onClick={() => setDialog({ kind: "delete", document })}
                        >
                          <TrashIcon />
                          Eliminar
                        </DropdownMenuItem>
                      </DropdownMenuGroup>
                    </>
                  )}
                </DropdownMenuContent>
              </DropdownMenu>
            </li>
          ))}
        </ul>
      )}
      {listedPage && listedPage.total > 0 && (
        <ListPagination
          label="Paginación de documentos"
          page={listedPage.page}
          pages={listedPage.pages}
          pageSize={pageSize}
          total={listedPage.total}
          count={listedPage.items.length}
          onPageChange={(next) => change({ page: next })}
          onPageSizeChange={(next) => change({ pageSize: next })}
        />
      )}
    </>
  )

  return (
    <div className="flex flex-col gap-6">
      {everyLevel && (
        <DocumentStatsCards
          container={container}
          view={view}
          scope={statsScope}
          full={can("indexing:manage")}
        />
      )}

      <div className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative min-w-56 flex-1">
            <MagnifyingGlassIcon className="pointer-events-none absolute top-1/2 left-2 size-3.5 -translate-y-1/2 text-muted-foreground" />
            <Input
              variant="pill"
              value={text}
              onChange={(event) => setText(event.target.value)}
              placeholder={`Buscar por ${searchFields}`}
              aria-label={`Buscar documentos por ${searchFields}`}
              title={`Busca en: ${searchFields}`}
              className="pl-7"
            />
          </div>
          {everyLevel && (
            <Select
              items={LEVEL_ITEMS}
              value={level}
              onValueChange={(value) => value && change({ level: value })}
              disabled={selection.kind !== "all"}
            >
              <SelectTrigger
                variant="pill"
                className="w-44"
                aria-label="Filtrar por ámbito"
                title={
                  selection.kind === "all"
                    ? undefined
                    : "Disponible en «Todos los documentos»: los demás nodos ya acotan el ámbito"
                }
              >
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectGroup>
                  {LEVEL_ITEMS.map((item) => (
                    <SelectItem key={item.value} value={item.value}>
                      {item.label}
                    </SelectItem>
                  ))}
                </SelectGroup>
              </SelectContent>
            </Select>
          )}
          {canWriteAnywhere && withFolders && (
            <Button variant="outline" onClick={() => setDialog({ kind: "new-folder" })}>
              <FolderPlusIcon data-icon="inline-start" />
              Nueva carpeta
            </Button>
          )}
          {canWriteAnywhere && (
            <Button onClick={() => setDialog({ kind: "upload" })}>
              <UploadSimpleIcon data-icon="inline-start" />
              Subir documento
            </Button>
          )}
        </div>

        {notice && (
          <Alert>
            <WarningCircleIcon />
            <AlertDescription className="flex items-center justify-between gap-2">
              {notice}
              <Button
                variant="ghost"
                size="icon-xs"
                aria-label="Cerrar el aviso"
                onClick={() => setNotice(null)}
              >
                <XIcon />
              </Button>
            </AlertDescription>
          </Alert>
        )}

        {search && (
          <p className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <span>
              Buscando «{search}» en {searchFields}
              {everyLevel && selection.kind === "all"
                ? level === "all"
                  ? ", en todos los ámbitos."
                  : `, solo en ${SCOPE_FILTERS[level].label.toLowerCase()}.`
                : "."}
            </span>
            {searchWidened && (
              <Badge variant="secondary" className="gap-1">
                Solo en {nodeLabel}
                <button
                  type="button"
                  className="-mr-1 inline-flex size-3.5 items-center justify-center rounded-full hover:bg-foreground/10"
                  aria-label={`Buscar en todos los documentos, no solo en ${nodeLabel}`}
                  title="Buscar en todos los documentos"
                  onClick={() => selectNode(everyLevel ? { kind: "all" } : { kind: "own", folderId: null })}
                >
                  <XIcon className="size-2.5" />
                </button>
              </Badge>
            )}
          </p>
        )}

        {withFolders ? (
          <div className="grid items-start gap-x-6 gap-y-3 md:grid-cols-[18rem_minmax(0,1fr)]">
            {/* On a phone the tree folds under a button */}
            <div className="flex flex-col gap-2 md:sticky md:top-2 md:max-h-[calc(100vh-1rem)] md:overflow-y-auto">
              <Button
                variant="outline"
                className="justify-between md:hidden"
                aria-expanded={treeOpen}
                onClick={() => setTreeOpen((open) => !open)}
              >
                <span className="truncate">Carpetas · {nodeLabel}</span>
                <CaretDownIcon
                  className={cn("transition-transform", treeOpen && "rotate-180")}
                  data-icon="inline-end"
                />
              </Button>
              <div className={cn("flex-col gap-2 md:flex", treeOpen ? "flex" : "hidden")}>
                <DocumentTree
                  ownFolders={allFolders}
                  ownLabel={everyLevel ? "Organización" : "Documentos"}
                  withAll={everyLevel}
                  projects={everyLevel ? treeProjects : undefined}
                  projectFolders={projectFolders.folders}
                  loadingProjects={projectFolders.loading}
                  selection={selection}
                  onSelect={(next) => {
                    selectNode(next)
                    setTreeOpen(false)
                  }}
                  expanded={expanded}
                  onExpandedChange={setExpanded}
                  canWriteOwn={canWrite}
                  canWriteProject={canWriteProject}
                  counts={counts.data}
                  onRename={(folder) => setDialog({ kind: "rename-folder", folder })}
                  onDelete={(folder) => setDialog({ kind: "delete-folder", folder })}
                />
                {moreProjects > 0 && (
                  <p className="px-1.5 text-xs text-muted-foreground">
                    Hay {moreProjects} proyectos más: usa la búsqueda para encontrar sus documentos.
                  </p>
                )}
              </div>
            </div>
            <div className="flex min-w-0 flex-col gap-3">
              <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
                <div className="flex min-w-0 items-baseline gap-2">
                  <h2 className="truncate text-sm font-medium">{nodeLabel}</h2>
                  {trail.length > 1 && (
                    <span className="truncate text-xs text-muted-foreground">
                      {trail.slice(0, -1).map((folder) => folder.name).join(" / ")}
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-3">
                  {(selection.kind === "own" || selection.kind === "project") && hasSubfolders && (
                    <label className="flex cursor-pointer items-center gap-2 text-xs text-muted-foreground">
                      <Switch
                        size="sm"
                        checked={here}
                        onCheckedChange={(checked) => change({ here: checked })}
                      />
                      Solo esta carpeta
                    </label>
                  )}
                  <Select
                    items={SORT_ITEMS}
                    value={sort}
                    onValueChange={(value) => value && change({ sort: value })}
                  >
                    <SelectTrigger variant="pill" size="sm" aria-label="Ordenar documentos">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectGroup>
                        {SORT_ITEMS.map((item) => (
                          <SelectItem key={item.value} value={item.value}>
                            {item.label}
                          </SelectItem>
                        ))}
                      </SelectGroup>
                    </SelectContent>
                  </Select>
                </div>
              </div>
              {readOnlyNotice && (
                <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
                  <LockSimpleIcon className="size-3.5" />
                  {readOnlyNotice}
                </p>
              )}
              {list}
            </div>
          </div>
        ) : (
          list
        )}
      </div>

      <input
        ref={versionInput}
        type="file"
        accept={ACCEPTED_FILES}
        className="hidden"
        onChange={(event) => {
          onVersionFile(event.target.files?.[0])
          event.target.value = ""
        }}
      />

      {dialog?.kind === "upload" && (
        <UploadDocumentDialog
          open
          onOpenChange={(open) => {
            if (!open) {
              setDialog(null)
              mutations.upload.reset()
            }
          }}
          destinations={destinations}
          initialDestination={defaultDestination}
          folders={withFolders ? branchFolders : null}
          initialFolderId={startFolder}
          pending={mutations.upload.isPending}
          error={mutations.upload.error}
          onUpload={(input, done) =>
            mutations.upload.mutate(input, {
              onSuccess: (document) => {
                toast.add({
                  type: "success",
                  title: "Documento subido",
                  description: `${document.title}: se está procesando.`,
                })
                done()
              },
            })
          }
        />
      )}
      {dialog?.kind === "edit" && (
        <EditDocumentDialog
          document={dialog.document}
          // Only a document of this container's folders can change folder: a document of a
          // project or of a task (listed on the page of the organization) keeps its own
          folders={withFolders && dialog.document.scope === container.scope ? allFolders : null}
          onOpenChange={(open) => {
            if (!open) {
              setDialog(null)
              mutations.update.reset()
            }
          }}
          pending={mutations.update.isPending}
          error={mutations.update.error}
          onSave={(input, done) =>
            mutations.update.mutate(
              {
                documentId: dialog.document.id,
                input:
                  withFolders && dialog.document.scope === container.scope
                    ? input
                    : { title: input.title, description: input.description },
              },
              { onSuccess: done },
            )
          }
        />
      )}
      {dialog?.kind === "versions" && (
        <VersionsDialog
          document={dialog.document}
          onOpenChange={(open) => !open && setDialog(null)}
          onDownload={(versionId) => download(dialog.document.id, versionId)}
        />
      )}
      {(dialog?.kind === "new-folder" || dialog?.kind === "rename-folder") && (
        <FolderNameDialog
          title={dialog.kind === "new-folder" ? "Nueva carpeta" : "Renombrar carpeta"}
          initialName={dialog.kind === "rename-folder" ? dialog.folder.name : ""}
          destinations={dialog.kind === "new-folder" ? destinations : undefined}
          initialDestination={defaultDestination}
          onOpenChange={(open) => {
            if (!open) {
              setDialog(null)
              mutations.createFolder.reset()
              mutations.updateFolder.reset()
            }
          }}
          pending={mutations.createFolder.isPending || mutations.updateFolder.isPending}
          error={mutations.createFolder.error ?? mutations.updateFolder.error}
          onSave={(name, done, destination) => {
            if (dialog.kind !== "new-folder") {
              mutations.updateFolder.mutate(
                { folderId: dialog.folder.id, input: { name } },
                { onSuccess: done },
              )
              return
            }
            const targetProject = destination
              ? destination.container.scope === "organization"
                ? null
                : destination.container.projectId
              : ownProjectId
            // Inside the selected folder when it is in the same place; else at the top level
            const parentId = !destination || destination.key === nodeDestination ? folderId : null
            mutations.createFolder.mutate(
              { name, projectId: targetProject, parentId },
              {
                onSuccess: () => {
                  // The new folder is shown where it was created
                  setExpanded((current) => {
                    const next = new Set(current)
                    if (parentId) next.add(`f:${parentId}`)
                    if (targetProject) {
                      next.add(PROJECTS_KEY)
                      next.add(projectKey(targetProject))
                    } else if (everyLevel) next.add(OWN)
                    return next
                  })
                  done()
                },
              },
            )
          }}
        />
      )}
      <ConfirmDialog
        open={dialog?.kind === "delete"}
        onOpenChange={(open) => !open && setDialog(null)}
        title={`¿Eliminar ${dialog?.kind === "delete" ? dialog.document.title : "el documento"}?`}
        description="Se eliminarán todas sus versiones y dejará de aparecer en las búsquedas. Esta acción no se puede deshacer."
        confirmLabel="Eliminar"
        pending={mutations.remove.isPending}
        onConfirm={() =>
          dialog?.kind === "delete" &&
          mutations.remove.mutate(dialog.document.id, {
            onSuccess: () => setDialog(null),
            onError: (error) =>
              toast.add({
                type: "error",
                title: "No se pudo eliminar",
                description: getDocumentErrorMessage(error),
              }),
          })
        }
      />
      <ConfirmDialog
        open={dialog?.kind === "delete-folder"}
        onOpenChange={(open) => !open && setDialog(null)}
        title={`¿Eliminar la carpeta ${dialog?.kind === "delete-folder" ? dialog.folder.name : ""}?`}
        description="Solo se pueden eliminar carpetas vacías: mueve o elimina antes sus documentos y subcarpetas."
        confirmLabel="Eliminar"
        pending={mutations.removeFolder.isPending}
        onConfirm={() =>
          dialog?.kind === "delete-folder" &&
          mutations.removeFolder.mutate(dialog.folder.id, {
            onSuccess: () => {
              // Deleting the open folder (or one above it) leaves nothing to show: back to the root
              if (trail.some((folder) => folder.id === dialog.folder.id)) change({ selection: branchRoot() })
              setDialog(null)
            },
            onError: (error) =>
              toast.add({
                type: "error",
                title: "No se pudo eliminar la carpeta",
                description: getFolderErrorMessage(error),
              }),
          })
        }
      />
    </div>
  )
}
