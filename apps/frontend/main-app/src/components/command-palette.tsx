import { useMemo, useState, type ReactNode } from "react"
import { useNavigate } from "@tanstack/react-router"
import {
  ArrowRightIcon,
  BuildingsIcon,
  KanbanIcon,
  LightningIcon,
  MoonIcon,
  SignOutIcon,
  SparkleIcon,
  SunIcon,
  UserIcon,
} from "@phosphor-icons/react"

import type { NavItem } from "@/components/nav-main"
import {
  adminNavItems,
  filterNavItems,
  organizationNavItems,
  workspaceNavItems,
} from "@/components/nav-items"
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
  CommandShortcut,
  Command,
} from "@/components/ui/command"
import { useLogout } from "@/hooks/queries/auth/use-logout"
import { useOrganizations } from "@/hooks/queries/organizations/use-organizations"
import { useProjects } from "@/hooks/queries/projects/use-projects"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { usePermissions } from "@/hooks/use-permissions"
import { useSwitchOrganization } from "@/hooks/use-switch-organization"
import { useTheme } from "@/hooks/use-theme"
import { Button } from "@/components/ui/button"
import { ProjectKeyBadge } from "@/pages/projects/project-badges"

export const COMMAND_PALETTE_KEY = "k"

const isMac = () => /Mac|iPhone|iPad/.test(navigator.platform)

/** Button of the header that opens the palette: it also shows that the shortcut exists. */
export function CommandPaletteTrigger({ onOpen }: { onOpen: () => void }) {
  // The handler accepts Cmd and Ctrl on every platform: each one is shown its own key
  const shortcut = isMac() ? "Meta+K" : "Control+K"
  // Sized by the header's own width (`@container/header`): with a panel open there is little room
  return (
    <>
      <Button
        variant="outline"
        size="icon-lg"
        onClick={onOpen}
        aria-keyshortcuts={shortcut}
        aria-label="Ir a una página o ejecutar un comando"
        className="size-10 shrink-0 rounded-full @3xl/header:hidden"
      >
        <LightningIcon />
      </Button>
      <Button
        variant="outline"
        onClick={onOpen}
        aria-keyshortcuts={shortcut}
        aria-label="Ir a una página o ejecutar un comando"
        className="hidden h-10 w-36 justify-start gap-2 rounded-full px-3.5 font-normal text-muted-foreground @3xl/header:inline-flex"
      >
        <LightningIcon data-icon="inline-start" />
        <span>Ir a…</span>
        <kbd className="ml-auto rounded border bg-muted px-1.5 font-mono text-[0.6875rem]">
          {isMac() ? "⌘K" : "Ctrl K"}
        </kbd>
      </Button>
    </>
  )
}

interface PageTarget {
  title: string
  to: NonNullable<NavItem["to"]>
  /** Section it belongs to ("Personas" for "Usuarios"). */
  group?: string
  icon?: ReactNode
  shortcut?: string
}

interface CommandPaletteProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  /** Omitted when the user has no assistant: the entry is not listed. */
  onOpenAssistant?: () => void
}

/**
 * Command palette (⌘K): jump to a page, a project or a task (type `ATH-12`), switch
 * organization, change the theme or open the assistant. What the user cannot do is not listed.
 */
export function CommandPalette({ open, onOpenChange, onOpenAssistant }: CommandPaletteProps) {
  return (
    <CommandDialog
      open={open}
      onOpenChange={onOpenChange}
      title="Paleta de comandos"
      description="Busca una página, un proyecto o una acción"
      className="sm:max-w-xl"
    >
      {/* Mounted only while open: the project list is requested the first time it is shown */}
      <PaletteContent onClose={() => onOpenChange(false)} onOpenAssistant={onOpenAssistant} />
    </CommandDialog>
  )
}

