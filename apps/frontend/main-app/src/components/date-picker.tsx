import { useState } from "react"
import { CalendarBlankIcon, XIcon } from "@phosphor-icons/react"
import { format, parseISO } from "date-fns"
import type { DateRange } from "react-day-picker"
import { es } from "react-day-picker/locale"

import { Button } from "@/components/ui/button"
import { Calendar } from "@/components/ui/calendar"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { formatDay, localToday } from "@/lib/format"
import { cn } from "@/lib/utils"

/** Days are exchanged as `YYYY-MM-DD` (the API format) and parsed as local dates. */
const toDate = (value: string | null | undefined) => (value ? parseISO(value) : undefined)
const toIso = (date: Date) => format(date, "yyyy-MM-dd")

interface DatePickerProps {
  /** `YYYY-MM-DD`, or null for no date. */
  value: string | null
  onChange: (value: string | null) => void
  id?: string
  placeholder?: string
  /** Show a button to clear the date (optional fields). */
  clearable?: boolean
  /** Last selectable day (`YYYY-MM-DD`), e.g. today for past work. */
  max?: string
  disabled?: boolean
  "aria-invalid"?: boolean
  "aria-label"?: string
  className?: string
}

/**
 * A day picker: a field (underlined, like the inputs of forms) showing the date ("15 oct 2026") that opens a calendar in
 * Spanish (weeks start on Monday).
 */
export function DatePicker({
  value,
  onChange,
  id,
  placeholder = "Elige un día",
  clearable = false,
  max,
  disabled,
  className,
  "aria-invalid": ariaInvalid,
  "aria-label": ariaLabel,
}: DatePickerProps) {
  const [open, setOpen] = useState(false)
  const selected = toDate(value)
  const maxDate = toDate(max)
  const today = localToday()

  const pick = (next: string | null) => {
    onChange(next)
    setOpen(false)
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger
        render={
          <Button
            id={id}
            variant="outline"
            disabled={disabled}
            aria-invalid={ariaInvalid}
            aria-label={ariaLabel}
            className={cn(
              // The underline of the form fields (see `Input`)
              "w-full justify-start rounded-none border-0 border-b border-muted-foreground/40 bg-transparent px-0 font-normal hover:bg-transparent focus-visible:border-ring focus-visible:shadow-[0_1px_0_0_var(--color-ring)] focus-visible:ring-0 aria-invalid:border-destructive aria-invalid:shadow-[0_1px_0_0_var(--color-destructive)] aria-invalid:ring-0 has-data-[icon=inline-start]:pl-0 dark:bg-transparent dark:hover:bg-transparent",
              !value && "text-muted-foreground",
              className,
            )}
          />
        }
      >
        <CalendarBlankIcon data-icon="inline-start" />
        <span className="truncate">{value ? formatDay(value) : placeholder}</span>
      </PopoverTrigger>
      <PopoverContent align="start" className="w-auto p-0">
        <Calendar
          mode="single"
          locale={es}
          selected={selected}
          defaultMonth={selected ?? maxDate}
          onSelect={(date) => date && pick(toIso(date))}
          disabled={maxDate ? { after: maxDate } : undefined}
          autoFocus
        />
        <div className="flex items-center justify-between gap-2 border-t p-2">
          <Button
            variant="ghost"
            size="sm"
            disabled={!!max && today > max}
            onClick={() => pick(today)}
          >
            Hoy
          </Button>
          {clearable && value && (
            <Button variant="ghost" size="sm" onClick={() => pick(null)}>
              <XIcon data-icon="inline-start" />
              Quitar fecha
            </Button>
          )}
        </div>
      </PopoverContent>
    </Popover>
  )
}

interface DateRangePickerProps {
  /** `YYYY-MM-DD` ends; both included. */
  from?: string
  to?: string
  onChange: (range: { from: string; to: string }) => void
  "aria-label"?: string
  className?: string
}

/**
 * A period picker: one calendar (two months side by side) to choose the first and the
 * last day. Applied with "Aplicar"; closing discards the change.
 */
export function DateRangePicker({
  from,
  to,
  onChange,
  className,
  "aria-label": ariaLabel = "Periodo",
}: DateRangePickerProps) {
  const [open, setOpen] = useState(false)
  const [draft, setDraft] = useState<DateRange | undefined>()

  const onOpenChange = (next: boolean) => {
    setOpen(next)
    // Start from the applied period every time it opens
    if (next) setDraft(from ? { from: toDate(from), to: toDate(to ?? from) } : undefined)
  }

  const apply = () => {
    if (!draft?.from) return
    onChange({ from: toIso(draft.from), to: toIso(draft.to ?? draft.from) })
    setOpen(false)
  }

  const label = from && to ? `${formatDay(from)} – ${formatDay(to)}` : "Elige las fechas"

  return (
    <Popover open={open} onOpenChange={onOpenChange}>
      <PopoverTrigger
        render={
          <Button
            variant="outline"
            aria-label={`${ariaLabel}: ${label}`}
            className={cn("justify-start font-normal", !from && "text-muted-foreground", className)}
          />
        }
      >
        <CalendarBlankIcon data-icon="inline-start" />
        {label}
      </PopoverTrigger>
      <PopoverContent align="start" className="w-auto p-0">
        <Calendar
          mode="range"
          locale={es}
          numberOfMonths={2}
          selected={draft}
          onSelect={setDraft}
          defaultMonth={draft?.from}
          autoFocus
        />
        <div className="flex items-center justify-between gap-2 border-t p-2">
          <span className="text-muted-foreground">
            {draft?.from
              ? `${formatDay(toIso(draft.from))} – ${draft.to ? formatDay(toIso(draft.to)) : "…"}`
              : "Elige el primer día"}
          </span>
          <div className="flex gap-2">
            <Button variant="ghost" size="sm" onClick={() => setOpen(false)}>
              Cancelar
            </Button>
            <Button size="sm" disabled={!draft?.from} onClick={apply}>
              Aplicar
            </Button>
          </div>
        </div>
      </PopoverContent>
    </Popover>
  )
}
