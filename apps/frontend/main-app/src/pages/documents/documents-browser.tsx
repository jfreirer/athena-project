import { useEffect, useRef, useState } from "react"
import {
  DotsThreeIcon,
  DownloadSimpleIcon,
  FileIcon,
  FilePdfIcon,
  FileTextIcon,
  FileDocIcon,
  FileXlsIcon,
  FilePptIcon,
  FolderIcon,
  FolderPlusIcon,
  ClockCounterClockwiseIcon,
  MagnifyingGlassIcon,
  PencilSimpleIcon,
  ProhibitIcon,
  TrashIcon,
  UploadSimpleIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

import { ConfirmDialog } from "@/components/confirm-dialog"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { toast } from "@/components/ui/toast"
import {
  useDocumentMutations,
  useDocuments,
  useFolders,
} from "@/hooks/queries/documents/use-documents"
import { formatRelative } from "@/lib/format"
import {
  DOCUMENTS_PAGE_SIZE,
  getDocumentErrorMessage,
  getFolderErrorMessage,
} from "@/services/documents/documents.service"
import {
  ACCEPTED_FILES,
  isProcessing,
  type DocumentContainer,
  type DocumentItem,
  type Folder,
} from "@/services/documents/documents.types"
import {
  EditDocumentDialog,
  FolderNameDialog,
  UploadDocumentDialog,
  VersionsDialog,
} from "./document-dialogs"
import { formatBytes, VERSION_STATUS_LABELS } from "./document-format"

function DocumentIcon({ mimeType }: { mimeType: string | undefined }) {
  const className = "size-5 shrink-0 text-muted-foreground"
  if (!mimeType) return <FileIcon className={className} />
  if (mimeType === "application/pdf") return <FilePdfIcon className={className} />
  if (mimeType.includes("wordprocessing")) return <FileDocIcon className={className} />
  if (mimeType.includes("spreadsheet") || mimeType === "text/csv")
    return <FileXlsIcon className={className} />
  if (mimeType.includes("presentation")) return <FilePptIcon className={className} />
  return <FileTextIcon className={className} />
}

function StatusBadge({ document }: { document: DocumentItem }) {
  // An excluded document is never processed: its version status says nothing useful
  if (document.excluded) {
    return (
      <Badge
        variant="secondary"
        title="Un administrador lo ha excluido del índice: no aparece en la búsqueda ni en las respuestas del agente"
      >
        <ProhibitIcon className="size-3" />
        Excluido del índice
      </Badge>
    )
  }
  const status = document.currentVersion?.status
  if (!status || status === "indexed") return null
  if (status === "not_indexed") {
    return (
      <Badge
        variant="outline"
        title="No se ha indexado: no aparece en la búsqueda ni en las respuestas del agente hasta que un administrador lo indexe desde Indexación"
      >
        {VERSION_STATUS_LABELS.not_indexed}
      </Badge>
    )
  }
  if (status === "failed") {
    return (
      <Badge
        variant="destructive"
        title="No se pudo extraer el texto (fichero dañado, protegido o escaneado sin texto)"
      >
        {VERSION_STATUS_LABELS.failed}
      </Badge>
    )
  }
  return (
    <Badge variant="secondary">
      <Spinner className="size-3" />
      {VERSION_STATUS_LABELS[status]}
    </Badge>
  )
}

type Dialog =
  | { kind: "upload" }
  | { kind: "edit"; document: DocumentItem }
  | { kind: "versions"; document: DocumentItem }
  | { kind: "delete"; document: DocumentItem }
  | { kind: "new-folder" }
  | { kind: "rename-folder"; folder: Folder }
  | { kind: "delete-folder"; folder: Folder }
  | null

/**
 * Documents of the organization, of a project or of a task: folders (except for
 * tasks), upload, versions, download, edit and delete. Uploaded files are processed
 * by rag-api so the search and the AI features can use them.
 */
export function DocumentsBrowser({
  container,
  canWrite,
}: {
  container: DocumentContainer
  /** Upload, edit and delete (the API checks it too). */
  canWrite: boolean
}) {
  const withFolders = container.scope !== "task"
  const projectId = container.scope === "organization" ? null : container.projectId
  const [folderId, setFolderId] = useState<string | null>(null)
  const [text, setText] = useState("")
  const [search, setSearch] = useState("")
  const [dialog, setDialog] = useState<Dialog>(null)
  const versionInput = useRef<HTMLInputElement>(null)
  const versionTarget = useRef<DocumentItem | null>(null)

  useEffect(() => {
    const timer = window.setTimeout(() => setSearch(text.trim()), 300)
    return () => window.clearTimeout(timer)
  }, [text])

  const documents = useDocuments(container, { search, folderId })
  const folders = useFolders(projectId, withFolders)
  const mutations = useDocumentMutations(container)

  const allFolders = folders.data ?? []
  const byId = new Map(allFolders.map((folder) => [folder.id, folder]))
  const trail: Folder[] = []
  for (let current = folderId ? byId.get(folderId) : undefined; current; ) {
    trail.unshift(current)
    current = current.parentId ? byId.get(current.parentId) : undefined
  }
  const subfolders = search
    ? []
    : allFolders
        .filter((folder) => folder.parentId === folderId)
        .sort((a, b) => a.name.localeCompare(b.name))

  const download = (documentId: string, versionId?: string) =>
    mutations.download.mutate(
      { documentId, versionId },
      {
        onError: (error) =>
          toast.add({
            type: "error",
            title: "No se pudo descargar",
            description: getDocumentErrorMessage(error),
          }),
      },
    )

  const onVersionFile = (file: File | undefined) => {
    const document = versionTarget.current
    if (!file || !document) return
    mutations.uploadVersion.mutate(
      { documentId: document.id, file },
      {
        onSuccess: () =>
          toast.add({
            type: "success",
            title: "Nueva versión subida",
            description: `${document.title}: se está procesando.`,
          }),
        onError: (error) =>
          toast.add({
            type: "error",
            title: "No se pudo subir la versión",
            description: getDocumentErrorMessage(error),
          }),
      },
    )
  }

  const items = documents.data?.items ?? []
  const empty = !documents.isPending && items.length === 0 && subfolders.length === 0

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative min-w-56 flex-1">
          <MagnifyingGlassIcon className="pointer-events-none absolute top-1/2 left-2 size-3.5 -translate-y-1/2 text-muted-foreground" />
          <Input
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="Buscar por título o descripción"
            aria-label="Buscar documentos"
            className="pl-7"
          />
        </div>
        {canWrite && withFolders && (
          <Button variant="outline" onClick={() => setDialog({ kind: "new-folder" })}>
            <FolderPlusIcon data-icon="inline-start" />
            Nueva carpeta
          </Button>
        )}
        {canWrite && (
          <Button onClick={() => setDialog({ kind: "upload" })}>
            <UploadSimpleIcon data-icon="inline-start" />
            Subir documento
          </Button>
        )}
      </div>

      {withFolders && !search && (
        <nav aria-label="Carpeta actual" className="flex flex-wrap items-center gap-1 text-sm">
          <Button variant="ghost" size="sm" onClick={() => setFolderId(null)} disabled={!folderId}>
            Documentos
          </Button>
          {trail.map((folder) => (
            <span key={folder.id} className="flex items-center gap-1">
              <span className="text-muted-foreground">/</span>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setFolderId(folder.id)}
                disabled={folder.id === folderId}
              >
                {folder.name}
              </Button>
            </span>
          ))}
        </nav>
      )}
      {search && (
        <p className="text-xs text-muted-foreground">Resultados en todas las carpetas.</p>
      )}

      {documents.isError ? (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertDescription>{getDocumentErrorMessage(documents.error)}</AlertDescription>
        </Alert>
      ) : documents.isPending ? (
        <div className="flex flex-col gap-2">
          <Skeleton className="h-12 w-full" />
          <Skeleton className="h-12 w-full" />
        </div>
      ) : empty ? (
        <Empty className="border">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <FileIcon />
            </EmptyMedia>
            <EmptyTitle>{search ? "Sin resultados" : "No hay documentos"}</EmptyTitle>
            <EmptyDescription>
              {search
                ? "Ningún documento coincide con la búsqueda."
                : canWrite
                  ? "Sube políticas, especificaciones o actas: la búsqueda y la IA podrán usarlas."
                  : "Todavía no se ha subido ningún documento aquí."}
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <ul className="flex flex-col divide-y rounded-2xl border">
          {subfolders.map((folder) => (
            <li key={folder.id} className="flex items-center gap-3 px-3 py-2">
              <FolderIcon className="size-5 shrink-0 text-muted-foreground" weight="fill" />
              <button
                type="button"
                className="min-w-0 flex-1 truncate text-left text-sm hover:underline"
                onClick={() => setFolderId(folder.id)}
              >
                {folder.name}
              </button>
              {canWrite && (
                <DropdownMenu>
                  <DropdownMenuTrigger
                    render={
                      <Button variant="ghost" size="icon" aria-label={`Acciones de ${folder.name}`} />
                    }
                  >
                    <DotsThreeIcon />
                  </DropdownMenuTrigger>
                  <DropdownMenuContent align="end" className="w-fit">
                    <DropdownMenuGroup>
                      <DropdownMenuItem onClick={() => setDialog({ kind: "rename-folder", folder })}>
                        <PencilSimpleIcon />
                        Renombrar
                      </DropdownMenuItem>
                      <DropdownMenuItem
                        variant="destructive"
                        onClick={() => setDialog({ kind: "delete-folder", folder })}
                      >
                        <TrashIcon />
                        Eliminar
                      </DropdownMenuItem>
                    </DropdownMenuGroup>
                  </DropdownMenuContent>
                </DropdownMenu>
              )}
            </li>
          ))}
          {items.map((document) => (
            <li key={document.id} className="flex items-center gap-3 px-3 py-2">
              <DocumentIcon mimeType={document.currentVersion?.mimeType} />
              <div className="flex min-w-0 flex-1 flex-col">
                <div className="flex min-w-0 flex-wrap items-center gap-2">
                  <button
                    type="button"
                    className="truncate text-left text-sm hover:underline"
                    onClick={() => download(document.id)}
                    title="Descargar"
                  >
                    {document.title}
                  </button>
                  <StatusBadge document={document} />
                </div>
                <span className="truncate text-xs text-muted-foreground">
                  {document.currentVersion &&
                    `v${document.currentVersion.number} · ${document.currentVersion.filename} · ${formatBytes(document.currentVersion.sizeBytes)} · `}
                  {formatRelative(document.updatedAt)}
                  {document.updatedBy && ` · ${document.updatedBy}`}
                  {document.description && ` · ${document.description}`}
                </span>
              </div>
              <DropdownMenu>
                <DropdownMenuTrigger
                  render={
                    <Button variant="ghost" size="icon" aria-label={`Acciones de ${document.title}`} />
                  }
                >
                  <DotsThreeIcon />
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-fit">
                  <DropdownMenuGroup>
                    <DropdownMenuItem onClick={() => download(document.id)}>
                      <DownloadSimpleIcon />
                      Descargar
                    </DropdownMenuItem>
                    <DropdownMenuItem onClick={() => setDialog({ kind: "versions", document })}>
                      <ClockCounterClockwiseIcon />
                      Versiones
                    </DropdownMenuItem>
                  </DropdownMenuGroup>
                  {canWrite && (
                    <>
                      <DropdownMenuSeparator />
                      <DropdownMenuGroup>
                        <DropdownMenuItem
                          disabled={isProcessing(document) || mutations.uploadVersion.isPending}
                          onClick={() => {
                            versionTarget.current = document
                            versionInput.current?.click()
                          }}
                        >
                          <UploadSimpleIcon />
                          Subir nueva versión
                        </DropdownMenuItem>
                        <DropdownMenuItem onClick={() => setDialog({ kind: "edit", document })}>
                          <PencilSimpleIcon />
                          Editar
                        </DropdownMenuItem>
                        <DropdownMenuItem
                          variant="destructive"
                          onClick={() => setDialog({ kind: "delete", document })}
                        >
                          <TrashIcon />
                          Eliminar
                        </DropdownMenuItem>
                      </DropdownMenuGroup>
                    </>
                  )}
                </DropdownMenuContent>
              </DropdownMenu>
            </li>
          ))}
        </ul>
      )}
      {(documents.data?.total ?? 0) > DOCUMENTS_PAGE_SIZE && (
        <p className="text-xs text-muted-foreground">
          Se muestran los primeros {DOCUMENTS_PAGE_SIZE} de {documents.data!.total}. Usa la búsqueda
          o las carpetas para encontrar el resto.
        </p>
      )}

      <input
        ref={versionInput}
        type="file"
        accept={ACCEPTED_FILES}
        className="hidden"
        onChange={(event) => {
          onVersionFile(event.target.files?.[0])
          event.target.value = ""
        }}
      />

      {dialog?.kind === "upload" && (
        <UploadDocumentDialog
          open
          onOpenChange={(open) => {
            if (!open) {
              setDialog(null)
              mutations.upload.reset()
            }
          }}
          folders={withFolders ? allFolders : null}
          initialFolderId={folderId}
          pending={mutations.upload.isPending}
          error={mutations.upload.error}
          onUpload={(input, done) =>
            mutations.upload.mutate(input, {
              onSuccess: (document) => {
                toast.add({
                  type: "success",
                  title: "Documento subido",
                  description: `${document.title}: se está procesando.`,
                })
                done()
              },
            })
          }
        />
      )}
      {dialog?.kind === "edit" && (
        <EditDocumentDialog
          document={dialog.document}
          folders={withFolders ? allFolders : null}
          onOpenChange={(open) => {
            if (!open) {
              setDialog(null)
              mutations.update.reset()
            }
          }}
          pending={mutations.update.isPending}
          error={mutations.update.error}
          onSave={(input, done) =>
            mutations.update.mutate(
              {
                documentId: dialog.document.id,
                input: withFolders ? input : { title: input.title, description: input.description },
              },
              { onSuccess: done },
            )
          }
        />
      )}
      {dialog?.kind === "versions" && (
        <VersionsDialog
          document={dialog.document}
          onOpenChange={(open) => !open && setDialog(null)}
          onDownload={(versionId) => download(dialog.document.id, versionId)}
        />
      )}
      {(dialog?.kind === "new-folder" || dialog?.kind === "rename-folder") && (
        <FolderNameDialog
          title={dialog.kind === "new-folder" ? "Nueva carpeta" : "Renombrar carpeta"}
          initialName={dialog.kind === "rename-folder" ? dialog.folder.name : ""}
          onOpenChange={(open) => {
            if (!open) {
              setDialog(null)
              mutations.createFolder.reset()
              mutations.updateFolder.reset()
            }
          }}
          pending={mutations.createFolder.isPending || mutations.updateFolder.isPending}
          error={mutations.createFolder.error ?? mutations.updateFolder.error}
          onSave={(name, done) =>
            dialog.kind === "new-folder"
              ? mutations.createFolder.mutate(
                  { name, projectId, parentId: folderId },
                  { onSuccess: done },
                )
              : mutations.updateFolder.mutate(
                  { folderId: dialog.folder.id, input: { name } },
                  { onSuccess: done },
                )
          }
        />
      )}
      <ConfirmDialog
        open={dialog?.kind === "delete"}
        onOpenChange={(open) => !open && setDialog(null)}
        title={`¿Eliminar ${dialog?.kind === "delete" ? dialog.document.title : "el documento"}?`}
        description="Se eliminarán todas sus versiones y dejará de aparecer en las búsquedas. Esta acción no se puede deshacer."
        confirmLabel="Eliminar"
        pending={mutations.remove.isPending}
        onConfirm={() =>
          dialog?.kind === "delete" &&
          mutations.remove.mutate(dialog.document.id, {
            onSuccess: () => setDialog(null),
            onError: (error) =>
              toast.add({
                type: "error",
                title: "No se pudo eliminar",
                description: getDocumentErrorMessage(error),
              }),
          })
        }
      />
      <ConfirmDialog
        open={dialog?.kind === "delete-folder"}
        onOpenChange={(open) => !open && setDialog(null)}
        title={`¿Eliminar la carpeta ${dialog?.kind === "delete-folder" ? dialog.folder.name : ""}?`}
        description="Solo se pueden eliminar carpetas vacías: mueve o elimina antes sus documentos y subcarpetas."
        confirmLabel="Eliminar"
        pending={mutations.removeFolder.isPending}
        onConfirm={() =>
          dialog?.kind === "delete-folder" &&
          mutations.removeFolder.mutate(dialog.folder.id, {
            onSuccess: () => setDialog(null),
            onError: (error) =>
              toast.add({
                type: "error",
                title: "No se pudo eliminar la carpeta",
                description: getFolderErrorMessage(error),
              }),
          })
        }
      />
    </div>
  )
}
