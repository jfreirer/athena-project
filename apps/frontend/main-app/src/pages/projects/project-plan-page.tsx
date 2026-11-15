import { useState } from "react"
import {
  ArrowLeftIcon,
  CheckCircleIcon,
  CircleIcon,
  PlusIcon,
  TrashIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"
import { Link, useNavigate } from "@tanstack/react-router"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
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
import { Textarea } from "@/components/ui/textarea"
import { toast } from "@/components/ui/toast"
import {
  useApplyProjectPlan,
  useDiscardProjectPlanDraft,
  useProjectPlanDraft,
} from "@/hooks/queries/project-plans/use-project-plans"
import { useCreateProject } from "@/hooks/queries/projects/use-project-mutations"
import { formatDuration, parseDuration } from "@/lib/duration"
import { getErrorMessage } from "@/lib/http/error-message"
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
            className={active ? "flex items-center gap-2" : "flex items-center gap-2 text-muted-foreground"}
          >
            {done ? <CheckCircleIcon /> : active ? <Spinner /> : <CircleIcon />}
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
          <li key={reference.projectId} className="flex flex-col gap-1 rounded-lg border p-3 text-sm">
            <Link
              to="/projects/$projectId"
              params={{ projectId: reference.projectId }}
              target="_blank"
              className="hover:underline"
            >
              <span className="font-mono text-muted-foreground">{reference.key}</span> {reference.name}
            </Link>
            <span className="text-xs text-muted-foreground">
              {Math.round(reference.score * 100)}% parecido · {reference.taskCount} tareas ·{" "}
              {formatDuration(reference.actualMinutes)} reales
              {reference.estimateMinutes > 0 && ` (${formatDuration(reference.estimateMinutes)} estimadas)`}
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}

