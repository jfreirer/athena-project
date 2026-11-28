import { BuildingsIcon, IdentificationCardIcon, ShieldCheckIcon } from "@phosphor-icons/react"

import { HEADER_MARK } from "@/components/page-header"
import { RoleBadge } from "@/components/role-badge"
import { TabCount } from "@/components/tab-count"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useOrganizations } from "@/hooks/queries/organizations/use-organizations"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { useUrlTab } from "@/hooks/use-url-tab"
import { formatDate } from "@/lib/format"
import { cn } from "@/lib/utils"
import { getUserDisplayName, getUserInitials } from "@/services/auth/auth.mappers"
import { EmailCard } from "./email-card"
import { PasswordCard } from "./password-card"
import { ProfileDetailsCard } from "./profile-details-card"
import { PROFILE_TABS } from "./profile-tabs"

/**
 * The logged-in user's own account, in tabs: personal data, access (email and
 * password) and the organizations it belongs to.
 */
export function ProfilePage() {
  const { data: user } = useCurrentUser()
  const [tab, setTab] = useUrlTab(PROFILE_TABS)
  const organizations = useOrganizations()
  // A superadmin gets every organization; only the ones it belongs to are memberships
  const organizationCount = organizations.data?.filter((item) => item.role !== null).length

  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      <div className="flex items-center gap-4">
        <Avatar className="size-14">
          <AvatarFallback className="text-lg">{getUserInitials(user)}</AvatarFallback>
        </Avatar>
        <div className={cn("flex min-w-0 flex-col gap-1", HEADER_MARK)}>
          <h1 className="flex items-center gap-2 truncate text-xl font-semibold">
            {getUserDisplayName(user)}
            {user.isSuperadmin && <RoleBadge role="superadmin" />}
          </h1>
          <p className="truncate text-sm text-muted-foreground">
            {user.email} · Cuenta creada el {formatDate(user.createdAt)}
          </p>
        </div>
      </div>

      <Tabs value={tab} onValueChange={(value) => setTab(value)} className="gap-4">
        <TabsList variant="line" className="w-full justify-start">
          <TabsTrigger value="details" className="flex-none">
            <IdentificationCardIcon />
            Datos personales
          </TabsTrigger>
          <TabsTrigger value="security" className="flex-none">
            <ShieldCheckIcon />
            Acceso y seguridad
          </TabsTrigger>
          <TabsTrigger value="organizations" className="flex-none">
            <BuildingsIcon />
            Organizaciones
            <TabCount value={organizationCount} />
          </TabsTrigger>
        </TabsList>
        <TabsContent value="details" className="max-w-2xl">
          <ProfileDetailsCard user={user} />
        </TabsContent>
        <TabsContent value="security" className="flex max-w-2xl flex-col gap-4">
          <EmailCard user={user} />
          <PasswordCard />
        </TabsContent>
        <TabsContent value="organizations" className="max-w-2xl">
          <OrganizationsCard isSuperadmin={user.isSuperadmin} />
        </TabsContent>
      </Tabs>
    </div>
  )
}

/** Organizations the user belongs to, with its role in each one (read-only). */
function OrganizationsCard({ isSuperadmin }: { isSuperadmin: boolean }) {
  const organizations = useOrganizations()
  const activeOrganizationId = useActiveOrganizationId()
  // A superadmin gets every organization; only the ones it belongs to are memberships
  const memberships = organizations.data?.filter((organization) => organization.role !== null)

  return (
    <Card variant="flat">
      <CardHeader>
        <CardTitle>Tus organizaciones</CardTitle>
        <CardDescription>
          {isSuperadmin
            ? "Como superadmin puedes acceder a todas. Estas son a las que perteneces."
            : "Tu rol en cada una lo decide un administrador de la organización."}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {organizations.isPending ? (
          <div className="flex flex-col gap-3">
            <Skeleton className="h-5 w-full" />
            <Skeleton className="h-5 w-3/4" />
          </div>
        ) : organizations.isError ? (
          <p className="text-sm text-destructive">No se pudieron cargar las organizaciones.</p>
        ) : !memberships?.length ? (
          <p className="text-sm text-muted-foreground">No perteneces a ninguna organización.</p>
        ) : (
          <ul className="flex flex-col divide-y">
            {memberships.map((organization) => (
              <li key={organization.id} className="flex items-center justify-between gap-4 py-2.5">
                <div className="flex min-w-0 items-center gap-3">
                  <div className="flex size-8 shrink-0 items-center justify-center rounded-full border">
                    <BuildingsIcon className="size-4" />
                  </div>
                  <div className="flex min-w-0 flex-col">
                    <span className="flex items-center gap-2 truncate text-sm font-medium">
                      {organization.name}
                      {organization.id === activeOrganizationId && (
                        <Badge variant="outline">Activa</Badge>
                      )}
                    </span>
                    {organization.description && (
                      <span className="truncate text-xs text-muted-foreground">
                        {organization.description}
                      </span>
                    )}
                  </div>
                </div>
                {organization.role && <RoleBadge role={organization.role} />}
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  )
}
