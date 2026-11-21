import { useState, type FormEvent } from "react"
import { DownloadSimpleIcon, WarningCircleIcon } from "@phosphor-icons/react"

import { Alert, AlertDescription } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  FormSheet,
  FormSheetBody,
  FormSheetClose,
  FormSheetContent,
  FormSheetDescription,
  FormSheetFooter,
  FormSheetForm,
  FormSheetHeader,
  FormSheetTitle,
  SubmitShortcut,
} from "@/components/form-sheet"
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { useDocumentVersions, useFolders } from "@/hooks/queries/documents/use-documents"
import { formatRelative } from "@/lib/format"
import {
  getDocumentErrorMessage,
  getFolderErrorMessage,
} from "@/services/documents/documents.service"
import {
  ACCEPTED_FILES,
  MAX_UPLOAD_MB,
  type DocumentContainer,
  type DocumentItem,
  type Folder,
} from "@/services/documents/documents.types"
import { folderPaths, formatBytes, VERSION_STATUS_LABELS } from "./document-format"

const NO_FOLDER = "none"

/**
 * A place the user can upload to or create folders in: the organization, or a project where
 * the user is a member or owner. `key`: "org" or the id of the project.
 */
export interface Destination {
  key: string
  label: string
  container: DocumentContainer
}

const projectOf = (destination: Destination | undefined) =>
  destination && destination.container.scope !== "organization"
    ? destination.container.projectId
    : null

/** "Subir a" / "Crear en": only the places the user can write in. */
function DestinationField({
  id,
  label,
  destinations,
  value,
  onChange,
}: {
  id: string
  label: string
  destinations: Destination[]
  value: string
  onChange: (key: string) => void
}) {
  const items = destinations.map((destination) => ({
    value: destination.key,
    label: destination.label,
  }))
  return (
    <Field>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      <Select items={items} value={value} onValueChange={(next) => next && onChange(next)}>
        <SelectTrigger id={id} className="w-full">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectGroup>
            {items.map((item) => (
              <SelectItem key={item.value} value={item.value}>
                {item.label}
              </SelectItem>
            ))}
          </SelectGroup>
        </SelectContent>
      </Select>
    </Field>
  )
}

function FolderSelect({
  id,
  folders,
  value,
  onChange,
}: {
  id: string
  folders: Folder[]
  value: string | null
  onChange: (folderId: string | null) => void
}) {
  const paths = folderPaths(folders)
  const items = [
    { value: NO_FOLDER, label: "Sin carpeta" },
    ...[...paths.entries()]
      .sort((a, b) => a[1].localeCompare(b[1]))
      .map(([folderId, path]) => ({ value: folderId, label: path })),
  ]
  return (
    <Select
      items={items}
      value={value ?? NO_FOLDER}
      onValueChange={(next) => next !== null && onChange(next === NO_FOLDER ? null : next)}
    >
      <SelectTrigger id={id} className="w-full">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        <SelectGroup>
          {items.map((item) => (
            <SelectItem key={item.value} value={item.value}>
              {item.label}
            </SelectItem>
          ))}
        </SelectGroup>
      </SelectContent>
    </Select>
  )
}

function ErrorAlert({ message }: { message: string }) {
  return (
    <Alert variant="destructive">
      <WarningCircleIcon />
      <AlertDescription>{message}</AlertDescription>
    </Alert>
  )
}

