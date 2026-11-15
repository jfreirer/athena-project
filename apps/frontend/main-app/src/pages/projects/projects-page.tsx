import { useState } from "react"
import { Link, useNavigate } from "@tanstack/react-router"
import {
  ArrowSquareOutIcon,
  DotsThreeIcon,
  KanbanIcon,
  PencilSimpleIcon,
  PlusIcon,
  TrashIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

import { PageHeader } from "@/components/page-header"
import { Can } from "@/components/can"
import { ConfirmDialog } from "@/components/confirm-dialog"
import { Forbidden } from "@/components/forbidden"
import { ListPagination } from "@/components/list-pagination"
import { ListSearchInput } from "@/components/list-search-input"
import { NoSearchResults } from "@/components/no-search-results"
import { SortableTableHead } from "@/components/sortable-table-head"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { toast } from "@/components/ui/toast"
import { useCurrentOrganization } from "@/hooks/queries/organizations/use-current-organization"
import { useDeleteProject } from "@/hooks/queries/projects/use-project-mutations"
import { useProjects } from "@/hooks/queries/projects/use-projects"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { useClampPage, useListSearch, useListSorting } from "@/hooks/use-list-search"
import { usePermissions } from "@/hooks/use-permissions"
import { formatDate, plural } from "@/lib/format"
import { getErrorMessage, isForbidden } from "@/lib/http/error-message"
import { cn } from "@/lib/utils"
import type { ProjectSortField } from "@/services/projects/projects.service"
import type { ProjectSummary } from "@/services/projects/projects.types"
import { ProjectKeyBadge, ProjectRoleBadge } from "./project-badges"
import { ProjectFormSheet } from "./project-form-sheet"

type Selection = { project?: ProjectSummary; open: boolean }

/**
 * Projects of the active organization. Organization admins see (and manage) all of
 * them; everybody else only the projects they take part in.
 */
export function ProjectsPage() {
  const { data: organization } = useCurrentOrganization()
  const activeOrganizationId = useActiveOrganizationId()
  const { page, pageSize, query, setPage, setPageSize } = useListSearch()
  const sorting = useListSorting<ProjectSortField>("name")
  const projects = useProjects({
    page,
    pageSize,
    search: query,
    sort: sorting.field,
    order: sorting.order,
  })
  useClampPage(page, projects.data?.pages, projects.isPlaceholderData, setPage)
  const { can, canInProject } = usePermissions()
  const isOrganizationAdmin = can("projects:manage")
  const seesEveryProject = can("projects:read-all")
  const canCreate = can("projects:create")
  const navigate = useNavigate()
  const deleteProject = useDeleteProject()

  const [creating, setCreating] = useState(false)
  // The selected project outlives `open` so panels and dialogs keep their content while closing
  const [editing, setEditing] = useState<Selection>({ open: false })
  const [deleting, setDeleting] = useState<Selection>({ open: false })

  const canManage = (project: ProjectSummary) => canInProject(project.role, "project:manage")
  const showActions = !!projects.data?.items.some(canManage)
  const organizationName = organization?.name ?? "la organización"

  const openProject = (projectId: string) =>
    void navigate({ to: "/projects/$projectId", params: { projectId } })

  const onDelete = () => {
    const project = deleting.project
    if (!project) return
    deleteProject.mutate(project.id, {
      onSuccess: () =>
        toast.add({ type: "success", title: "Proyecto eliminado", description: project.name }),
      onSettled: () => setDeleting((current) => ({ ...current, open: false })),
    })
  }

  return (
    <div className="@container/main flex flex-1 flex-col gap-4 p-4 pt-0">
      <PageHeader
        title="Proyectos"
        description={
          seesEveryProject
            ? `Todos los proyectos de ${organizationName}.`
            : `Proyectos de ${organizationName} en los que participas.`
        }
      />

      {activeOrganizationId && (
        <div className="flex flex-wrap items-center justify-between gap-2">
          <ListSearchInput
            label="Buscar proyectos"
            placeholder="Buscar por nombre, clave o descripción…"
          />
          <Can permission="projects:create">
            <Button onClick={() => setCreating(true)}>
              <PlusIcon data-icon="inline-start" />
              Nuevo proyecto
            </Button>
          </Can>
        </div>
      )}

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
      ) : projects.isPending ? (
        <div className="flex flex-col gap-3 rounded-xl border p-4">
          {Array.from({ length: 4 }, (_, index) => (
            <div key={index} className="flex items-center justify-between gap-4">
              <div className="flex flex-1 items-center gap-3">
                <Skeleton className="h-5 w-12 rounded-full" />
                <div className="flex flex-1 flex-col gap-1.5">
                  <Skeleton className="h-4 w-40" />
                  <Skeleton className="h-3 w-64" />
                </div>
              </div>
              <Skeleton className="h-4 w-8" />
            </div>
          ))}
        </div>
      ) : projects.isError ? (
        isForbidden(projects.error) ? (
          <Forbidden description="No perteneces a esta organización. Elige otra en el selector de organizaciones." />
        ) : (
          <Alert variant="destructive">
            <WarningCircleIcon />
            <AlertTitle>No se pudieron cargar los proyectos</AlertTitle>
            <AlertDescription className="flex flex-col items-start gap-2">
              {getErrorMessage(projects.error)}
              <Button variant="outline" size="sm" onClick={() => void projects.refetch()}>
                Reintentar
              </Button>
            </AlertDescription>
          </Alert>
        )
      ) : projects.data.total === 0 && query ? (
        <NoSearchResults nothing="Ningún proyecto" />
      ) : projects.data.total === 0 ? (
        <Empty className="border">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <KanbanIcon />
            </EmptyMedia>
            <EmptyTitle>{seesEveryProject ? "Sin proyectos" : "Aún no participas en ningún proyecto"}</EmptyTitle>
            <EmptyDescription>
              {seesEveryProject
                ? canCreate
                  ? "Crea el primer proyecto de la organización y añade a las personas que trabajarán en él."
                  : "Todavía no hay proyectos en la organización."
                : canCreate
                  ? "Crea uno nuevo o, cuando te añadan a un proyecto, aparecerá aquí."
                  : "Cuando alguien te añada a un proyecto, aparecerá aquí."}
            </EmptyDescription>
          </EmptyHeader>
          {canCreate && (
            <EmptyContent>
              <Button onClick={() => setCreating(true)}>
                <PlusIcon data-icon="inline-start" />
                Nuevo proyecto
              </Button>
            </EmptyContent>
          )}
        </Empty>
      ) : (
        <div className="flex flex-col gap-3">
          <div
            className={cn(
              "transition-opacity",
              projects.isPlaceholderData && "opacity-60",
            )}
            aria-busy={projects.isPlaceholderData}
          >
            <Table>
              <TableHeader>
                <TableRow>
                  <SortableTableHead field="key" sorting={sorting} className="w-24">
                    Clave
                  </SortableTableHead>
                  <SortableTableHead field="name" sorting={sorting}>
                    Proyecto
                  </SortableTableHead>
                  <TableHead className="hidden @xl/main:table-cell">Tu rol</TableHead>
                  <SortableTableHead
                    field="member_count"
                    sorting={sorting}
                    firstOrder="desc"
                    align="right"
                    className="hidden @lg/main:table-cell"
                  >
                    Miembros
                  </SortableTableHead>
                  <SortableTableHead
                    field="created_at"
                    sorting={sorting}
                    firstOrder="desc"
                    className="hidden @3xl/main:table-cell"
                  >
                    Creado
                  </SortableTableHead>
                  {showActions && (
                    <TableHead className="w-12">
                      <span className="sr-only">Acciones</span>
                    </TableHead>
                  )}
                </TableRow>
              </TableHeader>
              <TableBody>
                {projects.data.items.map((project) => (
                  <TableRow key={project.id}>
                    <TableCell>
                      <ProjectKeyBadge projectKey={project.key} />
                    </TableCell>
                    <TableCell className="w-full max-w-0 min-w-40">
                      <div className="flex min-w-0 flex-col">
                        <Link
                          to="/projects/$projectId"
                          params={{ projectId: project.id }}
                          className="truncate font-medium hover:underline"
                        >
                          {project.name}
                        </Link>
                        <span className="truncate text-xs text-muted-foreground">
                          {project.description ?? "Sin descripción"}
                        </span>
                      </div>
                    </TableCell>
                    <TableCell className="hidden @xl/main:table-cell">
                      <ProjectRoleBadge role={project.role} />
                    </TableCell>
                    <TableCell className="hidden text-right tabular-nums @lg/main:table-cell">
                      {project.memberCount}
                    </TableCell>
                    <TableCell className="hidden text-muted-foreground @3xl/main:table-cell">
                      {formatDate(project.createdAt)}
                    </TableCell>
                    {showActions && (
                      <TableCell className="text-right">
                        {canManage(project) && (
                          <DropdownMenu>
                            <DropdownMenuTrigger
                              render={
                                <Button
                                  variant="ghost"
                                  size="icon-sm"
                                  aria-label={`Acciones para ${project.name}`}
                                />
                              }
                            >
                              <DotsThreeIcon />
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end" className="w-fit">
                              <DropdownMenuGroup>
                                <DropdownMenuItem onClick={() => openProject(project.id)}>
                                  <ArrowSquareOutIcon />
                                  Abrir
                                </DropdownMenuItem>
                                <DropdownMenuItem
                                  onClick={() => setEditing({ project, open: true })}
                                >
                                  <PencilSimpleIcon />
                                  Editar
                                </DropdownMenuItem>
                              </DropdownMenuGroup>
                              {isOrganizationAdmin && (
                                <>
                                  <DropdownMenuSeparator />
                                  <DropdownMenuGroup>
                                    <DropdownMenuItem
                                      variant="destructive"
                                      onClick={() => setDeleting({ project, open: true })}
                                    >
                                      <TrashIcon />
                                      Eliminar
                                    </DropdownMenuItem>
                                  </DropdownMenuGroup>
                                </>
                              )}
                            </DropdownMenuContent>
                          </DropdownMenu>
                        )}
                      </TableCell>
                    )}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
          <ListPagination
            label="Paginación de proyectos"
            page={projects.data.page}
            pages={projects.data.pages}
            pageSize={projects.data.pageSize}
            total={projects.data.total}
            count={projects.data.items.length}
            onPageSizeChange={(nextPageSize) => void setPageSize(nextPageSize)}
          />
        </div>
      )}

      <ProjectFormSheet
        open={creating}
        onOpenChange={setCreating}
        onSaved={(project) => openProject(project.id)}
      />
      <ProjectFormSheet
        open={editing.open}
        onOpenChange={(open) => setEditing((current) => ({ ...current, open }))}
        project={editing.project}
      />
      <ConfirmDialog
        open={deleting.open}
        onOpenChange={(open) => setDeleting((current) => ({ ...current, open }))}
        title={`¿Eliminar ${deleting.project?.name ?? "el proyecto"}?`}
        description={
          deleting.project?.memberCount
            ? `Sus ${plural(deleting.project.memberCount, "miembro", "miembros")} perderán el acceso al proyecto, pero seguirán en la organización. Esta acción no se puede deshacer.`
            : "Esta acción no se puede deshacer."
        }
        confirmLabel="Eliminar"
        onConfirm={onDelete}
        pending={deleteProject.isPending}
      />
    </div>
  )
}
