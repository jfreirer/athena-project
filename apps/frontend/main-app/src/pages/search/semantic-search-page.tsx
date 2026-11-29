import { useEffect, useMemo, useState } from 'react'
import { PageHeader } from "@/components/page-header"
import { MagnifyingGlassIcon, WarningCircleIcon } from '@phosphor-icons/react'
import { Link } from '@tanstack/react-router'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from '@/components/ui/empty'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useProjects } from '@/hooks/queries/projects/use-projects'
import { SimilarityBar } from '@/components/similarity-bar'
import { useSemanticSearch } from '@/hooks/queries/search/use-semantic-search'
import { getSearchErrorMessage } from '@/services/search/search.service'
import type { SemanticSearchResult, SemanticSourceType } from '@/services/search/search.types'
import { parseTaskNumber } from '@/services/tasks/tasks.mappers'

const SOURCE_TYPE_ITEMS = [
  { value: 'all', label: 'Todos los origenes' },
  { value: 'document', label: 'Documentos' },
  { value: 'project', label: 'Proyectos' },
  { value: 'task', label: 'Tareas' },
  { value: 'comment', label: 'Comentarios' },
  { value: 'task_history', label: 'Historial de tareas' },
] as const

const LIMIT_ITEMS = [
  { value: '10', label: '10 resultados' },
  { value: '20', label: '20 resultados' },
  { value: '50', label: '50 resultados' },
] as const

function sourceBadgeLabel(type: SemanticSourceType) {
  switch (type) {
    case 'document':
      return 'Documento'
    case 'project':
      return 'Proyecto'
    case 'task':
      return 'Tarea'
    case 'comment':
      return 'Comentario'
    case 'task_history':
      return 'Historial'
  }
}

function ResultTarget({ result }: { result: SemanticSearchResult }) {
  const taskNumber = result.taskKey ? parseTaskNumber(result.taskKey.split('-').pop() ?? '') : null

  if (result.project?.projectId && taskNumber) {
    return (
      <Link
        to="/projects/$projectId/tasks/$taskNumber"
        params={{ projectId: result.project.projectId, taskNumber: String(taskNumber) }}
        className="hover:underline"
      >
        {result.taskKey}
      </Link>
    )
  }

  if (result.project?.projectId) {
    return (
      <Link
        to="/projects/$projectId"
        params={{ projectId: result.project.projectId }}
        className="hover:underline"
      >
        {result.project.key}
      </Link>
    )
  }
  if (result.document?.documentId) {
    return (
      <Link to="/documents" className="hover:underline">
        {result.document.title}
      </Link>
    )
  }

  return <span>Resultado sin enlace</span>
}

function sourceSummary(result: SemanticSearchResult) {
  if (result.document) return result.document.title
  if (result.taskKey) return result.taskKey
  if (result.project) return `${result.project.key} · ${result.project.name}`
  return 'Organizacion'
}

