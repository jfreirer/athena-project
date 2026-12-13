import { Fragment, useState, type ReactNode } from "react"
import {
  ArrowLeftIcon,
  ArrowsLeftRightIcon,
  CheckCircleIcon,
  CheckIcon,
  CircleIcon,
  ClockIcon,
  DotsThreeIcon,
  FolderPlusIcon,
  FoldersIcon,
  InfoIcon,
  ListChecksIcon,
  PlusIcon,
  SparkleIcon,
  TrashIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"
import { Link, useNavigate } from "@tanstack/react-router"

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { PageHeader } from "@/components/page-header"
import { SimilarityBar } from "@/components/similarity-bar"
import { TabCount } from "@/components/tab-count"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Textarea } from "@/components/ui/textarea"
import { toast } from "@/components/ui/toast"
import {
  useApplyProjectPlan,
  useDiscardProjectPlanDraft,
  useProjectPlanDraft,
} from "@/hooks/queries/project-plans/use-project-plans"
import { useCreateProject } from "@/hooks/queries/projects/use-project-mutations"
import { aiButtonClassName } from "@/lib/ai-button"
import { formatDuration, parseDuration } from "@/lib/duration"
import { getErrorMessage } from "@/lib/http/error-message"
import { cn } from "@/lib/utils"
import { TaskTypeIcon } from "@/pages/tasks/task-badges"
import { getPlanErrorMessage } from "@/services/project-plans/project-plans.service"
import {
  isGenerating,
  type Draft,
  type DraftStage,
  type PlanInput,
  type ProposedTask,
  type ReferenceProject,
} from "@/services/project-plans/project-plans.types"
import { PROJECT_KEY_PATTERN, sanitizeProjectKey } from "@/services/projects/projects.mappers"
import { getProjectConflict } from "@/services/projects/projects.service"

const STAGES: { stage: DraftStage; label: string }[] = [
  { stage: "searching", label: "Buscando proyectos parecidos" },
  { stage: "reading", label: "Analizando sus tareas" },
  { stage: "planning", label: "Proponiendo la planificación" },
  { stage: "estimating", label: "Calculando estimaciones" },
]

interface EditTask {
  id: string
  title: string
  description: string
  /** Duration as typed ("8h"); empty: not estimated. */
  estimate: string
  proposed: ProposedTask | null
}

interface EditEpic {
  id: string
  title: string
  description: string
  rationale: string | null
  referenceKeys: string[]
  tasks: EditTask[]
}

const newId = () => crypto.randomUUID()

function initialEpics(draft: Draft): EditEpic[] {
  return (draft.epics ?? []).map((epic) => ({
    id: newId(),
    title: epic.title,
    description: epic.description ?? "",
    rationale: epic.rationale,
    referenceKeys: epic.referenceKeys,
    tasks: epic.tasks.map((task) => ({
      id: newId(),
      title: task.title,
      description: task.description ?? "",
      estimate: task.suggestedMinutes ? formatDuration(task.suggestedMinutes) : "",
      proposed: task,
    })),
  }))
}

function Progress({ draft }: { draft: Draft }) {
  const current = STAGES.findIndex((item) => item.stage === draft.stage)
  return (
    <ol className="flex flex-col gap-2 text-sm">
      {STAGES.map((item, index) => {
        const done = current > index
        const active = current === index
        return (
          <li
            key={item.stage}
            className={cn("flex items-center gap-2", !done && !active && "text-muted-foreground")}
          >
            {done ? (
              <CheckCircleIcon className="size-4 shrink-0 text-success" />
            ) : active ? (
              <Spinner className="shrink-0" />
            ) : (
              <CircleIcon className="size-4 shrink-0" />
            )}
            {item.label}
          </li>
        )
      })}
      {draft.status === "pending" && (
        <li className="text-xs text-muted-foreground">En cola, empezará en unos segundos…</li>
      )}
    </ol>
  )
}

