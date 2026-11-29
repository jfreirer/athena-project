import { useState } from "react"
import { Link, Outlet, useMatchRoute, useNavigate } from "@tanstack/react-router"
import {
  ChatCircleIcon,
  ClockIcon,
  ColumnsIcon,
  DotsThreeIcon,
  FilesIcon,
  ListBulletsIcon,
  PencilSimpleIcon,
  TargetIcon,
  TrashIcon,
  UsersThreeIcon,
} from "@phosphor-icons/react"

import { PageHeader } from "@/components/page-header"
import { ConfirmDialog } from "@/components/confirm-dialog"
import { TabCount } from "@/components/tab-count"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { toast } from "@/components/ui/toast"
import { useDeleteProject } from "@/hooks/queries/projects/use-project-mutations"
import { formatDate } from "@/lib/format"
import { ProjectKeyBadge, ProjectRoleBadge } from "./project-badges"
import { useCurrentProject, useProjectPermissions } from "./project-context"
import { ProjectFormSheet } from "./project-form-sheet"
import { useProjectTabCounts } from "./use-project-tab-counts"

const TABS = [
  { value: "backlog", to: "/projects/$projectId", label: "Backlog", icon: ListBulletsIcon },
  { value: "board", to: "/projects/$projectId/board", label: "Tablero", icon: ColumnsIcon },
  { value: "members", to: "/projects/$projectId/members", label: "Miembros", icon: UsersThreeIcon },
  { value: "time", to: "/projects/$projectId/time", label: "Horas", icon: ClockIcon },
  { value: "comments", to: "/projects/$projectId/comments", label: "Comentarios", icon: ChatCircleIcon },
  { value: "documents", to: "/projects/$projectId/documents", label: "Documentos", icon: FilesIcon },
  { value: "estimates", to: "/projects/$projectId/estimates", label: "Estimaciones", icon: TargetIcon },
] as const

/** The tab of the current route (the backlog is the project's index route). */
function useActiveTab() {
  const matchRoute = useMatchRoute()
  return TABS.slice(1).find(({ to }) => matchRoute({ to, fuzzy: true }))?.value ?? "backlog"
}

/** Header of a project (name, key, actions) and the tabs of its pages. */
export function ProjectOverviewLayout() {
  const project = useCurrentProject()
  const { can, isOrganizationAdmin } = useProjectPermissions()
  const navigate = useNavigate()
  const deleteProject = useDeleteProject()
  const [editing, setEditing] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)

  const onDelete = () =>
    deleteProject.mutate(project.id, {
      onSuccess: () => {
        toast.add({ type: "success", title: "Proyecto eliminado", description: project.name })
        void navigate({ to: "/projects" })
      },
      onSettled: () => setConfirmDelete(false),
    })

  const params = { projectId: project.id }
  const tab = useActiveTab()
  const counts: Partial<Record<string, number>> = useProjectTabCounts(project.id)

  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      <PageHeader
        title={
          <span className="flex min-w-0 items-center gap-2">
            <ProjectKeyBadge projectKey={project.key} />
            <span className="truncate">{project.name}</span>
          </span>
        }
        description={project.description}
        actions={
          can("project:manage") && (
            <DropdownMenu>
              <DropdownMenuTrigger
                render={
                  <Button variant="ghost" size="icon" aria-label="Acciones del proyecto" />
                }
              >
                <DotsThreeIcon />
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-fit">
                <DropdownMenuGroup>
                  <DropdownMenuItem onClick={() => setEditing(true)}>
                    <PencilSimpleIcon />
                    Editar
                  </DropdownMenuItem>
                </DropdownMenuGroup>
                {isOrganizationAdmin && (
                  <>
                    <DropdownMenuSeparator />
                    <DropdownMenuGroup>
                      <DropdownMenuItem variant="destructive" onClick={() => setConfirmDelete(true)}>
                        <TrashIcon />
                        Eliminar
                      </DropdownMenuItem>
                    </DropdownMenuGroup>
                  </>
                )}
              </DropdownMenuContent>
            </DropdownMenu>
          )
        }
      >
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <span>Tu rol:</span>
          <ProjectRoleBadge role={project.role} />
          <span aria-hidden>·</span>
          <span>Creado el {formatDate(project.createdAt)}</span>
        </div>
      </PageHeader>

      {/* Each tab is a route (its own URL and search params): the triggers are links and
          the panel renders the active route */}
      <Tabs value={tab} className="flex-1 gap-4">
        <TabsList variant="line" className="w-full justify-start">
          {TABS.map(({ value, to, label, icon: Icon }) => (
            <TabsTrigger
              key={value}
              value={value}
              className="flex-none"
              nativeButton={false}
              render={<Link to={to} params={params} />}
            >
              <Icon className={value === "estimates" ? "text-ai" : undefined} />
              {label}
              <TabCount value={counts[value]} />
            </TabsTrigger>
          ))}
        </TabsList>
        {/* Keep the page's font size (the panel defaults to text-xs) and let the board grow */}
        <TabsContent key={tab} value={tab} className="flex flex-col [font-size:inherit] [line-height:inherit]">
          <Outlet />
        </TabsContent>
      </Tabs>

      <ProjectFormSheet open={editing} onOpenChange={setEditing} project={project} />
      <ConfirmDialog
        open={confirmDelete}
        onOpenChange={setConfirmDelete}
        title={`¿Eliminar ${project.name}?`}
        description="Se eliminarán también todas sus épicas, tareas y subtareas. Sus miembros seguirán en la organización. Esta acción no se puede deshacer."
        confirmLabel="Eliminar"
        onConfirm={onDelete}
        pending={deleteProject.isPending}
      />
    </div>
  )
}
