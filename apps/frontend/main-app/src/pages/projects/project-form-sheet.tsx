import { useEffect, useRef } from "react"
import { zodResolver } from "@hookform/resolvers/zod"
import { ArrowRightIcon, SparkleIcon, WarningCircleIcon } from "@phosphor-icons/react"
import { Link, useNavigate } from "@tanstack/react-router"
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
  FormSheetTitle,
  SubmitShortcut,
} from "@/components/form-sheet"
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
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { toast } from "@/components/ui/toast"
import {
  useCreateProjectPlanDraft,
  useOpenProjectPlanDrafts,
} from "@/hooks/queries/project-plans/use-project-plans"
import { useCreateProject, useUpdateProject } from "@/hooks/queries/projects/use-project-mutations"
import { formatRelative } from "@/lib/format"
import { getErrorMessage } from "@/lib/http/error-message"
import { aiButtonClassName } from "@/lib/ai-button"
import {
  PROJECT_KEY_PATTERN,
  sanitizeProjectKey,
  suggestProjectKey,
} from "@/services/projects/projects.mappers"
import { getPlanErrorMessage } from "@/services/project-plans/project-plans.service"
import {
  isGenerating,
  MIN_PLAN_DESCRIPTION,
  type Draft,
} from "@/services/project-plans/project-plans.types"
import { getProjectConflict } from "@/services/projects/projects.service"
import type { Project } from "@/services/projects/projects.types"

// Same limits as ProjectCreate/ProjectUpdate in the domain API
const projectSchema = z.object({
  key: z
    .string()
    .min(1, "Introduce una clave")
    .regex(/^[A-Z]/, "Debe empezar por una letra")
    .min(2, "Mínimo 2 caracteres")
    .max(10, "Máximo 10 caracteres")
    .regex(PROJECT_KEY_PATTERN, "Solo letras y números"),
  name: z.string().trim().min(1, "Introduce un nombre").max(100, "Máximo 100 caracteres"),
  description: z.string().trim().max(2000, "Máximo 2000 caracteres"),
})

type ProjectFormValues = z.infer<typeof projectSchema>

interface ProjectFormSheetProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  /** Project to edit. Omit it to create a new one. */
  project?: Project
  onSaved?: (project: Project) => void
}

/**
 * Create a project (organization admin) or edit its name and description (project
 * admin). The key is chosen on creation and cannot be changed afterwards.
 */
