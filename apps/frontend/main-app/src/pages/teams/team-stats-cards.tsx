import { RulerIcon, TriangleAlertIcon, UserCheckIcon, UsersRoundIcon } from "lucide-react"

import { KpiCards, type Kpi } from "@/components/kpi-cards"
import { formatNumber, formatShare, plural } from "@/lib/format"
import { useTeamStats } from "@/hooks/queries/teams/use-team-stats"
import type { TeamStats } from "@/services/teams/teams.types"

function toKpis(stats: TeamStats): Kpi[] {
  return [
    {
      label: "Equipos",
      value: stats.teams,
      badge: {
        text:
          stats.emptyTeams > 0 ? plural(stats.emptyTeams, "vacío", "vacíos") : "Ninguno vacío",
      },
      headline:
        stats.emptyTeams > 0
          ? {
              text: `${plural(stats.emptyTeams, "equipo", "equipos")} sin miembros`,
              icon: TriangleAlertIcon,
            }
          : { text: "Todos tienen miembros", icon: UserCheckIcon },
      detail: "Grupos de trabajo de la organización",
    },
    {
      label: "Tamaño medio",
      value: stats.averageTeamSize,
      badge: { text: `Máx. ${formatNumber(stats.largestTeam)}` },
      headline: {
        text: `El mayor tiene ${plural(stats.largestTeam, "miembro", "miembros")}`,
        icon: RulerIcon,
      },
      detail: "Miembros por equipo",
    },
    {
      label: "Con equipo",
      value: stats.membersWithTeam,
      badge: { text: `${formatShare(stats.membersWithTeam, stats.membersTotal)} del total` },
      headline: {
        text: `De ${plural(stats.membersTotal, "usuario", "usuarios")}`,
        icon: UserCheckIcon,
      },
      detail: "Pertenecen al menos a un equipo",
    },
    {
      label: "Sin equipo",
      value: stats.membersWithoutTeam,
      badge: { text: `${formatShare(stats.membersWithoutTeam, stats.membersTotal)} del total` },
      headline:
        stats.membersWithoutTeam === 0
          ? { text: "Todos tienen equipo", icon: UserCheckIcon }
          : {
              text: `${plural(stats.membersWithoutTeam, "pendiente", "pendientes")} de asignar`,
              icon: UsersRoundIcon,
            },
      detail: "No pertenecen a ningún equipo",
    },
  ]
}

/** KPIs of the teams of the active organization. */
export function TeamStatsCards() {
  const stats = useTeamStats()

  // The list below already explains the failure (e.g. no access); don't repeat it
  if (stats.isError) return null

  return <KpiCards kpis={stats.data && toKpis(stats.data)} columns={4} />
}
