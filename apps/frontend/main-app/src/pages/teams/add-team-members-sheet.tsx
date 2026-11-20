import { useState } from "react"
import { CheckIcon, PlusIcon, MagnifyingGlassIcon, UserPlusIcon } from "@phosphor-icons/react"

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
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { useMembers } from "@/hooks/queries/members/use-members"
import { useAddTeamMember } from "@/hooks/queries/teams/use-team-mutations"
import { useDebouncedValue } from "@/hooks/use-debounced-value"
import { getErrorMessage } from "@/lib/http/error-message"

/** Search results shown at once: refine the search to find someone else. */
const RESULTS = 8

interface AddTeamMembersSheetProps {
  teamId: string
  teamName: string
  /** Users already in the team. */
  memberIds: ReadonlySet<string>
}

/** Searches the members of the organization and adds them to the team, one by one. */
export function AddTeamMembersSheet({ teamId, teamName, memberIds }: AddTeamMembersSheetProps) {
  const [open, setOpen] = useState(false)
  const [search, setSearch] = useState("")
  const debouncedSearch = useDebouncedValue(search.trim())
  const candidates = useMembers(
    { page: 1, pageSize: RESULTS, search: debouncedSearch },
    { enabled: open },
  )
  const addMember = useAddTeamMember()

  const onOpenChange = (next: boolean) => {
    setOpen(next)
    if (!next) setSearch("")
  }

  return (
    <FormSheet open={open} onOpenChange={onOpenChange}>
      <FormSheetTrigger render={<Button />}>
        <UserPlusIcon data-icon="inline-start" />
        Añadir miembros
      </FormSheetTrigger>
      <FormSheetContent>
        <FormSheetHeader>
          <FormSheetTitle>Añadir miembros a {teamName}</FormSheetTitle>
          <FormSheetDescription>
            Busca entre los usuarios de la organización por nombre o correo electrónico.
          </FormSheetDescription>
        </FormSheetHeader>
        <FormSheetBody>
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
                    const inTeam = memberIds.has(candidate.id)
                    const adding =
                      addMember.isPending && addMember.variables?.userId === candidate.id
                    return (
                      <li
                        key={candidate.id}
                        className="flex items-center justify-between gap-4 rounded-2xl p-2 hover:bg-muted/50"
                      >
                        <div className="flex min-w-0 flex-col">
                          <span className="flex items-center gap-2 truncate text-sm font-medium">
                            {candidate.fullName?.trim() || candidate.email}
                            {candidate.disabled && <Badge variant="outline">Desactivado</Badge>}
                          </span>
                          <span className="truncate text-xs text-muted-foreground">
                            {candidate.email}
                          </span>
                        </div>
                        {inTeam ? (
                          <Badge variant="secondary">
                            <CheckIcon />
                            En el equipo
                          </Badge>
                        ) : (
                          <Button
                            variant="outline"
                            size="sm"
                            disabled={adding}
                            onClick={() => addMember.mutate({ teamId, userId: candidate.id })}
                            aria-label={`Añadir a ${candidate.fullName?.trim() || candidate.email}`}
                          >
                            {adding ? <Spinner data-icon="inline-start" /> : <PlusIcon data-icon="inline-start" />}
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