/** Upload a new document: the file, and optionally its title, description and folder. */
export function UploadDocumentDialog({
  open,
  onOpenChange,
  folders,
  initialFolderId,
  onUpload,
  pending,
  error,
  destinations,
  initialDestination,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  /** The places the user can upload to, when the page offers several (it chooses one). */
  destinations?: Destination[]
  initialDestination?: string
  /** Null: documents of a task, which never go in folders. Ignored with `destinations`. */
  folders: Folder[] | null
  initialFolderId: string | null
  onUpload: (
    input: {
      file: File
      title: string
      description: string
      folderId: string | null
      container?: DocumentContainer
    },
    done: () => void,
  ) => void
  pending: boolean
  error: unknown
}) {
  const [file, setFile] = useState<File | null>(null)
  const [title, setTitle] = useState("")
  const [description, setDescription] = useState("")
  const [destinationKey, setDestinationKey] = useState(
    initialDestination ?? destinations?.[0]?.key ?? "",
  )
  const destination = destinations?.find((candidate) => candidate.key === destinationKey)
  // Its folders, loaded for the chosen place (the organization's, or a project's)
  const destinationFolders = useFolders(projectOf(destination), !!destinations)
  const folderOptions = destinations ? (destinationFolders.data ?? []) : folders
  const [folderId, setFolderId] = useState(initialFolderId)
  const tooLarge = !!file && file.size > MAX_UPLOAD_MB * 1024 * 1024
  const dirty = !!file || !!title || !!description || folderId !== initialFolderId

  const chooseDestination = (key: string) => {
    setDestinationKey(key)
    // A folder belongs to one place: the chosen one starts at its top level
    setFolderId(key === initialDestination ? initialFolderId : null)
  }

  const onSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (!file || tooLarge) return
    onUpload(
      { file, title, description, folderId, container: destination?.container },
      () => onOpenChange(false),
    )
  }

  return (
    <FormSheet open={open} onOpenChange={onOpenChange} dirty={dirty && !pending}>
      <FormSheetContent>
        <FormSheetHeader>
          <FormSheetTitle>Subir documento</FormSheetTitle>
          <FormSheetDescription>
            Se procesa en segundo plano para que la búsqueda y la IA puedan usarlo.
          </FormSheetDescription>
        </FormSheetHeader>
        <FormSheetForm onSubmit={onSubmit}>
          <FormSheetBody>
            {!!error && <ErrorAlert message={getDocumentErrorMessage(error)} />}
            <FieldGroup>
              {destinations && destinations.length > 0 && (
                <DestinationField
                  id="upload-destination"
                  label="Subir a"
                  destinations={destinations}
                  value={destinationKey}
                  onChange={chooseDestination}
                />
              )}
              <Field data-invalid={tooLarge || undefined}>
                <FieldLabel htmlFor="document-file">Fichero</FieldLabel>
                <Input
                  id="document-file"
                  type="file"
                  accept={ACCEPTED_FILES}
                  autoFocus
                  onChange={(event) => setFile(event.target.files?.[0] ?? null)}
                  aria-invalid={tooLarge}
                />
                <FieldDescription>
                  {tooLarge
                    ? `El fichero supera ${MAX_UPLOAD_MB} MB.`
                    : `PDF, Word, Excel, PowerPoint, Markdown, texto o CSV. Máximo ${MAX_UPLOAD_MB} MB.`}
                </FieldDescription>
              </Field>
              <Field>
                <FieldLabel htmlFor="document-title" optional>
                  Título
                </FieldLabel>
                <Input
                  id="document-title"
                  value={title}
                  maxLength={255}
                  placeholder={
                    file ? file.name.replace(/\.[^.]+$/, "") : "Por defecto, el nombre del fichero"
                  }
                  onChange={(event) => setTitle(event.target.value)}
                />
              </Field>
              <Field>
                <FieldLabel htmlFor="document-description" optional>
                  Descripción
                </FieldLabel>
                <Textarea
                  id="document-description"
                  value={description}
                  maxLength={5000}
                  onChange={(event) => setDescription(event.target.value)}
                />
              </Field>
              {folderOptions && folderOptions.length > 0 && (
                <Field>
                  <FieldLabel htmlFor="document-folder">Carpeta</FieldLabel>
                  <FolderSelect
                    id="document-folder"
                    folders={folderOptions}
                    value={folderId}
                    onChange={setFolderId}
                  />
                </Field>
              )}
            </FieldGroup>
          </FormSheetBody>
          <FormSheetFooter>
            <FormSheetClose render={<Button variant="outline" type="button" disabled={pending} />}>
              Cancelar
            </FormSheetClose>
            <Button type="submit" disabled={!file || tooLarge || pending}>
              {pending && <Spinner data-icon="inline-start" />}
              Subir
              <SubmitShortcut />
            </Button>
          </FormSheetFooter>
        </FormSheetForm>
      </FormSheetContent>
    </FormSheet>
  )
}

