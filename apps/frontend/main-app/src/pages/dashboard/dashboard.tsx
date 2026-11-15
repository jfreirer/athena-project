import { KanbanIcon } from "@phosphor-icons/react"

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
import { RecentActivityCard } from "./recent-activity-card"
import { UpcomingCard } from "./upcoming-card"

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
    <div className="@container/main flex flex-1 flex-col gap-4 p-4 pt-0">
      <div className="flex flex-col gap-1">
        <h1 className="text-xl font-semibold">
          Hola de nuevo, {name}
        </h1>
        <p className="text-sm text-muted-foreground first-letter:uppercase">
          {dateFormatter.format(now)}
          {organization && ` · ${organization.name}`}
        </p>
      </div>

      {!activeOrganizationId ? (
        <Empty className="border">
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
          <div className="grid items-start gap-4 @5xl/main:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
            <div className="flex min-w-0 flex-col gap-4">
              <MyTasksCard />
              <MyProjectsCard />
            </div>
            <div className="flex min-w-0 flex-col gap-4">
              <UpcomingCard />
              <RecentActivityCard />
            </div>
          </div>
        </>
      )}
    </div>
  )
}
