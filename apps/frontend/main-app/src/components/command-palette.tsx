import { useMemo, useState, type ReactNode } from "react"
import { useNavigate } from "@tanstack/react-router"
import { useQueries } from "@tanstack/react-query"
import { defaultFilter } from "cmdk"
import {
  ArrowRightIcon,
  BuildingsIcon,
  CheckSquareIcon,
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
  organizationSections,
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
import { tasksKeys } from "@/hooks/queries/tasks/tasks.keys"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { useDebouncedValue } from "@/hooks/use-debounced-value"
import { usePermissions } from "@/hooks/use-permissions"
import { useSwitchOrganization } from "@/hooks/use-switch-organization"
import { useTheme } from "@/hooks/use-theme"
import { tasksService } from "@/services/tasks/tasks.service"
import { Button } from "@/components/ui/button"
import { ProjectKeyBadge } from "@/pages/projects/project-badges"

export const COMMAND_PALETTE_KEY = "k"

/** Tasks shown per project, and in total, for a text search. */
const TASKS_PER_PROJECT = 5
const MAX_TASK_RESULTS = 10

const isMac = () => /Mac|iPhone|iPad/.test(navigator.platform)

/** Pill of the sidebar that opens the palette: it also shows that the shortcut exists. */
export function CommandPaletteTrigger({ onOpen }: { onOpen: () => void }) {
  // The handler accepts Cmd and Ctrl on every platform: each one is shown its own key
  const shortcut = isMac() ? "Meta+K" : "Control+K"
  return (
    <Button
      variant="outline"
      onClick={onOpen}
      aria-keyshortcuts={shortcut}
      aria-label="Ir a una página o ejecutar un comando"
      className="h-8 w-[88%] justify-start gap-2 rounded-full border-sidebar-border bg-background px-3 text-[13px] font-normal text-muted-foreground shadow-xs hover:bg-background hover:text-foreground focus-visible:ring-2 focus-visible:ring-sidebar-ring group-data-[collapsible=icon]:size-8! group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:p-0"
    >
      <LightningIcon className="size-3.5" />
      <span className="group-data-[collapsible=icon]:hidden">Ir a…</span>
      <kbd className="ml-auto rounded-full bg-sidebar-accent px-1.5 py-0.5 font-mono text-[10px] leading-none text-sidebar-foreground/60 group-data-[collapsible=icon]:hidden">
        {isMac() ? "⌘K" : "Ctrl K"}
      </kbd>
    </Button>
  )
}

interface PageTarget {
  title: string
  to: NonNullable<NavItem["to"]>
  /** Section it belongs to ("Personas" for "Usuarios"). */
  group?: string
  icon?: ReactNode
}

interface CommandPaletteProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  /** Omitted when the user has no assistant: the entry is not listed. */
  onOpenAssistant?: () => void
}

/** Lowercase and without accents, so that "ambito" finds "Ámbito". */
const plain = (text: string) => text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase()

/**
 * Command palette (⌘K): jump to a page, a project or a task (type `ATH-12`, or search tasks by
 * title), switch organization, change the theme or open the assistant. What the user cannot do
 * is not listed.
 */
export function CommandPalette({ open, onOpenChange, onOpenAssistant }: CommandPaletteProps) {
  return (
    <CommandDialog
      open={open}
      onOpenChange={onOpenChange}
      title="Paleta de comandos"
      description="Busca una página, un proyecto, una tarea o una acción"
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
    const targets: PageTarget[] = []
    const addPages = (items: NavItem[], group?: string) => {
      for (const item of filterNavItems(items, can)) {
        if (item.to) targets.push({ title: item.title, to: item.to, group, icon: item.icon })
      }
    }
    addPages(workspaceNavItems)
    for (const section of organizationSections) addPages(section.items, section.label)
    if (isSuperadmin) addPages(adminNavItems)
    return targets
  }, [can, isSuperadmin])

  // "ATH-12": jump straight to the task of that project
  const taskRef = /^([A-Za-z][A-Za-z0-9]{1,9})[-\s]?(\d{1,9})$/.exec(query.trim())
  const taskProject = taskRef
    ? projects.data?.items.find((project) => project.key === taskRef[1].toUpperCase())
    : undefined

  // Text search of the tasks: the API searches project by project, once the typing pauses
  const searchText = useDebouncedValue(query.trim())
  const searchingTasks = searchText.length >= 2 && !taskRef
  const taskRequest = { page: 1, pageSize: TASKS_PER_PROJECT, search: searchText }
  const taskSearches = useQueries({
    queries: (projects.data?.items ?? []).map((project) => ({
      queryKey: tasksKeys.list(organizationId, project.id, taskRequest),
      queryFn: ({ signal }: { signal: AbortSignal }) =>
        tasksService.getTasks(project.id, taskRequest, signal),
      enabled: !!organizationId && searchingTasks,
    })),
  })
  const taskResults = (projects.data?.items ?? [])
    .flatMap((project, index) =>
      (taskSearches[index]?.data?.items ?? []).map((task) => ({ project, task })),
    )
    .slice(0, MAX_TASK_RESULTS)

  // cmdk counts only the items that match the text, so the forced task results must be checked here
  const tasksLoading = projects.isPending || (searchingTasks && taskSearches.some((search) => search.isPending))
  const hasTaskResults = (!!taskRef && !!taskProject) || (searchingTasks && taskResults.length > 0)
  const showEmpty = !tasksLoading && !hasTaskResults

  const others = organizations.data?.filter((organization) => organization.id !== organizationId) ?? []

  return (
    <Command
      loop
      className="rounded-xl bg-popover"
      filter={(value, search, keywords) =>
        defaultFilter(plain(value), plain(search), keywords?.map(plain))
      }
    >
      <CommandInput value={query} onValueChange={setQuery} placeholder="Busca una página, un proyecto, una tarea o un comando…" />
      <CommandList>
        {showEmpty && <CommandEmpty>Nada coincide con «{query}».</CommandEmpty>}

        {taskProject && taskRef && (
          <CommandGroup heading="Tarea" forceMount>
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

        {searchingTasks && taskResults.length > 0 && (
          <CommandGroup heading="Tareas" forceMount>
            {taskResults.map(({ project, task }) => (
              <CommandItem
                key={task.id}
                value={`tarea ${task.id}`}
                forceMount
                onSelect={run(() =>
                  navigate({
                    to: "/projects/$projectId/tasks/$taskNumber",
                    params: { projectId: project.id, taskNumber: String(task.number) },
                  }),
                )}
              >
                <CheckSquareIcon />
                <span className="truncate">{task.title}</span>
                <span className="ml-auto shrink-0 text-xs text-muted-foreground">
                  {task.identifier} · {project.name}
                </span>
              </CommandItem>
            ))}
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