/** Title, description and folder of a document. */
export function EditDocumentDialog({
  document,
  folders,
  onOpenChange,
  onSave,
  pending,
  error,
}: {
  document: DocumentItem
  folders: Folder[] | null
  onOpenChange: (open: boolean) => void
  onSave: (
    input: { title: string; description: string | null; folderId: string | null },
    done: () => void,
  ) => void
  pending: boolean
  error: unknown
}) {
  const [title, setTitle] = useState(document.title)
  const [description, setDescription] = useState(document.description ?? "")
  const [folderId, setFolderId] = useState(document.folderId)
  const dirty =
    title !== document.title ||
    description !== (document.description ?? "") ||
    folderId !== document.folderId

  const onSubmit = (event: FormEvent) => {
    event.preventDefault()
    onSave(
      { title: title.trim(), description: description.trim() || null, folderId },
      () => onOpenChange(false),
    )
  }

  return (
    <FormSheet open onOpenChange={onOpenChange} dirty={dirty && !pending}>
      <FormSheetContent>
        <FormSheetHeader>
          <FormSheetTitle>Editar documento</FormSheetTitle>
          <FormSheetDescription>{document.title}</FormSheetDescription>
        </FormSheetHeader>
        <FormSheetForm onSubmit={onSubmit}>
          <FormSheetBody>
            {!!error && <ErrorAlert message={getDocumentErrorMessage(error)} />}
            <FieldGroup>
              <Field>
                <FieldLabel htmlFor="edit-document-title">Título</FieldLabel>
                <Input
                  id="edit-document-title"
                  value={title}
                  maxLength={255}
                  autoFocus
                  onChange={(event) => setTitle(event.target.value)}
                />
              </Field>
              <Field>
                <FieldLabel htmlFor="edit-document-description" optional>
                  Descripción
                </FieldLabel>
                <Textarea
                  id="edit-document-description"
                  value={description}
                  maxLength={5000}
                  onChange={(event) => setDescription(event.target.value)}
                />
              </Field>
              {folders && (
                <Field>
                  <FieldLabel htmlFor="edit-document-folder">Carpeta</FieldLabel>
                  <FolderSelect
                    id="edit-document-folder"
                    folders={folders}
                    value={folderId}
                    onChange={setFolderId}
                  />
                </Field>
              )}
            </FieldGroup>
          </FormSheetBody>
          <FormSheetFooter>
            <FormSheetClose render={<Button variant="outline" type="button" disabled={pending} />}>
              Cancelar
            </FormSheetClose>
            <Button type="submit" disabled={!title.trim() || pending}>
              {pending && <Spinner data-icon="inline-start" />}
              Guardar
              <SubmitShortcut />
            </Button>
          </FormSheetFooter>
        </FormSheetForm>
      </FormSheetContent>
    </FormSheet>
  )
}

