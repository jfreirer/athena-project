import { MagnifyingGlassIcon } from "@phosphor-icons/react"

import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import { useListSearch } from "@/hooks/use-list-search"

/**
 * A search of a list page found nothing: say so and offer to clear it.
 * `nothing`: e.g. "Ningún usuario" / "Ninguna organización".
 */
export function NoSearchResults({ nothing }: { nothing: string }) {
  const { query, setQuery } = useListSearch()
  return (
    <Empty className="border">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <MagnifyingGlassIcon />
        </EmptyMedia>
        <EmptyTitle>Sin resultados</EmptyTitle>
        <EmptyDescription>
          {nothing} coincide con «{query}».
        </EmptyDescription>
      </EmptyHeader>
      <EmptyContent>
        <Button variant="outline" onClick={() => void setQuery("")}>
          Limpiar búsqueda
        </Button>
      </EmptyContent>
    </Empty>
  )
}
