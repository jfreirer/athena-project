import { useCallback, useEffect } from "react"
import { zodResolver } from "@hookform/resolvers/zod"
import { WarningCircleIcon } from "@phosphor-icons/react"
import { Controller, useForm, useWatch } from "react-hook-form"
import { z } from "zod"

import {
  FormSheet,
  FormSheetBody,
  FormSheetClose,
  FormSheetContent,
  FormSheetDescription,
  FormSheetFooter,
  FormSheetForm,
  FormSheetHeader,
  FormSheetRow,
  FormSheetSection,
  FormSheetTitle,
  SubmitShortcut,
} from "@/components/form-sheet"
import { DatePicker } from "@/components/date-picker"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Field,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { toast } from "@/components/ui/toast"
import { useCreateTask, useUpdateTask } from "@/hooks/queries/tasks/use-task-mutations"
import { useWorkflow } from "@/hooks/queries/workflows/use-workflow"
import {
  BUG_SEVERITY_DESCRIPTIONS,
  TASK_TYPE_LABELS,
  taskTypeWords,
  TOP_LEVEL_TYPES,
} from "@/services/tasks/tasks.mappers"
import { formatDuration, parseDuration } from "@/lib/duration"
import { getTaskErrorMessage } from "@/services/tasks/tasks.service"
import type { Task, TaskType } from "@/services/tasks/tasks.types"
import { AssigneeSuggestionButton } from "./assignee-suggestion-button"
import { EstimateSuggestionButton } from "./estimate-suggestion-button"
import { ResolutionFields } from "./bug-resolution"
import { TaskTypeIcon } from "./task-badges"
import {
  BugSeveritySelect,
  TaskAssigneeSelect,
  TaskEpicSelect,
  TaskPrioritySelect,
  TaskStatusSelect,
} from "./task-field-selects"

// Same limits as TaskCreate / BugDetailsInput in the domain API
const taskSchema = z.object({
  type: z.enum(["epic", "task", "bug", "subtask"]),
  title: z.string().trim().min(1, "Introduce un título").max(255, "Máximo 255 caracteres"),
  description: z.string().trim().max(20000, "Máximo 20000 caracteres"),
  // Empty: the workflow's initial status (decided by the API)
  statusId: z.string(),
  priority: z.enum(["low", "medium", "high", "urgent"]),
  assigneeId: z.string().nullable(),
  epicNumber: z.number().nullable(),
  dueDate: z.string(),
  // Free text ("8h", "1h 30m"); empty: not estimated
  estimate: z
    .string()
    .trim()
    .refine((value) => !value || parseDuration(value) !== null, "Escribe una duración como 8h o 1h 30m"),
  severity: z.enum(["blocker", "critical", "major", "minor", "trivial"]),
  stepsToReproduce: z.string().trim().max(20000, "Máximo 20000 caracteres"),
  environment: z.string().trim().max(255, "Máximo 255 caracteres"),
  affectedVersion: z.string().trim().max(50, "Máximo 50 caracteres"),
  // Resolution of a bug: edited from its menu only (empty: not documented)
  resolution: z.enum(["", "fixed", "duplicate", "cannot_reproduce", "wont_fix", "works_as_designed"]),
  rootCause: z.string().trim().max(10000, "Máximo 10000 caracteres"),
  resolutionSummary: z.string().trim().max(10000, "Máximo 10000 caracteres"),
  fixedInVersion: z.string().trim().max(50, "Máximo 50 caracteres"),
})

type TaskFormValues = z.infer<typeof taskSchema>

const TYPE_ITEMS = TOP_LEVEL_TYPES.map((type) => ({
  value: type,
  label: (
    <span className="inline-flex items-center gap-2">
      <TaskTypeIcon type={type} className="size-3.5" />
      {TASK_TYPE_LABELS[type]}
    </span>
  ),
}))