/** History of the versions of a document, each one downloadable. */
export function VersionsDialog({
  document,
  onOpenChange,
  onDownload,
}: {
  document: DocumentItem
  onOpenChange: (open: boolean) => void
  onDownload: (versionId: string) => void
}) {
  const versions = useDocumentVersions(document.id)
  return (
    <FormSheet open onOpenChange={onOpenChange}>
      <FormSheetContent>
        <FormSheetHeader>
          <FormSheetTitle>Versiones de {document.title}</FormSheetTitle>
          <FormSheetDescription>
            La búsqueda usa la última versión procesada correctamente.
          </FormSheetDescription>
        </FormSheetHeader>
        <FormSheetBody>
          {versions.isPending ? (
            <Skeleton className="h-24 w-full" />
          ) : versions.isError ? (
            <ErrorAlert message={getDocumentErrorMessage(versions.error)} />
          ) : (
            <ul className="flex flex-col divide-y">
              {versions.data.map((version) => (
                <li key={version.id} className="flex items-center gap-3 p-3 text-sm">
                  <span className="font-mono text-muted-foreground">v{version.number}</span>
                  <div className="flex min-w-0 flex-1 flex-col">
                    <span className="truncate">{version.filename}</span>
                    <span className="text-xs text-muted-foreground">
                      {formatBytes(version.sizeBytes)} · {formatRelative(version.createdAt)}
                      {version.createdBy && ` · ${version.createdBy}`}
                    </span>
                  </div>
                  {version.id === document.indexedVersionId ? (
                    <Badge variant="secondary">En búsqueda</Badge>
                  ) : version.status === "failed" ? (
                    <Badge variant="destructive">{VERSION_STATUS_LABELS.failed}</Badge>
                  ) : null}
                  <Button
                    variant="ghost"
                    size="icon"
                    aria-label={`Descargar la versión ${version.number}`}
                    onClick={() => onDownload(version.id)}
                  >
                    <DownloadSimpleIcon />
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </FormSheetBody>
      </FormSheetContent>
    </FormSheet>
  )
}

/** Name of a new folder, or new name of an existing one. */
export function FolderNameDialog({
  title,
  initialName,
  onOpenChange,
  onSave,
  pending,
  error,
  destinations,
  initialDestination,
}: {
  title: string
  initialName: string
  onOpenChange: (open: boolean) => void
  /** `destination`: where it is created, when the page offers several places. */
  onSave: (name: string, done: () => void, destination?: Destination) => void
  pending: boolean
  error: unknown
  /** The places the user can create folders in (only when creating). */
  destinations?: Destination[]
  initialDestination?: string
}) {
  const [name, setName] = useState(initialName)
  const [destinationKey, setDestinationKey] = useState(
    initialDestination ?? destinations?.[0]?.key ?? "",
  )
  const destination = destinations?.find((candidate) => candidate.key === destinationKey)
  const dirty = name !== initialName

  return (
    <FormSheet open onOpenChange={onOpenChange} dirty={dirty && !pending}>
      <FormSheetContent>
        <FormSheetHeader>
          <FormSheetTitle>{title}</FormSheetTitle>
          <FormSheetDescription>
            {initialName ? "Cambia el nombre de la carpeta." : "Agrupa documentos relacionados."}
          </FormSheetDescription>
        </FormSheetHeader>
        <FormSheetForm
          onSubmit={(event) => {
            event.preventDefault()
            if (name.trim()) onSave(name.trim(), () => onOpenChange(false), destination)
          }}
        >
          <FormSheetBody>
            {!!error && <ErrorAlert message={getFolderErrorMessage(error)} />}
            <FieldGroup>
              {destinations && destinations.length > 0 && (
                <DestinationField
                  id="folder-destination"
                  label="Crear en"
                  destinations={destinations}
                  value={destinationKey}
                  onChange={setDestinationKey}
                />
              )}
              <Field>
                <FieldLabel htmlFor="folder-name">Nombre</FieldLabel>
                <Input
                  id="folder-name"
                  value={name}
                  maxLength={255}
                  autoFocus
                  autoComplete="off"
                  placeholder="Políticas"
                  onChange={(event) => setName(event.target.value)}
                />
              </Field>
            </FieldGroup>
          </FormSheetBody>
          <FormSheetFooter>
            <FormSheetClose render={<Button variant="outline" type="button" disabled={pending} />}>
              Cancelar
            </FormSheetClose>
            <Button type="submit" disabled={!name.trim() || pending}>
              {pending && <Spinner data-icon="inline-start" />}
              Guardar
              <SubmitShortcut />
            </Button>
          </FormSheetFooter>
        </FormSheetForm>
      </FormSheetContent>
    </FormSheet>
  )
}