export function ProjectFormSheet({ open, onOpenChange, project, onSaved }: ProjectFormSheetProps) {
  const isEdit = !!project
  const createProject = useCreateProject()
  const updateProject = useUpdateProject()
  const mutation = isEdit ? updateProject : createProject

  const form = useForm<ProjectFormValues>({
    resolver: zodResolver(projectSchema),
    mode: "onTouched",
    defaultValues: { key: "", name: "", description: "" },
  })
  const key = useWatch({ control: form.control, name: "key" })
  const description = useWatch({ control: form.control, name: "description" })
  const createDraft = useCreateProjectPlanDraft()
  const openDrafts = useOpenProjectPlanDrafts(open && !isEdit)
  const navigate = useNavigate()
  const canPlan = !isEdit && description.trim().length >= MIN_PLAN_DESCRIPTION
  // The key follows the name (suggestProjectKey) until the user types one
  const keyEdited = useRef(false)

  // Load the project (or blank values) every time the panel opens
  const { reset } = form
  const resetCreate = createProject.reset
  const resetUpdate = updateProject.reset
  const resetDraft = createDraft.reset
  useEffect(() => {
    if (!open) return
    reset({
      key: project?.key ?? "",
      name: project?.name ?? "",
      description: project?.description ?? "",
    })
    keyEdited.current = false
    resetCreate()
    resetUpdate()
    resetDraft()
  }, [open, project, reset, resetCreate, resetUpdate, resetDraft])

  // A duplicated key or name is shown on its field, not as a generic error
  const conflict = getProjectConflict(mutation.error)

  const onSuccess = (saved: Project) => {
    toast.add({
      type: "success",
      title: isEdit ? "Proyecto actualizado" : "Proyecto creado",
      description: isEdit ? undefined : `Ya puedes añadir miembros a ${saved.name}.`,
    })
    onOpenChange(false)
    onSaved?.(saved)
  }

  const onError = (error: unknown) => {
    const field = getProjectConflict(error)
    if (field === "key") form.setError("key", { message: "Ya hay un proyecto con esa clave" })
    if (field === "name") form.setError("name", { message: "Ya hay un proyecto con ese nombre" })
  }

  const onSubmit = form.handleSubmit(({ key, name, description }) => {
    if (project) {
      updateProject.mutate(
        { projectId: project.id, input: { name, description: description || null } },
        { onSuccess, onError },
      )
    } else {
      createProject.mutate({ key, name, description: description || null }, { onSuccess, onError })
    }
  })

  // Ask rag-api for a planning and review it on its own page (the project is created there)
  const onPlan = form.handleSubmit(({ key, name, description }) => {
    createDraft.mutate(
      { key, name, description },
      {
        onSuccess: (draft) => {
          onOpenChange(false)
          void navigate({ to: "/projects/plan/$draftId", params: { draftId: draft.id } })
        },
      },
    )
  })

  return (
    <FormSheet open={open} onOpenChange={onOpenChange} dirty={form.formState.isDirty}>
      <FormSheetContent>
        <FormSheetHeader>
          <FormSheetTitle>{isEdit ? "Editar proyecto" : "Nuevo proyecto"}</FormSheetTitle>
          <FormSheetDescription>
            {isEdit
              ? "Cambia el nombre o la descripción del proyecto."
              : "Serás su propietario y podrás añadir a otras personas de la organización."}
          </FormSheetDescription>
        </FormSheetHeader>
        <FormSheetForm onSubmit={onSubmit}>
          <FormSheetBody>
            <FieldGroup>
              {!isEdit && !!openDrafts.data?.length && (
                <PendingDrafts drafts={openDrafts.data} onOpen={() => onOpenChange(false)} />
              )}
              {createDraft.isError && (
                <Alert variant="destructive">
                  <WarningCircleIcon />
                  <AlertTitle>No se pudo proponer una planificación</AlertTitle>
                  <AlertDescription>
                    {getPlanErrorMessage(createDraft.error)} Puedes crear el proyecto igualmente.
                  </AlertDescription>
                </Alert>
              )}
              {mutation.isError && !conflict && (
                <Alert variant="destructive">
                  <WarningCircleIcon />
                  <AlertTitle>No se pudo guardar</AlertTitle>
                  <AlertDescription>
                    {getErrorMessage(mutation.error, {
                      404: "El proyecto ya no existe. Recarga la página.",
                      422: "Los datos introducidos no son válidos.",
                    })}
                  </AlertDescription>
                </Alert>
              )}
              <Controller
                name="name"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="project-name">Nombre</FieldLabel>
                    <Input
                      {...field}
                      onChange={(event) => {
                        field.onChange(event)
                        if (!isEdit && !keyEdited.current) {
                          form.setValue("key", suggestProjectKey(event.target.value), {
                            shouldValidate: form.formState.isSubmitted,
                          })
                        }
                      }}
                      id="project-name"
                      autoComplete="off"
                      autoFocus
                      placeholder="Athena"
                      aria-invalid={fieldState.invalid}
                    />
                    <FieldDescription>Único en la organización.</FieldDescription>
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
              <Controller
                name="key"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid} data-disabled={isEdit || undefined}>
                    <FieldLabel htmlFor="project-key">Clave</FieldLabel>
                    <Input
                      {...field}
                      onChange={(event) => {
                        const value = sanitizeProjectKey(event.target.value)
                        // Clearing the key lets the name suggest it again
                        keyEdited.current = value !== ""
                        field.onChange(value)
                      }}
                      id="project-key"
                      autoComplete="off"
                      spellCheck={false}
                      maxLength={10}
                      disabled={isEdit}
                      placeholder="ATH"
                      className="font-mono tracking-wide uppercase"
                      aria-invalid={fieldState.invalid}
                    />
                    <FieldDescription>
                      {isEdit
                        ? "No se puede cambiar: identifica las tareas del proyecto."
                        : PROJECT_KEY_PATTERN.test(key)
                          ? `Las tareas se numerarán ${key}-1, ${key}-2… No se podrá cambiar.`
                          : "De 2 a 10 letras o números, empezando por una letra. No se podrá cambiar."}
                    </FieldDescription>
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
              <Controller
                name="description"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="project-description" optional>
                      Descripción
                    </FieldLabel>
                    <Textarea
                      {...field}
                      id="project-description"
                      placeholder="Plataforma de gestión de proyectos y documentación"
                      aria-invalid={fieldState.invalid}
                    />
                    {!isEdit && (
                      <FieldDescription>
                        {`Con al menos ${MIN_PLAN_DESCRIPTION} caracteres puedes pedir una planificación en épicas y tareas basada en proyectos parecidos.`}
                      </FieldDescription>
                    )}
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
            </FieldGroup>
          </FormSheetBody>
          <FormSheetFooter>
            <FormSheetClose render={<Button variant="outline" />}>Cancelar</FormSheetClose>
            {!isEdit && (
              <Button
                type="button"
                variant="outline"
                className={aiButtonClassName(
                  canPlan && !createDraft.isPending && !mutation.isPending,
                )}
                disabled={!canPlan || createDraft.isPending || mutation.isPending}
                title={
                  canPlan
                    ? undefined
                    : `Escribe una descripción de al menos ${MIN_PLAN_DESCRIPTION} caracteres`
                }
                onClick={() => void onPlan()}
              >
                {createDraft.isPending ? (
                  <Spinner data-icon="inline-start" />
                ) : (
                  <SparkleIcon data-icon="inline-start" />
                )}
                Proponer planificación
              </Button>
            )}
            <Button type="submit" disabled={mutation.isPending || createDraft.isPending}>
              {mutation.isPending && <Spinner data-icon="inline-start" />}
              {isEdit ? "Guardar" : "Crear"}
            <SubmitShortcut />
            </Button>
          </FormSheetFooter>
        </FormSheetForm>
      </FormSheetContent>
    </FormSheet>
  )
}