export function SemanticSearchPage() {
  const [text, setText] = useState('')
  const [query, setQuery] = useState('')
  const [sourceType, setSourceType] = useState<SemanticSourceType | 'all'>('all')
  const [projectId, setProjectId] = useState<string | null>(null)
  const [limit, setLimit] = useState(10)

  useEffect(() => {
    const timer = window.setTimeout(() => setQuery(text.trim()), 300)
    return () => window.clearTimeout(timer)
  }, [text])

  const projects = useProjects({ page: 1, pageSize: 100, sort: 'name', order: 'asc' })
  const projectItems = useMemo(
    () => (projects.data?.items ?? []).map((project) => ({ value: project.id, label: `${project.key} · ${project.name}` })),
    [projects.data?.items],
  )
  const projectSelectItems = useMemo(
    () => [{ value: '__all__', label: 'Toda la organizacion' }, ...projectItems],
    [projectItems],
  )

  const search = useSemanticSearch({
    query,
    sourceType,
    projectId,
    limit,
  })

  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      <PageHeader
        title="Búsqueda semántica"
        description="Encuentra fragmentos relevantes en documentos, tareas, comentarios y proyectos de tu organización."
      />

      <section className="grid gap-3 md:grid-cols-[2fr_1fr_1fr_1fr]">
        <div className="relative">
          <MagnifyingGlassIcon className="pointer-events-none absolute top-1/2 left-2 size-3.5 -translate-y-1/2 text-muted-foreground" />
          <Input
            variant="pill"
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="Buscar por significado..."
            className="pl-7"
            aria-label="Consulta de busqueda semantica"
          />
        </div>

        <Select
          items={SOURCE_TYPE_ITEMS.map((item) => ({ value: item.value, label: item.label }))}
          value={sourceType}
          onValueChange={(value) => setSourceType((value as SemanticSourceType | 'all') || 'all')}
        >
          <SelectTrigger variant="pill" aria-label="Tipo de origen">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectGroup>
              {SOURCE_TYPE_ITEMS.map((item) => (
                <SelectItem key={item.value} value={item.value}>
                  {item.label}
                </SelectItem>
              ))}
            </SelectGroup>
          </SelectContent>
        </Select>

        <Select
          items={projectSelectItems}
          value={projectId ?? '__all__'}
          onValueChange={(value) => {
            setProjectId(value === '__all__' ? null : (value as string))
          }}
        >
          <SelectTrigger variant="pill" aria-label="Proyecto">
            <SelectValue placeholder={projects.isPending ? 'Cargando proyectos...' : 'Toda la organizacion'} />
          </SelectTrigger>
          <SelectContent className="w-max max-w-[min(36rem,calc(100vw-2rem))]">
            <SelectGroup>
              {projectSelectItems.map((item) => (
                <SelectItem key={item.value} value={item.value}>
                  {item.label}
                </SelectItem>
              ))}
            </SelectGroup>
          </SelectContent>
        </Select>

        <Select
          items={LIMIT_ITEMS.map((item) => ({ value: item.value, label: item.label }))}
          value={String(limit)}
          onValueChange={(value) => setLimit(Number(value) || 10)}
        >
          <SelectTrigger variant="pill" aria-label="Numero de resultados">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectGroup>
              {LIMIT_ITEMS.map((item) => (
                <SelectItem key={item.value} value={item.value}>
                  {item.label}
                </SelectItem>
              ))}
            </SelectGroup>
          </SelectContent>
        </Select>
      </section>

      {!query.trim() ? (
        <Empty>
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <MagnifyingGlassIcon />
            </EmptyMedia>
            <EmptyTitle>Escribe una consulta</EmptyTitle>
            <EmptyDescription>
              Por ejemplo: &quot;como se resolvio el bug de login&quot; o &quot;politica de vacaciones&quot;.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : search.isPending ? (
        <div className="flex flex-col gap-2">
          {Array.from({ length: 6 }, (_, index) => (
            <Skeleton key={index} className="h-24 w-full" />
          ))}
        </div>
      ) : search.isError ? (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudo completar la busqueda</AlertTitle>
          <AlertDescription>{getSearchErrorMessage(search.error)}</AlertDescription>
        </Alert>
      ) : search.data.results.length === 0 ? (
        <Empty>
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <MagnifyingGlassIcon />
            </EmptyMedia>
            <EmptyTitle>Sin resultados</EmptyTitle>
            <EmptyDescription>No hay fragmentos relevantes para esa consulta con los filtros actuales.</EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <ul className="flex flex-col gap-2">
          {search.data.results.map((result) => (
            <li key={result.chunkId} className="rounded-2xl border p-3">
              <div className="mb-2 flex flex-wrap items-center gap-2 text-xs">
                <Badge variant="outline">{sourceBadgeLabel(result.sourceType)}</Badge>
                <SimilarityBar value={result.similarity} />
                <span className="text-muted-foreground">{sourceSummary(result)}</span>
              </div>

              <p className="whitespace-pre-wrap text-sm">{result.content}</p>

              <div className="mt-2 text-xs text-muted-foreground">
                <ResultTarget result={result} />
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
