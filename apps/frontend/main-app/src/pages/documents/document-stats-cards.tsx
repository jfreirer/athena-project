import {
  ClockIcon,
  DatabaseIcon,
  FilesIcon,
  FolderIcon,
  MagnifyingGlassIcon,
  MinusIcon,
  ProhibitIcon,
  TrendUpIcon,
  WarningIcon,
  CheckCircleIcon,
} from "@phosphor-icons/react"

import { KpiCards, type Kpi } from "@/components/kpi-cards"
import { useDocumentStats } from "@/hooks/queries/documents/use-documents"
import { formatNumber, formatRelative, formatShare, plural } from "@/lib/format"
import type {
  DocumentContainer,
  DocumentStats,
  DocumentView,
} from "@/services/documents/documents.types"
import { formatBytes } from "./document-format"

function toKpis(stats: DocumentStats, scope: string | null, full: boolean): Kpi[] {
  const pending = stats.notIndexed + stats.inProgress

  const kpis: Kpi[] = [
    {
      label: scope ? `Documentos de ${scope}` : "Documentos",
      value: stats.documents,
      badge:
        stats.recent > 0
          ? { text: `+${formatNumber(stats.recent)} en ${stats.recentDays} días`, icon: TrendUpIcon }
          : { text: "Sin altas recientes", icon: MinusIcon },
      headline: { text: plural(stats.folders, "carpeta", "carpetas"), icon: FolderIcon },
      detail: stats.lastUpdatedAt
        ? `Última modificación ${formatRelative(stats.lastUpdatedAt)}`
        : "Todavía no hay documentos",
    },
    {
      label: "Almacenamiento",
      value: stats.sizeBytes,
      display: formatBytes(stats.sizeBytes),
      badge: { text: plural(stats.versions, "versión", "versiones"), icon: FilesIcon },
      headline: {
        text:
          stats.documents > 0
            ? `Media de ${formatBytes(Math.round(stats.sizeBytes / stats.documents))}`
            : "Sin ficheros",
        icon: DatabaseIcon,
      },
      detail: "Última versión de cada documento",
    },
  ]
  // What is indexed, and what failed to be, is for whoever administers the index
  if (!full) return kpis
  return [
    ...kpis,
    {
      label: "En la búsqueda",
      value: stats.indexed,
      badge: { text: `${formatShare(stats.indexed, stats.documents)} del total` },
      headline:
        pending > 0
          ? {
              text: [
                stats.notIndexed > 0 && `${formatNumber(stats.notIndexed)} sin indexar`,
                stats.inProgress > 0 && `${formatNumber(stats.inProgress)} procesándose`,
              ]
                .filter(Boolean)
                .join(" · "),
              icon: stats.inProgress > 0 ? ClockIcon : MagnifyingGlassIcon,
            }
          : { text: "Todo al día", icon: CheckCircleIcon },
      detail: "Los usan la búsqueda y el asistente",
    },
    {
      label: "Con incidencias",
      value: stats.failed,
      badge: { text: `${plural(stats.excluded, "excluido", "excluidos")}`, icon: ProhibitIcon },
      headline:
        stats.failed > 0
          ? { text: "Revisa estos ficheros", icon: WarningIcon, tone: "warning" }
          : { text: "Sin errores", icon: CheckCircleIcon },
      detail: "No se pudo extraer su texto",
    },
  ]
}

/**
 * Figures over the documents of the selected node (not just the page of the list below).
 * `scope`: what they are about ("PORT", "Políticas"), none for everything. Whoever does not
 * administer the index only gets the first two: how many and how big.
 */
export function DocumentStatsCards({
  container,
  view,
  scope,
  full,
}: {
  container: DocumentContainer
  view: DocumentView
  scope: string | null
  full: boolean
}) {
  const stats = useDocumentStats(container, view)

  // The list below already explains the failure (e.g. no access); don't repeat it
  if (stats.isError) return null

  return (
    <KpiCards kpis={stats.data && toKpis(stats.data, scope, full)} columns={full ? 4 : 2} />
  )
}
