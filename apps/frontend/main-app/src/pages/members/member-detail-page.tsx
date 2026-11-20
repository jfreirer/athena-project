import { useEffect, useRef, useState } from "react"
import { Link, useNavigate } from "@tanstack/react-router"
import {
  ArrowLeftIcon,
  InfoIcon,
  PencilSimpleIcon,
  UserCircleMinusIcon,
  UsersThreeIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

import { Forbidden } from "@/components/forbidden"
import { HEADER_MARK } from "@/components/page-header"
import { RoleBadge } from "@/components/role-badge"
import { TabCount } from "@/components/tab-count"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import { Skeleton } from "@/components/ui/skeleton"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useMember } from "@/hooks/queries/members/use-member"
import { useCurrentOrganization } from "@/hooks/queries/organizations/use-current-organization"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { usePermissions } from "@/hooks/use-permissions"
import { useUrlTab } from "@/hooks/use-url-tab"
import { formatDate, plural } from "@/lib/format"
import { cn } from "@/lib/utils"
import { ApiError } from "@/lib/http/api-error"
import { getErrorMessage, isForbidden } from "@/lib/http/error-message"
import {
  ORGANIZATION_ROLE_DESCRIPTIONS,
  ORGANIZATION_ROLE_LABELS,
} from "@/services/organizations/organizations.mappers"
import { MemberActions } from "./member-actions"
import { MemberEditSheet } from "./member-edit-sheet"
import { MEMBER_TABS } from "./member-tabs"

const isNotFound = (error: unknown) => error instanceof ApiError && error.status === 404

function initials(name: string) {
  const words = name.trim().split(/\s+/)
  const letters = words.length > 1 ? words[0][0] + words[words.length - 1][0] : name.slice(0, 2)
  return letters.toUpperCase()
}