function References({ references }: { references: ReferenceProject[] }) {
  if (references.length === 0) {
    return (
      <Alert>
        <WarningCircleIcon />
        <AlertTitle>Sin proyectos de referencia</AlertTitle>
        <AlertDescription>
          No hay proyectos parecidos en la organización: la planificación se ha propuesto solo a
          partir de la descripción y las tareas no tienen estimación.
        </AlertDescription>
      </Alert>
    )
  }
  return (
    <section className="flex flex-col gap-2" aria-labelledby="plan-references-title">
      <h2 id="plan-references-title" className="text-sm font-medium">
        Basada en
      </h2>
      <ul className="grid gap-2 sm:grid-cols-2">
        {references.map((reference) => (
          <li key={reference.projectId} className="flex flex-col gap-1 rounded-2xl border p-3 text-sm">
            <Link
              to="/projects/$projectId"
              params={{ projectId: reference.projectId }}
              target="_blank"
              className="hover:underline"
            >
              <span className="font-mono text-muted-foreground">{reference.key}</span> {reference.name}
            </Link>
            <span className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
              <SimilarityBar value={reference.score} />
              <span>
                {reference.taskCount} tareas · {formatDuration(reference.actualMinutes)} reales
                {reference.estimateMinutes > 0 && ` (${formatDuration(reference.estimateMinutes)} estimadas)`}
              </span>
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}

/** Type of a row of the planning (its icon), at the start of its name. */
function PlanTypeIcon({ type }: { type: "epic" | "task" }) {
  return <TaskTypeIcon type={type} className="size-4" />
}

/** An epic of the planning: the group heading of its tasks in the table. */
function PlanEpicRow({
  epic,
  onChange,
  onAddTask,
  onRemove,
}: {
  epic: EditEpic
  onChange: (change: Partial<EditEpic>) => void
  onAddTask: () => void
  onRemove: () => void
}) {
  const total = epic.tasks.reduce((sum, task) => sum + (parseDuration(task.estimate) ?? 0), 0)
  return (
    <TableRow className="bg-muted/30">
      <TableCell className="border-l border-border/50 align-top whitespace-normal break-words">
        <div className="flex flex-col gap-2">
          <div className="flex items-center gap-2">
            <PlanTypeIcon type="epic" />
            <Input
              value={epic.title}
              onChange={(event) => onChange({ title: event.target.value })}
              maxLength={255}
              aria-label="Título de la épica"
              aria-invalid={!epic.title.trim()}
              className="min-w-0 flex-1 font-medium"
            />
            <span className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap text-xs tabular-nums">
              <ClockIcon className="size-3.5 text-muted-foreground" aria-hidden />
              {formatDuration(total)}
            </span>
          </div>
          <Textarea
            value={epic.description}
            onChange={(event) => onChange({ description: event.target.value })}
            placeholder="Descripción (opcional)"
            aria-label="Descripción de la épica"
            maxLength={20000}
            className="min-h-12 text-xs"
          />
          {(epic.rationale || epic.referenceKeys.length > 0) && (
            <p className="text-[0.6875rem] leading-relaxed text-muted-foreground">
              {epic.rationale}
              {epic.referenceKeys.length > 0 && ` · Referencias: ${epic.referenceKeys.join(", ")}`}
            </p>
          )}
        </div>
      </TableCell>
      <TableCell className="w-12 border-l border-b border-border/50 border-b-transparent bg-background text-right align-middle">
        <DropdownMenu>
          <DropdownMenuTrigger
            render={<Button variant="ghost" size="icon-sm" aria-label="Más acciones de la épica" />}
          >
            <DotsThreeIcon />
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-fit">
            <DropdownMenuGroup>
              <DropdownMenuItem onClick={onAddTask}>
                <PlusIcon />
                Nueva tarea en esta épica
              </DropdownMenuItem>
            </DropdownMenuGroup>
            <DropdownMenuSeparator />
            <DropdownMenuGroup>
              <DropdownMenuItem variant="destructive" onClick={onRemove}>
                <TrashIcon />
                Quitar la épica y sus tareas
              </DropdownMenuItem>
            </DropdownMenuGroup>
          </DropdownMenuContent>
        </DropdownMenu>
      </TableCell>
    </TableRow>
  )
}

/** A task of the planning: a row under its epic. */
function PlanTaskRow({
  task,
  epics,
  epicId,
  onChange,
  onMove,
  onRemove,
}: {
  task: EditTask
  epics: EditEpic[]
  epicId: string
  onChange: (task: EditTask) => void
  onMove: (epicId: string) => void
  onRemove: () => void
}) {
  const invalidEstimate = task.estimate.trim() !== "" && parseDuration(task.estimate) === null
  const proposed = task.proposed
  return (
    <TableRow>
      <TableCell className="border-l border-border/50 align-top whitespace-normal break-words pl-8">
        <div className="flex flex-col gap-2">
          <div className="flex items-center gap-2">
            <PlanTypeIcon type="task" />
            <Input
              value={task.title}
              onChange={(event) => onChange({ ...task, title: event.target.value })}
              maxLength={255}
              aria-label="Título de la tarea"
              aria-invalid={!task.title.trim()}
              className="min-w-0 flex-1"
            />
            <div className="flex shrink-0 items-center gap-1.5">
              <ClockIcon className="size-3.5 text-muted-foreground" aria-hidden />
              <Input
                value={task.estimate}
                onChange={(event) => onChange({ ...task, estimate: event.target.value })}
                placeholder="Sin estimar"
                aria-label="Estimación"
                aria-invalid={invalidEstimate}
                className="w-24"
              />
            </div>
          </div>
          {invalidEstimate && (
            <FieldError errors={[{ message: "Escribe una duración como 8h, 1h 30m o 90m" }]} />
          )}
          <Textarea
            value={task.description}
            onChange={(event) => onChange({ ...task, description: event.target.value })}
            placeholder="Descripción (opcional)"
            aria-label="Descripción de la tarea"
            maxLength={20000}
            className="min-h-12 text-xs"
          />
          {proposed && (
            <p className="text-[0.6875rem] leading-relaxed text-muted-foreground">
              {proposed.suggestedMinutes !== null && proposed.range ? (
                <>
                  Sugerida {formatDuration(proposed.suggestedMinutes)} (entre{" "}
                  {formatDuration(proposed.range.min)} y {formatDuration(proposed.range.max)}) por{" "}
                </>
              ) : (
                <>
                  Sin estimación: no hay suficientes tareas parecidas terminadas
                  {proposed.estimateReferences.length > 0 && ". Parecidas: "}
                </>
              )}
              {proposed.estimateReferences.slice(0, 3).map((reference, index) => (
                <span key={reference.key}>
                  {index > 0 && ", "}
                  <Link
                    to="/projects/$projectId/tasks/$taskNumber"
                    params={{ projectId: reference.projectId, taskNumber: String(reference.number) }}
                    target="_blank"
                    className="hover:underline"
                    title={reference.title}
                  >
                    {reference.key}
                  </Link>{" "}
                  ({formatDuration(reference.actualMinutes)} reales)
                </span>
              ))}
            </p>
          )}
        </div>
      </TableCell>
      <TableCell className="w-12 border-l border-b border-border/50 border-b-transparent text-right align-middle">
        <DropdownMenu>
          <DropdownMenuTrigger
            render={<Button variant="ghost" size="icon-sm" aria-label="Más acciones de la tarea" />}
          >
            <DotsThreeIcon />
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-fit">
            {epics.length > 1 && (
              <>
                <DropdownMenuGroup>
                  {epics
                    .filter((epic) => epic.id !== epicId)
                    .map((epic) => (
                      <DropdownMenuItem key={epic.id} onClick={() => onMove(epic.id)}>
                        <ArrowsLeftRightIcon />
                        Mover a {epic.title || "Épica sin título"}
                      </DropdownMenuItem>
                    ))}
                </DropdownMenuGroup>
                <DropdownMenuSeparator />
              </>
            )}
            <DropdownMenuGroup>
              <DropdownMenuItem variant="destructive" onClick={onRemove}>
                <TrashIcon />
                Quitar la tarea
              </DropdownMenuItem>
            </DropdownMenuGroup>
          </DropdownMenuContent>
        </DropdownMenu>
      </TableCell>
    </TableRow>
  )
}

/** Back link and title of the page. */
function PlanHeader() {
  return (
    <>
      <div>
        <Button
          variant="ghost"
          size="sm"
          className="-ml-2"
          nativeButton={false}
          render={<Link to="/projects" />}
        >
          <ArrowLeftIcon data-icon="inline-start" />
          Proyectos
        </Button>
      </div>

      <PageHeader
        title={
          <span className="inline-flex items-center gap-2">
            <SparkleIcon className="text-ai" aria-hidden />
            Planificación del nuevo proyecto
          </span>
        }
        markClassName="before:bg-ai dark:before:bg-ai"
        description="Propuesta con IA a partir de proyectos parecidos de la organización. Revísala y cámbiala antes de crear el proyecto: no se crea nada hasta que lo confirmes."
      />
    </>
  )
}

function PlanEditor({ draft, notice }: { draft: Draft; notice?: ReactNode }) {
  const navigate = useNavigate()
  const apply = useApplyProjectPlan(draft.id)
  const createProject = useCreateProject()
  const discard = useDiscardProjectPlanDraft()
  const [key, setKey] = useState(draft.key)
  const [name, setName] = useState(draft.name)
  const [description, setDescription] = useState(draft.description)
  const [epics, setEpics] = useState<EditEpic[]>(() => initialEpics(draft))
  const [conflict, setConflict] = useState<"key" | "name" | null>(null)

  const tasks = epics.flatMap((epic) => epic.tasks)
  const estimated = tasks
    .map((task) => parseDuration(task.estimate))
    .filter((minutes): minutes is number => minutes !== null)
  const total = estimated.reduce((sum, minutes) => sum + minutes, 0)
  const invalid =
    !PROJECT_KEY_PATTERN.test(key) ||
    !name.trim() ||
    epics.some((epic) => !epic.title.trim()) ||
    tasks.some(
      (task) =>
        !task.title.trim() || (task.estimate.trim() !== "" && parseDuration(task.estimate) === null),
    )
  const busy = apply.isPending || createProject.isPending || discard.isPending

  const updateEpic = (id: string, change: Partial<EditEpic>) =>
    setEpics((current) => current.map((epic) => (epic.id === id ? { ...epic, ...change } : epic)))
  const updateTask = (epicId: string, task: EditTask) =>
    setEpics((current) =>
      current.map((epic) =>
        epic.id === epicId
          ? { ...epic, tasks: epic.tasks.map((item) => (item.id === task.id ? task : item)) }
          : epic,
      ),
    )
  const moveTask = (fromId: string, task: EditTask, toId: string) =>
    setEpics((current) =>
      current.map((epic) =>
        epic.id === fromId
          ? { ...epic, tasks: epic.tasks.filter((item) => item.id !== task.id) }
          : epic.id === toId
            ? { ...epic, tasks: [...epic.tasks, task] }
            : epic,
      ),
    )

  const project = { key, name: name.trim(), description: description.trim() || null }
  const onError = (error: unknown) => setConflict(getProjectConflict(error))
  const onCreated = (projectId: string, withPlan: boolean) => {
    toast.add({
      type: "success",
      title: "Proyecto creado",
      description: withPlan ? `Con ${epics.length} épicas y ${tasks.length} tareas.` : undefined,
    })
    void navigate({ to: "/projects/$projectId", params: { projectId } })
  }

  const createWithPlan = () => {
    setConflict(null)
    const plan: PlanInput = {
      project,
      epics: epics.map((epic) => ({
        title: epic.title.trim(),
        description: epic.description.trim() || null,
        tasks: epic.tasks.map((task) => ({
          title: task.title.trim(),
          description: task.description.trim() || null,
          estimateMinutes: task.estimate.trim() ? parseDuration(task.estimate) : null,
        })),
      })),
    }
    apply.mutate(plan, { onSuccess: (created) => onCreated(created.project_id, true), onError })
  }

  const createOnlyProject = () => {
    setConflict(null)
    createProject.mutate(project, {
      onSuccess: (created) => {
        discard.mutate(draft.id)
        onCreated(created.id, false)
      },
      onError,
    })
  }

  const error = apply.error ?? createProject.error
  const canCreateWithPlan = !busy && !invalid
  const canCreateOnlyProject = !busy && PROJECT_KEY_PATTERN.test(key) && !!name.trim()
  const actions = (
    <div className="flex flex-wrap items-center justify-end gap-2">
      <Button
        variant="outline"
        className={aiButtonClassName(canCreateWithPlan)}
        disabled={!canCreateWithPlan}
        onClick={createWithPlan}
      >
        {apply.isPending ? <Spinner data-icon="inline-start" /> : <CheckIcon data-icon="inline-start" />}
        Crear proyecto con esta planificación
      </Button>
      <Button
        variant="outline"
        className={aiButtonClassName(canCreateOnlyProject)}
        disabled={!canCreateOnlyProject}
        onClick={createOnlyProject}
      >
        {createProject.isPending ? (
          <Spinner data-icon="inline-start" />
        ) : (
          <FolderPlusIcon data-icon="inline-start" />
        )}
        Crear solo el proyecto
      </Button>
      <Button
        variant="destructive"
        className="bg-destructive text-white hover:bg-destructive/90 dark:bg-destructive dark:text-background dark:hover:bg-destructive/90"
        disabled={busy}
        onClick={() =>
          discard.mutate(draft.id, { onSettled: () => void navigate({ to: "/projects" }) })
        }
      >
        {discard.isPending ? <Spinner data-icon="inline-start" /> : <TrashIcon data-icon="inline-start" />}
        Descartar
      </Button>
    </div>
  )
  return (
    <div className="flex flex-col gap-6">
      <PlanHeader />
      {actions}
      {notice}
      <Tabs defaultValue="project" className="gap-4">
        <TabsList variant="line" className="w-full justify-start">
          <TabsTrigger value="project" className="flex-none">
            <InfoIcon />
            Proyecto
          </TabsTrigger>
          <TabsTrigger value="plan" className="flex-none">
            <ListChecksIcon />
            Planificación
            <TabCount value={tasks.length} />
          </TabsTrigger>
          <TabsTrigger value="references" className="flex-none">
            <FoldersIcon />
            Basada en
            <TabCount value={draft.references.length} />
          </TabsTrigger>
        </TabsList>
        <TabsContent value="project" className="[font-size:inherit] [line-height:inherit]">
          <section className="flex flex-col gap-3" aria-label="Proyecto">
            <FieldGroup className="gap-3">
              <div className="grid gap-3 sm:grid-cols-[1fr_10rem]">
                <Field data-invalid={conflict === "name" || !name.trim()}>
                  <FieldLabel htmlFor="plan-name">Nombre</FieldLabel>
                  <Input id="plan-name" value={name} maxLength={100} onChange={(event) => setName(event.target.value)} />
                  {conflict === "name" && (
                    <FieldError errors={[{ message: "Ya hay un proyecto con ese nombre" }]} />
                  )}
                </Field>
                <Field data-invalid={conflict === "key" || !PROJECT_KEY_PATTERN.test(key)}>
                  <FieldLabel htmlFor="plan-key">Clave</FieldLabel>
                  <Input
                    id="plan-key"
                    value={key}
                    maxLength={10}
                    className="font-mono uppercase"
                    onChange={(event) => setKey(sanitizeProjectKey(event.target.value))}
                  />
                  {conflict === "key" && (
                    <FieldError errors={[{ message: "Ya hay un proyecto con esa clave" }]} />
                  )}
                </Field>
              </div>
              <Field>
                <FieldLabel htmlFor="plan-description">Descripción</FieldLabel>
                <Textarea
                  id="plan-description"
                  value={description}
                  maxLength={2000}
                  onChange={(event) => setDescription(event.target.value)}
                />
              </Field>
            </FieldGroup>
          </section>
        </TabsContent>
        <TabsContent value="plan" className="[font-size:inherit] [line-height:inherit]">
          <section className="flex flex-col gap-3" aria-label="Planificación">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm text-muted-foreground">
                {epics.length} épicas · {tasks.length} tareas · total estimado{" "}
                <span className="font-medium text-foreground">{formatDuration(total)}</span>
                {tasks.length > estimated.length && ` (${tasks.length - estimated.length} sin estimar)`}
              </p>
              <Button
                variant="outline"
                onClick={() =>
                  setEpics((current) => [
                    ...current,
                    { id: newId(), title: "", description: "", rationale: null, referenceKeys: [], tasks: [] },
                  ])
                }
              >
                <PlusIcon data-icon="inline-start" />
                Añadir épica
              </Button>
            </div>
            <Table className="table-fixed">
              <TableHeader>
                <TableRow className="hover:bg-transparent">
                  <TableHead>Título, estimación y descripción</TableHead>
                  <TableHead className="w-12 border-b border-border/50 border-b-transparent">
                    <span className="sr-only">Acciones</span>
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {epics.length === 0 && (
                  <TableRow className="hover:bg-transparent">
                    <TableCell colSpan={2} className="py-2.5 text-muted-foreground">
                      Sin épicas: añade una para empezar.
                    </TableCell>
                  </TableRow>
                )}
                {epics.map((epic) => (
                  <Fragment key={epic.id}>
                    <PlanEpicRow
                      epic={epic}
                      onChange={(change) => updateEpic(epic.id, change)}
                      onAddTask={() =>
                        updateEpic(epic.id, {
                          tasks: [
                            ...epic.tasks,
                            { id: newId(), title: "", description: "", estimate: "", proposed: null },
                          ],
                        })
                      }
                      onRemove={() => setEpics((current) => current.filter((item) => item.id !== epic.id))}
                    />
                    {epic.tasks.map((task) => (
                      <PlanTaskRow
                        key={task.id}
                        task={task}
                        epics={epics}
                        epicId={epic.id}
                        onChange={(changed) => updateTask(epic.id, changed)}
                        onMove={(toId) => moveTask(epic.id, task, toId)}
                        onRemove={() =>
                          updateEpic(epic.id, { tasks: epic.tasks.filter((item) => item.id !== task.id) })
                        }
                      />
                    ))}
                  </Fragment>
                ))}
              </TableBody>
            </Table>
          </section>
        </TabsContent>

        <TabsContent value="references" className="[font-size:inherit] [line-height:inherit]">
          <References references={draft.references} />
        </TabsContent>
      </Tabs>

      {error && !conflict && (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudo crear el proyecto</AlertTitle>
          <AlertDescription>
            {getErrorMessage(error, { 422: "Revisa los datos: hay campos no válidos." })}
          </AlertDescription>
        </Alert>
      )}

    </div>
  )
}

/**
 * Review of the planning proposed for a new project: similar projects it is based
 * on, editable epics and tasks with their suggested estimates, and the creation of
 * the project with all of them at once.
 */
export function ProjectPlanPage({ draftId }: { draftId: string }) {
  const draft = useProjectPlanDraft(draftId)
  const loaded = draft.isPending || draft.isError ? undefined : draft.data

  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      {loaded?.status === "ready" ? (
        <PlanEditor draft={loaded} />
      ) : loaded?.status === "failed" ? (
        <PlanEditor
          draft={{ ...loaded, epics: [] }}
          notice={
            <Alert variant="destructive">
              <WarningCircleIcon />
              <AlertTitle>No se pudo proponer una planificación</AlertTitle>
              <AlertDescription>Puedes crear el proyecto sin planificación.</AlertDescription>
            </Alert>
          }
        />
      ) : (
        <>
          <PlanHeader />
          {draft.isPending ? (
            <Skeleton className="h-40 w-full" />
          ) : draft.isError ? (
            <Alert variant="destructive">
              <WarningCircleIcon />
              <AlertDescription>{getPlanErrorMessage(draft.error)}</AlertDescription>
            </Alert>
          ) : isGenerating(draft.data) ? (
            <div className="flex flex-col gap-3">
              <p className="text-sm font-medium">
                {draft.data.name} · <span className="font-mono">{draft.data.key}</span>
              </p>
              <Progress draft={draft.data} />
            </div>
          ) : (
            <Alert>
              <AlertDescription>
                {draft.data.status === "applied" && draft.data.projectId ? (
                  <>
                    Ya se creó el proyecto con esta planificación.{" "}
                    <Link
                      to="/projects/$projectId"
                      params={{ projectId: draft.data.projectId }}
                      className="underline"
                    >
                      Abrir el proyecto
                    </Link>
                  </>
                ) : (
                  "Esta propuesta se descartó."
                )}
              </AlertDescription>
            </Alert>
          )}
        </>
      )}
    </div>
  )
}
