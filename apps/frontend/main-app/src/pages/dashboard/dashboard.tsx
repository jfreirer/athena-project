import { KanbanIcon } from "@phosphor-icons/react"

import { PageHeader } from "@/components/page-header"
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useCurrentOrganization } from "@/hooks/queries/organizations/use-current-organization"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { HomeKpis } from "./home-kpis"
import { MyProjectsCard } from "./my-projects-card"
import { MyTasksCard } from "./my-tasks-card"

const dateFormatter = new Intl.DateTimeFormat("es-ES", {
  weekday: "long",
  day: "numeric",
  month: "long",
})

/**
 * Home: what the user has to do (their tasks, what is due, their projects) and what is
 * going on around them (recent activity), in the active organization.
 */
export default function Dashboard() {
  const { data: user } = useCurrentUser()
  const { data: organization } = useCurrentOrganization()
  const activeOrganizationId = useActiveOrganizationId()
  const now = new Date()
  const name = user.fullName?.trim().split(/\s+/)[0] ?? user.email

  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      <PageHeader
        title={`Hola de nuevo, ${name}`}
        description={
          <span className="first-letter:uppercase">
            {dateFormatter.format(now)}
            {organization && ` · ${organization.name}`}
          </span>
        }
      />

      {!activeOrganizationId ? (
        <Empty>
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <KanbanIcon />
            </EmptyMedia>
            <EmptyTitle>Ninguna organización seleccionada</EmptyTitle>
            <EmptyDescription>
              No perteneces a ninguna organización. Pide a un administrador que te añada.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <>
          <HomeKpis />
          <div className="flex min-w-0 flex-col gap-6">
            <MyProjectsCard />
            <MyTasksCard />
          </div>
        </>
      )}
    </div>
  )
}