function PaletteContent({
  onClose,
  onOpenAssistant,
}: {
  onClose: () => void
  onOpenAssistant?: () => void
}) {
  const navigate = useNavigate()
  const { can, isSuperadmin } = usePermissions()
  const logout = useLogout()
  const { theme, toggleTheme } = useTheme()
  const organizationId = useActiveOrganizationId()
  const switchOrganization = useSwitchOrganization()
  const organizations = useOrganizations()
  const projects = useProjects({ page: 1, pageSize: 100, sort: "name", order: "asc" })
  const [query, setQuery] = useState("")

  const run = (action: () => void | Promise<unknown>) => () => {
    onClose()
    void action()
  }

  const pages = useMemo(() => {
    const items = [
      ...filterNavItems(workspaceNavItems, can),
      ...filterNavItems(organizationNavItems, can),
      ...(isSuperadmin ? filterNavItems(adminNavItems, can) : []),
    ]
    const targets: PageTarget[] = []
    for (const item of items) {
      if (item.items) {
        for (const sub of item.items) {
          if (sub.to) targets.push({
              title: sub.title,
              to: sub.to,
              group: item.title,
              icon: item.icon,
              shortcut: sub.shortcut,
            })
        }
      } else if (item.to) {
        targets.push({ title: item.title, to: item.to, icon: item.icon, shortcut: item.shortcut })
      }
    }
    return targets
  }, [can, isSuperadmin])

  // "ATH-12": jump straight to the task of that project
  const taskRef = /^([A-Za-z][A-Za-z0-9]{1,9})[-\s]?(\d{1,9})$/.exec(query.trim())
  const taskProject = taskRef
    ? projects.data?.items.find((project) => project.key === taskRef[1].toUpperCase())
    : undefined

  const others = organizations.data?.filter((organization) => organization.id !== organizationId) ?? []

  return (
    <Command loop className="rounded-xl bg-popover">
      <CommandInput value={query} onValueChange={setQuery} placeholder="Busca una página, un proyecto o un comando…" />
      <CommandList>
        <CommandEmpty>Nada coincide con «{query}».</CommandEmpty>

        {taskProject && taskRef && (
          <CommandGroup heading="Tarea">
            <CommandItem
              value={`tarea ${taskProject.key}-${taskRef[2]}`}
              forceMount
              onSelect={run(() =>
                navigate({
                  to: "/projects/$projectId/tasks/$taskNumber",
                  params: { projectId: taskProject.id, taskNumber: taskRef[2] },
                }),
              )}
            >
              <ArrowRightIcon />
              Abrir {taskProject.key}-{Number(taskRef[2])}
              <span className="text-muted-foreground">en {taskProject.name}</span>
            </CommandItem>
          </CommandGroup>
        )}

        <CommandGroup heading="Ir a">
          {pages.map((page) => (
            <CommandItem
              key={`${page.group ?? ""}${page.title}`}
              value={`ir ${page.group ?? ""} ${page.title}`}
              onSelect={run(() => navigate({ to: page.to }))}
            >
              {page.icon}
              {page.title}
              {page.group && <span className="text-muted-foreground">{page.group}</span>}
              {page.shortcut && <CommandShortcut>G {page.shortcut.toUpperCase()}</CommandShortcut>}
            </CommandItem>
          ))}
        </CommandGroup>

        {projects.data && projects.data.items.length > 0 && (
          <CommandGroup heading="Proyectos">
            {projects.data.items.map((project) => (
              <CommandItem
                key={project.id}
                value={`proyecto ${project.key} ${project.name}`}
                onSelect={run(() =>
                  navigate({ to: "/projects/$projectId", params: { projectId: project.id } }),
                )}
              >
                <KanbanIcon />
                <span className="truncate">{project.name}</span>
                <ProjectKeyBadge projectKey={project.key} className="ml-auto" />
              </CommandItem>
            ))}
          </CommandGroup>
        )}

        {others.length > 0 && (
          <CommandGroup heading="Cambiar de organización">
            {others.map((organization) => (
              <CommandItem
                key={organization.id}
                value={`organización ${organization.name}`}
                onSelect={run(() => switchOrganization(organization.id))}
              >
                <BuildingsIcon />
                {organization.name}
              </CommandItem>
            ))}
          </CommandGroup>
        )}

        <CommandSeparator />
        <CommandGroup heading="Acciones">
          {onOpenAssistant && (
            <CommandItem value="abrir asistente athena ia" onSelect={run(onOpenAssistant)}>
              <SparkleIcon className="text-ai" />
              Abrir el asistente
              <CommandShortcut>{isMac() ? "⌘J" : "Ctrl J"}</CommandShortcut>
            </CommandItem>
          )}
          <CommandItem value="cambiar tema modo claro oscuro" onSelect={run(toggleTheme)}>
            {theme === "dark" ? <SunIcon /> : <MoonIcon />}
            {theme === "dark" ? "Cambiar a modo claro" : "Cambiar a modo oscuro"}
          </CommandItem>
          <CommandItem value="mi perfil cuenta" onSelect={run(() => navigate({ to: "/profile" }))}>
            <UserIcon />
            Mi perfil
          </CommandItem>
          <CommandItem value="cerrar sesión salir logout" onSelect={run(() => logout())}>
            <SignOutIcon />
            Cerrar sesión
          </CommandItem>
        </CommandGroup>
      </CommandList>
    </Command>
  )
}
