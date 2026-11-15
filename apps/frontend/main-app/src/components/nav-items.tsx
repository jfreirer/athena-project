import {
  BookOpenIcon,
  BuildingsIcon,
  GearSixIcon,
  KanbanIcon,
  SquaresFourIcon,
  UsersIcon,
} from "@phosphor-icons/react"

import type { NavItem } from "@/components/nav-main"
import type { Permission } from "@/lib/permissions"

/** "Mi espacio de trabajo" section: home and projects, where tasks are managed. */
export const workspaceNavItems: NavItem[] = [
  {
    title: "Inicio",
    to: "/",
    shortcut: "i",
    icon: <SquaresFourIcon />,
  },
  {
    title: "Proyectos",
    to: "/projects",
    shortcut: "p",
    icon: <KanbanIcon />,
    permission: "projects:read",
  },
]

/** "Organización" section: knowledge and people of the organization. */
export const organizationNavItems: NavItem[] = [
  {
    title: "Conocimiento e IA",
    icon: <BookOpenIcon />,
    permission: "organization:read",
    defaultOpen: true,
    items: [
      { title: "Documentación", to: "/documents", permission: "organization:read", shortcut: "d" },
      { title: "Búsqueda", to: "/search", permission: "organization:read", shortcut: "s" },
      { title: "Indexación", to: "/indexing", permission: "indexing:manage", shortcut: "x" },
    ],
  },
  {
    title: "Personas",
    icon: <UsersIcon />,
    defaultOpen: true,
    items: [
      { title: "Usuarios", to: "/members", permission: "members:read", shortcut: "u" },
      { title: "Equipos", to: "/teams", permission: "teams:read", shortcut: "t" },
    ],
  },
]

/** Platform section: superadmin only. */
export const adminNavItems: NavItem[] = [
  {
    title: "Organizaciones",
    to: "/admin/organizations",
    shortcut: "o",
    icon: <BuildingsIcon />,
    permission: "organizations:list-all",
  },
  {
    title: "Configuración",
    to: "/admin/settings",
    shortcut: "c",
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