function TaskEditor({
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
  const items = epics.map((epic) => ({ value: epic.id, label: epic.title || "Épica sin título" }))
  return (
    <li className="flex flex-col gap-2 rounded-lg border p-3">
      <div className="flex flex-wrap items-start gap-2">
        <Input
          value={task.title}
          onChange={(event) => onChange({ ...task, title: event.target.value })}
          maxLength={255}
          aria-label="Título de la tarea"
          aria-invalid={!task.title.trim()}
          className="min-w-48 flex-1"
        />
        <Input
          value={task.estimate}
          onChange={(event) => onChange({ ...task, estimate: event.target.value })}
          placeholder="Sin estimar"
          aria-label="Estimación"
          aria-invalid={invalidEstimate}
          className="w-28"
        />
        {epics.length > 1 && (
          <Select items={items} value={epicId} onValueChange={(value) => value && onMove(value)}>
            <SelectTrigger className="w-44" aria-label="Épica">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectGroup>
                {items.map((item) => (
                  <SelectItem key={item.value} value={item.value}>
                    {item.label}
                  </SelectItem>
                ))}
              </SelectGroup>
            </SelectContent>
          </Select>
        )}
        <Button variant="ghost" size="icon" aria-label="Quitar la tarea" onClick={onRemove}>
          <TrashIcon />
        </Button>
      </div>
      <Textarea
        value={task.description}
        onChange={(event) => onChange({ ...task, description: event.target.value })}
        placeholder="Descripción (opcional)"
        aria-label="Descripción de la tarea"
        maxLength={20000}
        className="min-h-12 text-xs"
      />
      {proposed && (
        <p className="text-xs text-muted-foreground">
          {proposed.suggestedMinutes !== null && proposed.range ? (
            <>
              Sugerida {formatDuration(proposed.suggestedMinutes)} (entre{" "}
              {formatDuration(proposed.range.min)} y {formatDuration(proposed.range.max)}) por{" "}
            </>
          ) : (
            <>Sin estimación: no hay suficientes tareas parecidas terminadas{proposed.estimateReferences.length > 0 && ". Parecidas: "}</>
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
      {invalidEstimate && (
        <FieldError errors={[{ message: "Escribe una duración como 8h, 1h 30m o 90m" }]} />
      )}
    </li>
  )
}

function PlanEditor({ draft }: { draft: Draft }) {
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
  return (
    <div className="flex flex-col gap-6">
      <section className="flex flex-col gap-3 rounded-xl border p-4" aria-label="Proyecto">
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

      <References references={draft.references} />

      <section className="flex flex-col gap-4" aria-labelledby="plan-epics-title">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 id="plan-epics-title" className="text-sm font-medium">
            Planificación
          </h2>
          <p className="text-sm text-muted-foreground">
            {epics.length} épicas · {tasks.length} tareas · total estimado{" "}
            <span className="font-medium text-foreground">{formatDuration(total)}</span>
            {tasks.length > estimated.length && ` (${tasks.length - estimated.length} sin estimar)`}
          </p>
        </div>
        {epics.map((epic) => (
          <div key={epic.id} className="flex flex-col gap-3 rounded-xl border p-4">
            <div className="flex items-start gap-2">
              <Input
                value={epic.title}
                onChange={(event) => updateEpic(epic.id, { title: event.target.value })}
                maxLength={255}
                aria-label="Título de la épica"
                aria-invalid={!epic.title.trim()}
                className="flex-1 font-medium"
              />
              <Badge variant="secondary" className="mt-1.5 tabular-nums">
                {formatDuration(
                  epic.tasks.reduce((sum, task) => sum + (parseDuration(task.estimate) ?? 0), 0),
                )}
              </Badge>
              <Button
                variant="ghost"
                size="icon"
                aria-label="Quitar la épica y sus tareas"
                onClick={() => setEpics((current) => current.filter((item) => item.id !== epic.id))}
              >
                <TrashIcon />
              </Button>
            </div>
            <Textarea
              value={epic.description}
              onChange={(event) => updateEpic(epic.id, { description: event.target.value })}
              placeholder="Descripción (opcional)"
              aria-label="Descripción de la épica"
              maxLength={20000}
              className="min-h-12 text-xs"
            />
            {(epic.rationale || epic.referenceKeys.length > 0) && (
              <p className="text-xs text-muted-foreground">
                {epic.rationale}
                {epic.referenceKeys.length > 0 && ` · Referencias: ${epic.referenceKeys.join(", ")}`}
              </p>
            )}
            <ul className="flex flex-col gap-2">
              {epic.tasks.map((task) => (
                <TaskEditor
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
            </ul>
            <Button
              variant="ghost"
              size="sm"
              className="self-start"
              onClick={() =>
                updateEpic(epic.id, {
                  tasks: [
                    ...epic.tasks,
                    { id: newId(), title: "", description: "", estimate: "", proposed: null },
                  ],
                })
              }
            >
              <PlusIcon data-icon="inline-start" />
              Añadir tarea
            </Button>
          </div>
        ))}
        <Button
          variant="outline"
          className="self-start"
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
      </section>

      {error && !conflict && (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudo crear el proyecto</AlertTitle>
          <AlertDescription>
            {getErrorMessage(error, { 422: "Revisa los datos: hay campos no válidos." })}
          </AlertDescription>
        </Alert>
      )}

      <div className="flex flex-wrap justify-end gap-2 border-t pt-4">
        <Button
          variant="ghost"
          disabled={busy}
          onClick={() =>
            discard.mutate(draft.id, { onSettled: () => void navigate({ to: "/projects" }) })
          }
        >
          Descartar
        </Button>
        <Button variant="outline" disabled={busy || !PROJECT_KEY_PATTERN.test(key) || !name.trim()} onClick={createOnlyProject}>
          {createProject.isPending && <Spinner data-icon="inline-start" />}
          Crear solo el proyecto
        </Button>
        <Button disabled={busy || invalid} onClick={createWithPlan}>
          {apply.isPending && <Spinner data-icon="inline-start" />}
          Crear proyecto con esta planificación
        </Button>
      </div>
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

  return (
    <div className="mx-auto flex w-full max-w-4xl flex-col gap-6">
      <div className="flex flex-col gap-1">
        <Button
          variant="ghost"
          size="sm"
          className="-ml-2 self-start"
          nativeButton={false}
          render={<Link to="/projects" />}
        >
          <ArrowLeftIcon data-icon="inline-start" />
          Proyectos
        </Button>
        <h1 className="text-xl font-semibold">Planificación del nuevo proyecto</h1>
        <p className="text-sm text-muted-foreground">
          Propuesta con IA a partir de proyectos parecidos de la organización. Revísala y cámbiala
          antes de crear el proyecto: no se crea nada hasta que lo confirmes.
        </p>
      </div>

      {draft.isPending ? (
        <Skeleton className="h-40 w-full" />
      ) : draft.isError ? (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertDescription>{getPlanErrorMessage(draft.error)}</AlertDescription>
        </Alert>
      ) : isGenerating(draft.data) ? (
        <div className="flex flex-col gap-3 rounded-xl border p-4">
          <p className="text-sm font-medium">
            {draft.data.name} · <span className="font-mono">{draft.data.key}</span>
          </p>
          <Progress draft={draft.data} />
        </div>
      ) : draft.data.status === "ready" ? (
        <PlanEditor draft={draft.data} />
      ) : draft.data.status === "failed" ? (
        <>
          <Alert variant="destructive">
            <WarningCircleIcon />
            <AlertTitle>No se pudo proponer una planificación</AlertTitle>
            <AlertDescription>Puedes crear el proyecto sin planificación.</AlertDescription>
          </Alert>
          <PlanEditor draft={{ ...draft.data, epics: [] }} />
        </>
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
    </div>
  )
}
