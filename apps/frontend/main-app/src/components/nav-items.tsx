import {
  BookOpenIcon,
  BuildingsIcon,
  ChartBarIcon,
  DatabaseIcon,
  GearSixIcon,
  KanbanIcon,
  MagnifyingGlassIcon,
  SquaresFourIcon,
  UsersIcon,
  UsersThreeIcon,
} from "@phosphor-icons/react"

import type { NavItem } from "@/components/nav-main"
import type { Permission } from "@/lib/permissions"

/** "Mi espacio de trabajo" section: home and projects, where tasks are managed. */
export const workspaceNavItems: NavItem[] = [
  {
    title: "Inicio",
    to: "/",
    icon: <SquaresFourIcon />,
  },
  {
    title: "Proyectos",
    to: "/projects",
    icon: <KanbanIcon />,
    permission: "projects:read",
  },
  {
    title: "Análisis",
    to: "/analysis",
    icon: <ChartBarIcon />,
    permission: "projects:read",
  },
]

/** "Conocimiento e IA" section: the organization's documents, search and indexing. */
export const knowledgeNavItems: NavItem[] = [
  {
    title: "Documentación",
    to: "/documents",
    icon: <BookOpenIcon />,
    permission: "organization:read",
  },
  {
    title: "Búsqueda",
    to: "/search",
    icon: <MagnifyingGlassIcon />,
    permission: "organization:read",
  },
  {
    title: "Indexación",
    to: "/indexing",
    icon: <DatabaseIcon />,
    permission: "indexing:manage",
  },
]

/** "Personas" section: the users of the organization and their teams. */
export const peopleNavItems: NavItem[] = [
  {
    title: "Usuarios",
    to: "/members",
    icon: <UsersIcon />,
    permission: "members:read",
  },
  {
    title: "Equipos",
    to: "/teams",
    icon: <UsersThreeIcon />,
    permission: "teams:read",
  },
]

/** Labelled sections of the "Organización" area, in the order they are shown. */
export const organizationSections = [
  { label: "Conocimiento e IA", items: knowledgeNavItems },
  { label: "Personas", items: peopleNavItems },
]

/** Platform section: superadmin only. */
export const adminNavItems: NavItem[] = [
  {
    title: "Organizaciones",
    to: "/admin/organizations",
    icon: <BuildingsIcon />,
    permission: "organizations:list-all",
  },
  {
    title: "Configuración",
    to: "/admin/settings",
    icon: <GearSixIcon />,
    permission: "settings:manage",
  },
]

/** Drops the entries the user is not allowed to see (and groups left empty). */
export function filterNavItems(items: NavItem[], can: (permission: Permission) => boolean) {
  const allowed = (item: { permission?: Permission }) => !item.permission || can(item.permission)

  return items.filter(allowed).flatMap((item) => {
    if (!item.items) return [item]
    const subItems = item.items.filter(allowed)
    return subItems.length ? [{ ...item, items: subItems }] : []
  })
}
