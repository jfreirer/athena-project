import { useState } from "react"
import { MagnifyingGlassIcon, PlusIcon, UserPlusIcon } from "@phosphor-icons/react"

import {
  FormSheet,
  FormSheetBody,
  FormSheetClose,
  FormSheetContent,
  FormSheetDescription,
  FormSheetFooter,
  FormSheetHeader,
  FormSheetTitle,
  FormSheetTrigger,
} from "@/components/form-sheet"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "@/components/ui/empty"
import { Field, FieldDescription, FieldLabel } from "@/components/ui/field"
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
import { useMembers } from "@/hooks/queries/members/use-members"
import { useAddProjectMember } from "@/hooks/queries/projects/use-project-mutations"
import { useDebouncedValue } from "@/hooks/use-debounced-value"
import { getErrorMessage } from "@/lib/http/error-message"
import {
  PROJECT_ROLE_DESCRIPTIONS,
  PROJECT_ROLE_LABELS,
  PROJECT_ROLES,
} from "@/services/projects/projects.mappers"
import type { ProjectRole } from "@/services/projects/projects.types"
import { TaskAssigneeAvatar } from "@/pages/tasks/task-badges"
import { ProjectRoleBadge } from "./project-badges"

/** Search results shown at once: refine the search to find someone else. */
const RESULTS = 8

const ROLE_ITEMS = PROJECT_ROLES.map((role) => ({ value: role, label: PROJECT_ROLE_LABELS[role] }))

interface AddProjectMembersSheetProps {
  projectId: string
  projectName: string
  /** Role of each user already in the project. */
  memberRoles: ReadonlyMap<string, ProjectRole>
}

/**
 * Searches the members of the organization and adds them to the project, one by one,
 * with the role chosen at the top.
 */
export function AddProjectMembersSheet({
  projectId,
  projectName,
  memberRoles,
}: AddProjectMembersSheetProps) {
  const [open, setOpen] = useState(false)
  const [search, setSearch] = useState("")
  const [role, setRole] = useState<ProjectRole>("member")
  const debouncedSearch = useDebouncedValue(search.trim())
  const candidates = useMembers(
    { page: 1, pageSize: RESULTS, search: debouncedSearch },
    { enabled: open },
  )
  const addMember = useAddProjectMember()

  const onOpenChange = (next: boolean) => {
    setOpen(next)
    if (!next) {
      setSearch("")
      setRole("member")
    }
  }

  return (
    <FormSheet open={open} onOpenChange={onOpenChange}>
      <FormSheetTrigger render={<Button />}>
        <UserPlusIcon data-icon="inline-start" />
        Añadir miembros
      </FormSheetTrigger>
      <FormSheetContent>
        <FormSheetHeader>
          <FormSheetTitle>Añadir miembros a {projectName}</FormSheetTitle>
          <FormSheetDescription>
            Busca entre los usuarios de la organización por nombre o correo electrónico.
          </FormSheetDescription>
        </FormSheetHeader>
        <FormSheetBody>
          <Field>
            <FieldLabel htmlFor="project-member-role">Añadir como</FieldLabel>
            <Select
              items={ROLE_ITEMS}
              value={role}
              onValueChange={(value) => value && setRole(value)}
            >
              <SelectTrigger id="project-member-role" className="w-full">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectGroup>
                  {ROLE_ITEMS.map((item) => (
                    <SelectItem key={item.value} value={item.value}>
                      {item.label}
                    </SelectItem>
                  ))}
                </SelectGroup>
              </SelectContent>
            </Select>
            <FieldDescription>{PROJECT_ROLE_DESCRIPTIONS[role]}</FieldDescription>
          </Field>

          <div className="relative">
            <MagnifyingGlassIcon className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              variant="pill"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Buscar usuarios…"
              aria-label="Buscar usuarios"
              autoFocus
              className="pl-8"
            />
          </div>

          <div className="flex flex-1 flex-col gap-1" aria-live="polite">
            {candidates.isPending ? (
              Array.from({ length: 4 }, (_, index) => (
                <div key={index} className="flex items-center justify-between gap-4 p-2">
                  <div className="flex flex-1 flex-col gap-1.5">
                    <Skeleton className="h-4 w-32" />
                    <Skeleton className="h-3 w-48" />
                  </div>
                  <Skeleton className="h-7 w-20" />
                </div>
              ))
            ) : candidates.isError ? (
              <p className="p-2 text-sm text-destructive">{getErrorMessage(candidates.error)}</p>
            ) : candidates.data.items.length === 0 ? (
              <Empty>
                <EmptyHeader>
                  <EmptyTitle>Sin resultados</EmptyTitle>
                  <EmptyDescription>
                    {debouncedSearch
                      ? `Nadie de la organización coincide con «${debouncedSearch}».`
                      : "La organización no tiene usuarios."}
                  </EmptyDescription>
                </EmptyHeader>
              </Empty>
            ) : (
              <>
                <ul className="flex flex-col gap-1">
                  {candidates.data.items.map((candidate) => {
                    const currentRole = memberRoles.get(candidate.id)
                    const name = candidate.fullName?.trim() || candidate.email
                    const adding =
                      addMember.isPending && addMember.variables?.userId === candidate.id
                    return (
                      <li
                        key={candidate.id}
                        className="flex items-center justify-between gap-4 rounded-2xl p-2 hover:bg-muted/50"
                      >
                        <div className="flex min-w-0 items-center gap-3">
                          <TaskAssigneeAvatar assignee={candidate} />
                          <div className="flex min-w-0 flex-col">
                            <span className="flex items-center gap-2 truncate text-sm font-medium">
                              {name}
                              {candidate.disabled && <Badge variant="outline">Desactivado</Badge>}
                            </span>
                            {candidate.teams.length > 0 && (
                              <span className="mt-1 flex flex-wrap gap-1">
                                {candidate.teams.map((team) => (
                                  <Badge
                                    key={team.id}
                                    variant="secondary"
                                    className="h-4 px-1.5 text-[0.625rem]"
                                    title={team.description ?? undefined}
                                  >
                                    {team.name}
                                  </Badge>
                                ))}
                              </span>
                            )}
                          </div>
                        </div>
                        {currentRole ? (
                          <ProjectRoleBadge role={currentRole} />
                        ) : (
                          <Button
                            variant="outline"
                            size="sm"
                            disabled={adding}
                            onClick={() =>
                              addMember.mutate({ projectId, userId: candidate.id, role })
                            }
                            aria-label={`Añadir a ${name} como ${PROJECT_ROLE_LABELS[role].toLowerCase()}`}
                          >
                            {adding ? (
                              <Spinner data-icon="inline-start" />
                            ) : (
                              <PlusIcon data-icon="inline-start" />
                            )}
                            Añadir
                          </Button>
                        )}
                      </li>
                    )
                  })}
                </ul>
                {candidates.data.total > candidates.data.items.length && (
                  <p className="px-2 pt-1 text-xs text-muted-foreground">
                    Mostrando {candidates.data.items.length} de {candidates.data.total}. Afina la
                    búsqueda para encontrar a otras personas.
                  </p>
                )}
              </>
            )}
          </div>
        </FormSheetBody>
        <FormSheetFooter>
          <FormSheetClose render={<Button variant="outline" />}>Hecho</FormSheetClose>
        </FormSheetFooter>
      </FormSheetContent>
    </FormSheet>
  )
}