const PLACEHOLDERS: Record<TaskType, string> = {
  epic: "Gestión de proyectos",
  task: "Añadir filtro por estado",
  bug: "El login redirige a una página en blanco",
  subtask: "Escribir los tests",
}

const DESCRIPTIONS: Record<TaskType, string> = {
  epic: "Agrupa tareas y bugs relacionados en un objetivo más grande.",
  task: "Recibirá el siguiente número del proyecto.",
  bug: "Un defecto que hay que corregir. Indica su severidad y cómo reproducirlo.",
  subtask: "",
}

/** Form values of an existing item (the type is fixed). */
function valuesOf(task: Task): TaskFormValues {
  return {
    type: task.type,
    title: task.title,
    description: task.description ?? "",
    statusId: task.status.id,
    priority: task.priority,
    assigneeId: task.assignee?.id ?? null,
    epicNumber: task.parent?.number ?? null,
    dueDate: task.dueDate ?? "",
    estimate: task.estimateMinutes ? formatDuration(task.estimateMinutes) : "",
    severity: task.bug?.severity ?? "major",
    stepsToReproduce: task.bug?.stepsToReproduce ?? "",
    environment: task.bug?.environment ?? "",
    affectedVersion: task.bug?.affectedVersion ?? "",
    resolution: task.bug?.resolution ?? "",
    rootCause: task.bug?.rootCause ?? "",
    resolutionSummary: task.bug?.resolutionSummary ?? "",
    fixedInVersion: task.bug?.fixedInVersion ?? "",
  }
}

/** Body of a PATCH: `null` clears a field, `undefined` leaves it as it is. */
function toUpdateInput(values: TaskFormValues) {
  const bug = values.type === "bug"
  return {
    title: values.title,
    description: values.description || null,
    statusId: values.statusId || undefined,
    priority: values.priority,
    assigneeId: values.assigneeId,
    dueDate: values.dueDate || null,
    estimateMinutes: bug || values.type === "task" ? (parseDuration(values.estimate) ?? null) : undefined,
    parentNumber: values.type === "subtask" ? undefined : values.type === "epic" ? null : values.epicNumber,
    bug: bug
      ? {
          severity: values.severity,
          stepsToReproduce: values.stepsToReproduce || null,
          environment: values.environment || null,
          affectedVersion: values.affectedVersion || null,
          resolution: values.resolution || null,
          rootCause: values.rootCause || null,
          resolutionSummary: values.resolutionSummary || null,
          fixedInVersion: values.fixedInVersion || null,
        }
      : undefined,
  }
}

/** Where the new item goes. Omitted values start empty. */
export interface TaskDefaults {
  type?: Exclude<TaskType, "subtask">
  /** A status of the project's workflow (e.g. the board column). Default: the initial one. */
  statusId?: string
  /** Epic of a new task or bug. */
  epicNumber?: number | null
  assigneeId?: string | null
}

interface TaskFormSheetProps {
  projectId: string
  open: boolean
  onOpenChange: (open: boolean) => void
  /** Edits this item instead of creating one (its type cannot change). */
  task?: Task
  /**
   * Creates a subtask of this task or bug (fixed). Otherwise the user chooses
   * between a task, a bug and an epic.
   */
  parentTask?: Pick<Task, "number" | "identifier" | "title">
  defaults?: TaskDefaults
  onCreated?: (task: Task) => void
}

