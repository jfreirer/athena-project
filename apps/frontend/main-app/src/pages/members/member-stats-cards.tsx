import {
  MinusIcon,
  TrendUpIcon,
  WarningIcon,
  UserCheckIcon,
  UserIcon,
  UsersThreeIcon,
} from "@phosphor-icons/react"

import { KpiCards, type Kpi } from "@/components/kpi-cards"
import { formatNumber, formatShare, plural } from "@/lib/format"
import { useMemberStats } from "@/hooks/queries/members/use-member-stats"
import type { MemberStats } from "@/services/members/members.types"

function toKpis(stats: MemberStats): Kpi[] {
  const active = plural(stats.active, "activo", "activos")
  // The lowest role ("Miembro"): neither administrators nor Project Managers
  const contributors = stats.total - stats.admins - stats.members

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
    {
      label: "Miembros",
      value: contributors,
      badge: { text: `${formatShare(contributors, stats.total)} del total` },
      headline:
        contributors > 0
          ? { text: "Con el rol más básico", icon: UserIcon }
          : { text: "Nadie con ese rol", icon: UserIcon },
      detail: "Solo acceden a los proyectos en los que participan",
    },
  ]
}

/** KPIs over every member of the active organization (not just the visible page). */
export function MemberStatsCards() {
  const stats = useMemberStats()

  // The list below already explains the failure (e.g. no access); don't repeat it
  if (stats.isError) return null

  return <KpiCards kpis={stats.data && toKpis(stats.data)} columns={3} />
}