const DRAFT_STATE: Record<"generating" | "ready" | "failed", string> = {
  generating: "Generándose…",
  ready: "Lista para revisar",
  failed: "No se pudo generar",
}

/** Planning proposals the user left without applying or discarding, to resume them. */
function PendingDrafts({ drafts, onOpen }: { drafts: Draft[]; onOpen: () => void }) {
  return (
    <Alert className="border-ai bg-ai text-ai-foreground">
      <SparkleIcon />
      <AlertTitle>
        {drafts.length === 1
          ? "Tienes una propuesta de planificación sin terminar"
          : `Tienes ${drafts.length} propuestas de planificación sin terminar`}
      </AlertTitle>
      <AlertDescription className="text-ai-foreground">
        <ul className="mt-1 flex flex-col gap-1">
          {drafts.map((draft) => (
            <li key={draft.id}>
              <Link
                to="/projects/plan/$draftId"
                params={{ draftId: draft.id }}
                onClick={onOpen}
                className="flex flex-col hover:opacity-80"
              >
                <span className="inline-flex items-center gap-1">
                  <span className="font-medium">{draft.name}</span>
                  <span className="font-mono">{draft.key}</span>
                  <ArrowRightIcon className="size-3" aria-hidden />
                </span>
                <span>
                  {DRAFT_STATE[isGenerating(draft) ? "generating" : draft.status === "failed" ? "failed" : "ready"]}{" "}
                  · {formatRelative(draft.createdAt)}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      </AlertDescription>
    </Alert>
  )
}
