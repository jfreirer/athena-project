import { useEffect, useRef, useState } from "react"
import { MagnifyingGlassIcon, XIcon } from "@phosphor-icons/react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { useListSearch } from "@/hooks/use-list-search"
import { cn } from "@/lib/utils"

interface ListSearchInputProps {
  placeholder: string
  /** Accessible name, e.g. "Buscar usuarios". */
  label: string
  className?: string
}

/**
 * Search box of a list page. The text goes to the URL (`?q=`) once the user stops
 * typing, so the search survives reloads and can be shared.
 */
export function ListSearchInput({ placeholder, label, className }: ListSearchInputProps) {
  const { query, setQuery } = useListSearch()
  const [text, setText] = useState(query)
  const timer = useRef<number | undefined>(undefined)
  useEffect(() => () => window.clearTimeout(timer.current), [])

  // The URL changed from elsewhere (e.g. "Limpiar búsqueda", back button): show it
  const [syncedQuery, setSyncedQuery] = useState(query)
  if (query !== syncedQuery) {
    setSyncedQuery(query)
    if (query !== text.trim()) setText(query)
  }

  const onChange = (value: string) => {
    setText(value)
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => void setQuery(value.trim()), 300)
  }

  const clear = () => {
    window.clearTimeout(timer.current)
    setText("")
    void setQuery("")
  }

  return (
    <div className={cn("relative w-full sm:w-72", className)}>
      <MagnifyingGlassIcon className="pointer-events-none absolute top-1/2 left-2.5 size-3.5 -translate-y-1/2 text-muted-foreground" />
      <Input
        variant="pill"
        type="search"
        value={text}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={(event) => event.key === "Escape" && text && clear()}
        placeholder={placeholder}
        aria-label={label}
        maxLength={255}
        className="pr-8 pl-8 [&::-webkit-search-cancel-button]:hidden"
      />
      {text && (
        <Button
          variant="ghost"
          size="icon-xs"
          className="absolute top-1/2 right-1 -translate-y-1/2"
          onClick={clear}
          aria-label="Limpiar búsqueda"
        >
          <XIcon />
        </Button>
      )}
    </div>
  )
}