/** Creates an epic, task, bug or subtask of a project, or edits one (project member or admin). */
export function TaskFormSheet({
  projectId,
  open,
  onOpenChange,
  task,
  parentTask,
  defaults,
  onCreated,
}: TaskFormSheetProps) {
  const createTask = useCreateTask(projectId)
  const updateTask = useUpdateTask(projectId)
  const saving = task ? updateTask.isPending : createTask.isPending
  const failed = task ? updateTask.isError : createTask.isError
  const failure = task ? updateTask.error : createTask.error
  const workflow = useWorkflow(projectId)
  const initialStatusId = workflow.data?.statuses.find((status) => status.isInitial)?.id ?? ""

  const form = useForm<TaskFormValues>({
    resolver: zodResolver(taskSchema),
    mode: "onTouched",
    defaultValues: {
      type: "task",
      title: "",
      description: "",
      statusId: "",
      priority: "medium",
      assigneeId: null,
      epicNumber: null,
      dueDate: "",
      estimate: "",
      severity: "major",
      stepsToReproduce: "",
      environment: "",
      affectedVersion: "",
      resolution: "",
      rootCause: "",
      resolutionSummary: "",
      fixedInVersion: "",
    },
  })
  const type = useWatch({ control: form.control, name: "type" })
  const severity = useWatch({ control: form.control, name: "severity" })
  const resolution = useWatch({ control: form.control, name: "resolution" })
  const watchedTitle = useWatch({ control: form.control, name: "title" })
  const watchedDescription = useWatch({ control: form.control, name: "description" })
  const watchedSteps = useWatch({ control: form.control, name: "stepsToReproduce" })
  const watchedEnvironment = useWatch({ control: form.control, name: "environment" })
  // Editing a task whose scope changed: its estimate may not fit it anymore
  const scopeChanged =
    !!task &&
    (watchedTitle.trim() !== task.title ||
      watchedDescription.trim() !== (task.description ?? "") ||
      (type === "bug" &&
        (watchedSteps.trim() !== (task.bug?.stepsToReproduce ?? "") ||
          watchedEnvironment.trim() !== (task.bug?.environment ?? ""))))
  const rootCause = useWatch({ control: form.control, name: "rootCause" })
  const resolutionSummary = useWatch({ control: form.control, name: "resolutionSummary" })
  const fixedInVersion = useWatch({ control: form.control, name: "fixedInVersion" })

  // Blank form (with the defaults of where it was opened) every time it opens
  const { reset } = form
  const resetMutation = createTask.reset
  const resetUpdate = updateTask.reset
  const taskNumber = task?.number
  const blankValues = useCallback(
    (type: TaskFormValues["type"]): TaskFormValues => ({
      type,
      title: "",
      description: "",
      statusId: defaults?.statusId ?? "",
      priority: "medium",
      assigneeId: defaults?.assigneeId ?? null,
      epicNumber: defaults?.epicNumber ?? null,
      dueDate: "",
      estimate: "",
      severity: "major",
      stepsToReproduce: "",
      environment: "",
      affectedVersion: "",
      resolution: "",
      rootCause: "",
      resolutionSummary: "",
      fixedInVersion: "",
    }),
    [defaults],
  )
  // Keyed by the task's number: a refetch of the same task must not reset what is being typed
  useEffect(() => {
    if (!open) return
    if (task) reset(valuesOf(task))
    else reset(blankValues(parentTask ? "subtask" : (defaults?.type ?? "task")))
    resetMutation()
    resetUpdate()
  }, [open, taskNumber, parentTask, defaults, blankValues, reset, resetMutation, resetUpdate])

  /** `another`: keeps the panel open, blank, to create the next one right away. */
  const submit = (another: boolean) =>
    form.handleSubmit((values) => {
    if (task) {
      updateTask.mutate(
        { number: task.number, input: toUpdateInput(values) },
        {
          onSuccess: (saved) => {
            toast.add({
              type: "success",
              title: "Cambios guardados",
              description: `${saved.identifier} · ${saved.title}`,
            })
            onOpenChange(false)
          },
        },
      )
      return
    }
    createTask.mutate(
      {
        type: values.type,
        title: values.title,
        description: values.description || null,
        statusId: values.statusId || undefined,
        priority: values.priority,
        assigneeId: values.assigneeId,
        dueDate: values.dueDate || null,
        estimateMinutes:
          (values.type === "task" || values.type === "bug") && values.estimate
            ? parseDuration(values.estimate)
            : undefined,
        parentNumber: parentTask
          ? parentTask.number
          : values.type === "epic"
            ? null
            : values.epicNumber,
        bug:
          values.type === "bug"
            ? {
                severity: values.severity,
                stepsToReproduce: values.stepsToReproduce || null,
                environment: values.environment || null,
                affectedVersion: values.affectedVersion || null,
              }
            : undefined,
      },
      {
        onSuccess: (task) => {
          toast.add({
            type: "success",
            title: taskTypeWords(task.type).created,
            description: `${task.identifier} · ${task.title}`,
          })
          onCreated?.(task)
          if (another) {
            // Same type and defaults, nothing else: ready for the next one
            reset(blankValues(values.type))
            requestAnimationFrame(() => document.getElementById("task-title")?.focus())
          } else {
            onOpenChange(false)
          }
        },
      },
    )
  })

  const onSubmit = submit(false)

  return (
    <FormSheet open={open} onOpenChange={onOpenChange} dirty={form.formState.isDirty}>
      <FormSheetContent size="lg">
        <FormSheetHeader>
          <FormSheetTitle>{task ? "Editar" : taskTypeWords(type).new}</FormSheetTitle>
          <FormSheetDescription>
            {task
              ? `${task.identifier} · ${task.title}`
              : parentTask
                ? `Un paso de ${parentTask.identifier} · ${parentTask.title}.`
                : DESCRIPTIONS[type]}
          </FormSheetDescription>
        </FormSheetHeader>
        <FormSheetForm onSubmit={onSubmit}>
          <FormSheetBody className="gap-8">
            {failed && (
              <Alert variant="destructive">
                <WarningCircleIcon />
                <AlertTitle>{task ? "No se pudo guardar" : "No se pudo crear"}</AlertTitle>
                <AlertDescription>{getTaskErrorMessage(failure)}</AlertDescription>
              </Alert>
            )}

            <FieldGroup>
              {!parentTask && !task && (
                <Controller
                  name="type"
                  control={form.control}
                  render={({ field }) => (
                    <Field>
                      <FieldLabel htmlFor="task-type">Tipo</FieldLabel>
                      <Select
                        items={TYPE_ITEMS}
                        value={field.value}
                        onValueChange={(value) => value && field.onChange(value)}
                      >
                        <SelectTrigger id="task-type" className="w-full">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectGroup>
                            {TYPE_ITEMS.map((item) => (
                              <SelectItem key={item.value} value={item.value}>
                                {item.label}
                              </SelectItem>
                            ))}
                          </SelectGroup>
                        </SelectContent>
                      </Select>
                    </Field>
                  )}
                />
              )}
              <Controller
                name="title"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="task-title">Título</FieldLabel>
                    <Input
                      {...field}
                      id="task-title"
                      autoComplete="off"
                      autoFocus
                      placeholder={PLACEHOLDERS[type]}
                      aria-invalid={fieldState.invalid}
                    />
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
              <Controller
                name="description"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="task-description" optional>
                      Descripción
                    </FieldLabel>
                    <Textarea
                      {...field}
                      id="task-description"
                      placeholder={type === "bug" ? "Qué ocurre y qué debería ocurrir" : undefined}
                      aria-invalid={fieldState.invalid}
                    />
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
            </FieldGroup>

            {type === "bug" && (
              <FormSheetSection title="Datos del bug">
                <FieldGroup>
                  <Controller
                    name="severity"
                    control={form.control}
                    render={({ field }) => (
                      <Field>
                        <FieldLabel htmlFor="bug-severity">Severidad</FieldLabel>
                        <BugSeveritySelect
                          id="bug-severity"
                          value={field.value}
                          onChange={field.onChange}
                        />
                        <FieldDescription>{BUG_SEVERITY_DESCRIPTIONS[severity]}</FieldDescription>
                      </Field>
                    )}
                  />
                  <Controller
                    name="stepsToReproduce"
                    control={form.control}
                    render={({ field, fieldState }) => (
                      <Field data-invalid={fieldState.invalid}>
                        <FieldLabel htmlFor="bug-steps" optional>
                          Pasos para reproducir
                        </FieldLabel>
                        <Textarea
                          {...field}
                          id="bug-steps"
                          className="font-mono text-xs"
                          placeholder={"1. Cerrar sesión\n2. Abrir la URL de un proyecto\n3. Iniciar sesión"}
                          aria-invalid={fieldState.invalid}
                        />
                        {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                      </Field>
                    )}
                  />
                  <FormSheetRow>
                    <Controller
                      name="environment"
                      control={form.control}
                      render={({ field, fieldState }) => (
                        <Field data-invalid={fieldState.invalid}>
                          <FieldLabel htmlFor="bug-environment" optional>
                            Entorno
                          </FieldLabel>
                          <Input
                            {...field}
                            id="bug-environment"
                            autoComplete="off"
                            placeholder="Safari 18 / macOS"
                            aria-invalid={fieldState.invalid}
                          />
                          {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                        </Field>
                      )}
                    />
                    <Controller
                      name="affectedVersion"
                      control={form.control}
                      render={({ field, fieldState }) => (
                        <Field data-invalid={fieldState.invalid}>
                          <FieldLabel htmlFor="bug-version" optional>
                            Versión afectada
                          </FieldLabel>
                          <Input
                            {...field}
                            id="bug-version"
                            autoComplete="off"
                            placeholder="1.4.0"
                            aria-invalid={fieldState.invalid}
                          />
                          {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                        </Field>
                      )}
                    />
                  </FormSheetRow>
                </FieldGroup>
              </FormSheetSection>
            )}

            <FormSheetSection title="Detalles">
              <FieldGroup>
                <FormSheetRow>
                  <Controller
                    name="statusId"
                    control={form.control}
                    render={({ field }) => (
                      <Field>
                        <FieldLabel htmlFor="task-status">Estado</FieldLabel>
                        <TaskStatusSelect
                          id="task-status"
                          projectId={projectId}
                          value={field.value || initialStatusId}
                          onChange={field.onChange}
                        />
                      </Field>
                    )}
                  />
                  <Controller
                    name="priority"
                    control={form.control}
                    render={({ field }) => (
                      <Field>
                        <FieldLabel htmlFor="task-priority">Prioridad</FieldLabel>
                        <TaskPrioritySelect
                          id="task-priority"
                          value={field.value}
                          onChange={field.onChange}
                        />
                      </Field>
                    )}
                  />
                </FormSheetRow>
                <FormSheetRow>
                  <Controller
                    name="assigneeId"
                    control={form.control}
                    render={({ field }) => (
                      <Field>
                        <FieldLabel htmlFor="task-assignee" optional>
                          Responsable
                        </FieldLabel>
                        <div className="flex gap-2">
                          <TaskAssigneeSelect
                            id="task-assignee"
                            projectId={projectId}
                            value={field.value}
                            onChange={field.onChange}
                            className="min-w-0 flex-1"
                          />
                          <AssigneeSuggestionButton
                            projectId={projectId}
                            getDraft={() => {
                              const values = form.getValues()
                              const title = values.title.trim()
                              if (!title || (values.type !== "task" && values.type !== "bug")) {
                                return null
                              }
                              return {
                                type: values.type,
                                title,
                                description: values.description,
                                taskId: task?.id ?? null,
                              }
                            }}
                            onUse={(userId) =>
                              form.setValue("assigneeId", userId, {
                                shouldDirty: true,
                                shouldValidate: true,
                              })
                            }
                          />
                        </div>
                      </Field>
                    )}
                  />
                  <Controller
                    name="dueDate"
                    control={form.control}
                    render={({ field }) => (
                      <Field>
                        <FieldLabel htmlFor="task-due-date" optional>
                          Fecha límite
                        </FieldLabel>
                        <DatePicker
                          id="task-due-date"
                          value={field.value || null}
                          onChange={(value) => field.onChange(value ?? "")}
                          placeholder="Sin fecha"
                          clearable
                        />
                      </Field>
                    )}
                  />
                </FormSheetRow>
              </FieldGroup>
            </FormSheetSection>

            {type === "bug" && task && (
              <FormSheetSection title="Resolución">
                <ResolutionFields
                  draft={{
                    resolution: resolution || null,
                    rootCause,
                    resolutionSummary,
                    fixedInVersion,
                  }}
                  onChange={(next) => {
                    form.setValue("resolution", next.resolution ?? "", { shouldDirty: true })
                    form.setValue("rootCause", next.rootCause, { shouldDirty: true })
                    form.setValue("resolutionSummary", next.resolutionSummary, { shouldDirty: true })
                    form.setValue("fixedInVersion", next.fixedInVersion, { shouldDirty: true })
                  }}
                  idPrefix="task-bug"
                />
              </FormSheetSection>
            )}

            {(type === "task" || type === "bug") && (
              <FormSheetSection title="Planificación">
                <FieldGroup>
                  <Controller
                    name="estimate"
                    control={form.control}
                    render={({ field, fieldState }) => (
                      <Field data-invalid={fieldState.invalid}>
                        <FieldLabel htmlFor="task-estimate" optional>
                          Estimación
                        </FieldLabel>
                        <div className="flex gap-2">
                          <Input
                            {...field}
                            id="task-estimate"
                            autoComplete="off"
                            placeholder="8h"
                            aria-invalid={fieldState.invalid}
                          />
                          <EstimateSuggestionButton
                            projectId={projectId}
                            getDraft={() => {
                              const values = form.getValues()
                              const title = values.title.trim()
                              if (!title || (values.type !== "task" && values.type !== "bug")) {
                                return null
                              }
                              return {
                                type: values.type,
                                title,
                                description: values.description,
                                stepsToReproduce: values.stepsToReproduce,
                                environment: values.environment,
                                taskId: task?.id,
                              }
                            }}
                            onUse={(minutes) =>
                              form.setValue("estimate", formatDuration(minutes), {
                                shouldDirty: true,
                                shouldValidate: true,
                              })
                            }
                          />
                        </div>
                        <FieldDescription>
                          Tiempo previsto, para compararlo con el registrado.
                        </FieldDescription>
                        {scopeChanged && (
                          <p className="text-xs text-warning">
                            El alcance ha cambiado: revisa la estimación con el botón de sugerencia.
                          </p>
                        )}
                        {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                      </Field>
                    )}
                  />
                  {!parentTask && (
                    <Controller
                      name="epicNumber"
                      control={form.control}
                      render={({ field }) => (
                        <Field>
                          <FieldLabel htmlFor="task-epic" optional>
                            Épica
                          </FieldLabel>
                          <TaskEpicSelect
                            id="task-epic"
                            projectId={projectId}
                            value={field.value}
                            onChange={field.onChange}
                          />
                        </Field>
                      )}
                    />
                  )}
                </FieldGroup>
              </FormSheetSection>
            )}
          </FormSheetBody>
          <FormSheetFooter>
            <FormSheetClose render={<Button variant="outline" />}>Cancelar</FormSheetClose>
            {!task && (
              <Button
                type="button"
                variant="outline"
                disabled={saving}
                onClick={() => void submit(true)()}
              >
                Crear y añadir otra
              </Button>
            )}
            <Button type="submit" disabled={saving}>
              {saving && <Spinner data-icon="inline-start" />}
              {task ? "Guardar" : "Crear"}
              <SubmitShortcut />
            </Button>
          </FormSheetFooter>
        </FormSheetForm>
      </FormSheetContent>
    </FormSheet>
  )
}