/** A member of the active organization, in tabs: its data and the teams it belongs to. */
export function MemberDetailPage({ userId }: { userId: string }) {
  const navigate = useNavigate()
  const [editing, setEditing] = useState(false)
  const [tab, setTab] = useUrlTab(MEMBER_TABS)
  const { data: currentUser } = useCurrentUser()
  const { data: organization } = useCurrentOrganization()
  const { can } = usePermissions()
  const member = useMember(userId)

  // A membership belongs to one organization: switching to another one goes back to the list
  const activeOrganizationId = useActiveOrganizationId()
  const openedIn = useRef(activeOrganizationId)
  useEffect(() => {
    if (activeOrganizationId !== openedIn.current) void navigate({ to: "/members" })
  }, [activeOrganizationId, navigate])

  if (member.isPending) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        <Skeleton className="h-8 w-24" />
        <div className="flex items-center gap-4">
          <Skeleton className="size-14 rounded-full" />
          <div className="flex flex-col gap-2">
            <Skeleton className="h-6 w-48" />
            <Skeleton className="h-4 w-64" />
          </div>
        </div>
        <Skeleton className="h-48 w-full max-w-5xl rounded-xl" />
      </div>
    )
  }

  if (member.isError) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        {isForbidden(member.error) ? (
          <Forbidden />
        ) : isNotFound(member.error) ? (
          <Empty>
            <EmptyHeader>
              <EmptyMedia variant="icon">
                <UserCircleMinusIcon />
              </EmptyMedia>
              <EmptyTitle>Usuario no encontrado</EmptyTitle>
              <EmptyDescription>
                No pertenece a esta organización o ya se ha quitado de ella.
              </EmptyDescription>
            </EmptyHeader>
            <EmptyContent>
              <Button variant="outline" nativeButton={false} render={<Link to="/members" />}>
                Volver a usuarios
              </Button>
            </EmptyContent>
          </Empty>
        ) : (
          <Alert variant="destructive">
            <WarningCircleIcon />
            <AlertTitle>No se pudo cargar el usuario</AlertTitle>
            <AlertDescription className="flex flex-col items-start gap-2">
              {getErrorMessage(member.error)}
              <Button variant="outline" size="sm" onClick={() => void member.refetch()}>
                Reintentar
              </Button>
            </AlertDescription>
          </Alert>
        )}
      </div>
    )
  }

  const data = member.data
  const name = data.fullName?.trim() || data.email
  const isSelf = data.id === currentUser.id
  const organizationName = organization?.name ?? "la organización"

  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      <div>
        <Button variant="ghost" size="sm" className="-ml-2" nativeButton={false} render={<Link to="/members" />}>
          <ArrowLeftIcon data-icon="inline-start" />
          Usuarios
        </Button>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex min-w-0 items-center gap-4">
          <Avatar className="size-14">
            <AvatarFallback className="text-lg">{initials(name)}</AvatarFallback>
          </Avatar>
          <div className={cn("flex min-w-0 flex-col gap-1", HEADER_MARK)}>
            <h1 className="flex flex-wrap items-center gap-2 text-xl font-semibold">
              <span className="truncate">{name}</span>
              {isSelf && <span className="text-base font-normal text-muted-foreground">(tú)</span>}
              <RoleBadge role={data.role} />
              {data.isSuperadmin && <RoleBadge role="superadmin" />}
              {data.disabled && <Badge variant="outline">Desactivado</Badge>}
            </h1>
            <p className="truncate text-sm text-muted-foreground">{data.email}</p>
          </div>
        </div>
        {/* A superadmin account is only managed by a superadmin */}
        {can("members:manage") && (!data.isSuperadmin || can("superadmins:manage")) && (
          <div className="flex items-center gap-2">
            <Button variant="outline" onClick={() => setEditing(true)}>
              <PencilSimpleIcon data-icon="inline-start" />
              Editar usuario
            </Button>
            <MemberActions
              member={data}
              isSelf={isSelf}
              organizationName={organizationName}
              onRemoved={() => void navigate({ to: "/members" })}
            />
            <MemberEditSheet
              open={editing}
              onOpenChange={setEditing}
              member={data}
              organizationName={organizationName}
            />
          </div>
        )}
      </div>

      <Tabs value={tab} onValueChange={(value) => setTab(value)} className="gap-4">
        <TabsList variant="line" className="w-full justify-start">
          <TabsTrigger value="info" className="flex-none">
            <InfoIcon />
            Información
          </TabsTrigger>
          <TabsTrigger value="teams" className="flex-none">
            <UsersThreeIcon />
            Equipos
            <TabCount value={data.teams.length} />
          </TabsTrigger>
        </TabsList>
        <TabsContent value="info" className="max-w-2xl">
          <Card variant="flat">
            <CardHeader>
              <CardTitle>Información</CardTitle>
              <CardDescription>Su cuenta en {organizationName}.</CardDescription>
            </CardHeader>
            <CardContent>
              <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-3 text-sm">
                <dt className="text-muted-foreground">Nombre</dt>
                <dd className="min-w-0 truncate">{data.fullName?.trim() || "Sin nombre"}</dd>
                <dt className="text-muted-foreground">Correo</dt>
                <dd className="min-w-0 truncate">
                  <a href={`mailto:${data.email}`} className="hover:underline">
                    {data.email}
                  </a>
                </dd>
                <dt className="text-muted-foreground">Rol</dt>
                <dd className="flex flex-col gap-0.5">
                  {ORGANIZATION_ROLE_LABELS[data.role]}
                  <span className="text-xs text-muted-foreground">
                    {ORGANIZATION_ROLE_DESCRIPTIONS[data.role]}
                  </span>
                </dd>
                <dt className="text-muted-foreground">Estado</dt>
                <dd>{data.disabled ? "Desactivado: no puede iniciar sesión" : "Activo"}</dd>
                <dt className="text-muted-foreground">Alta</dt>
                <dd>{formatDate(data.joinedAt)}</dd>
              </dl>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="teams" className="max-w-2xl">
          <Card variant="flat">
            <CardHeader>
              <CardTitle>Equipos</CardTitle>
              <CardDescription>
                {data.teams.length
                  ? `Pertenece a ${plural(data.teams.length, "equipo", "equipos")}.`
                  : "Grupos de trabajo de los que forma parte."}
              </CardDescription>
            </CardHeader>
            <CardContent>
              {data.teams.length === 0 ? (
                <Empty>
                  <EmptyHeader>
                    <EmptyMedia variant="icon">
                      <UsersThreeIcon />
                    </EmptyMedia>
                    <EmptyTitle>Sin equipo</EmptyTitle>
                    <EmptyDescription>
                      {can("teams:manage")
                        ? "Añádelo desde la página del equipo que corresponda."
                        : "Todavía no pertenece a ningún equipo."}
                    </EmptyDescription>
                  </EmptyHeader>
                  {can("teams:manage") && (
                    <EmptyContent>
                      <Button variant="outline" size="sm" nativeButton={false} render={<Link to="/teams" />}>
                        Ver equipos
                      </Button>
                    </EmptyContent>
                  )}
                </Empty>
              ) : (
                <ul className="flex flex-col divide-y">
                  {data.teams.map((team) => (
                    <li key={team.id} className="flex items-center justify-between gap-4 py-2.5">
                      <div className="flex min-w-0 items-center gap-3">
                        <div className="flex size-8 shrink-0 items-center justify-center rounded-full border">
                          <UsersThreeIcon className="size-4" />
                        </div>
                        <div className="flex min-w-0 flex-col">
                          <Link
                            to="/teams/$teamId"
                            params={{ teamId: team.id }}
                            className="truncate text-sm font-medium hover:underline"
                          >
                            {team.name}
                          </Link>
                          <span className="truncate text-xs text-muted-foreground">
                            {team.description ?? "Sin descripción"}
                          </span>
                        </div>
                      </div>
                      <span className="shrink-0 text-xs text-muted-foreground">
                        Desde {formatDate(team.addedAt)}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
