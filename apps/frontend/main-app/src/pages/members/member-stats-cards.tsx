import {
  MinusIcon,
  TrendUpIcon,
  WarningIcon,
  UserCheckIcon,
  UsersThreeIcon,
} from "@phosphor-icons/react"

import { KpiCards, type Kpi } from "@/components/kpi-cards"
import { formatNumber, formatShare, plural } from "@/lib/format"
import { useMemberStats } from "@/hooks/queries/members/use-member-stats"
import type { MemberStats } from "@/services/members/members.types"

function toKpis(stats: MemberStats): Kpi[] {
  const active = plural(stats.active, "activo", "activos")

  return [
    {
      label: "Usuarios",
      value: stats.total,
      badge:
        stats.recent > 0
          ? { text: `+${formatNumber(stats.recent)} en ${stats.recentDays} días`, icon: TrendUpIcon }
          : { text: "Sin altas", icon: MinusIcon },
      headline: {
        text:
          stats.disabled > 0
            ? `${active} · ${plural(stats.disabled, "desactivado", "desactivados")}`
            : active,
        icon: UserCheckIcon,
      },
      detail: "Con acceso a la organización",
    },
    {
      label: "Administradores",
      value: stats.admins,
      badge: { text: `${formatShare(stats.admins, stats.total)} del total` },
      headline:
        stats.admins === 0 && stats.total > 0
          ? {
              text: "Nadie puede gestionar la organización",
              icon: WarningIcon,
              tone: "warning",
            }
          : { text: plural(stats.members, "Project Manager", "Project Managers"), icon: UsersThreeIcon },
      detail: "Control total de la organización",
    },
  ]
}

/** KPIs over every member of the active organization (not just the visible page). */
export function MemberStatsCards() {
  const stats = useMemberStats()

  // The list below already explains the failure (e.g. no access); don't repeat it
  if (stats.isError) return null

  return <KpiCards kpis={stats.data && toKpis(stats.data)} columns={2} />
}
