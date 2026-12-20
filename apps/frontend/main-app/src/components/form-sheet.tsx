import { useState, type ComponentProps, type KeyboardEvent, type ReactNode } from "react"
import { XIcon } from "@phosphor-icons/react"

import { ConfirmDialog } from "@/components/confirm-dialog"
import { Button } from "@/components/ui/button"
import {
  Sheet,
  SheetClose,
  SheetContent,
  SheetDescription,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet"
import { HEADER_MARK } from "@/components/page-header"
import { cn } from "@/lib/utils"

/**
 * Side panel (right) for forms and pickers: fixed header and footer, scrollable body.
 *
 *   <FormSheet open={open} onOpenChange={setOpen}>
 *     <FormSheetContent>
 *       <FormSheetHeader>
 *         <FormSheetTitle>Nuevo equipo</FormSheetTitle>
 *         <FormSheetDescription>…</FormSheetDescription>
 *       </FormSheetHeader>
 *       <FormSheetForm onSubmit={onSubmit}>
 *         <FormSheetBody>…fields…</FormSheetBody>
 *         <FormSheetFooter>…Cancelar / Guardar…</FormSheetFooter>
 *       </FormSheetForm>
 *     </FormSheetContent>
 *   </FormSheet>
 *
 * Without a form (e.g. a picker), put `FormSheetBody` and `FormSheetFooter` directly
 * inside `FormSheetContent`. Confirmations stay as centered dialogs (`ConfirmDialog`).
 */
/**
 * `dirty`: the form has unsaved changes. Closing it (the close button, Cancel, Esc, a click
 * outside) then asks first. Closing from the code (`onOpenChange(false)` after saving) never asks.
 */
export function FormSheet({
  dirty = false,
  onOpenChange,
  ...props
}: Omit<ComponentProps<typeof Sheet>, "onOpenChange"> & {
  dirty?: boolean
  onOpenChange?: (open: boolean) => void
}) {
  const [confirming, setConfirming] = useState(false)
  return (
    <>
      <Sheet
        {...props}
        onOpenChange={(open) => {
          if (!open && dirty) setConfirming(true)
          else onOpenChange?.(open)
        }}
      />
      <ConfirmDialog
        open={confirming}
        onOpenChange={setConfirming}
        title="¿Descartar los cambios?"
        description="Has modificado el formulario y todavía no se ha guardado. Si lo cierras ahora, se perderá lo que has escrito."
        confirmLabel="Descartar"
        onConfirm={() => {
          setConfirming(false)
          onOpenChange?.(false)
        }}
      />
    </>
  )
}
export const FormSheetTrigger = SheetTrigger
export const FormSheetClose = SheetClose

const WIDTHS = {
  /** 384px: forms with a few fields. */
  default: "data-[side=right]:sm:w-96",
  /** 448px. */
  md: "data-[side=right]:sm:w-[28rem]",
  /** 520px: long forms, whose short fields go two by two. */
  lg: "data-[side=right]:sm:w-[32.5rem]",
} as const

/** Full width on phones; floating, with rounded corners. `size`: see `WIDTHS`. */
export function FormSheetContent({
  className,
  size = "default",
  ...props
}: ComponentProps<typeof SheetContent> & { size?: keyof typeof WIDTHS }) {
  return (
    <SheetContent
      side="right"
      showCloseButton={false}
      className={cn(
        // Floating panel with rounded corners, like the inset content of the app
        "gap-0 overflow-hidden rounded-2xl duration-150 data-[side=right]:inset-y-2 data-[side=right]:right-2 data-[side=right]:h-[calc(100%-1rem)] data-[side=right]:w-[calc(100%-1rem)] data-[side=right]:border-l-0 data-[side=right]:sm:max-w-none",
        WIDTHS[size],
        className
      )}
      {...props}
    />
  )
}

/**
 * Title and description, marked as a header (the bar of `HEADER_MARK`), with the close button
 * (hide it with `showCloseButton={false}`).
 */
export function FormSheetHeader({
  children,
  showCloseButton = true,
}: {
  children: ReactNode
  showCloseButton?: boolean
}) {
  return (
    <div className="flex items-start gap-3 p-4">
      <div className={cn("flex min-w-0 flex-1 flex-col gap-1", HEADER_MARK)}>{children}</div>
      {showCloseButton && (
        <SheetClose
          render={<Button variant="ghost" size="icon-sm" className="-mt-1 -mr-1" aria-label="Cerrar" />}
        >
          <XIcon />
        </SheetClose>
      )}
    </div>
  )
}

export function FormSheetTitle({ className, ...props }: ComponentProps<typeof SheetTitle>) {
  return <SheetTitle className={cn("text-lg leading-tight", className)} {...props} />
}

export const FormSheetDescription = SheetDescription

/**
 * Wraps body and footer, so Enter in any field submits and the footer stays at the bottom.
 * Ctrl+Enter (Cmd+Enter on Mac) submits from any field, a text area included.
 */
export function FormSheetForm({ className, onKeyDown, ...props }: ComponentProps<"form">) {
  const handleKeyDown = (event: KeyboardEvent<HTMLFormElement>) => {
    onKeyDown?.(event)
    if (event.defaultPrevented) return
    if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
      event.preventDefault()
      event.currentTarget.requestSubmit()
    }
  }
  return (
    <form
      noValidate
      onKeyDown={handleKeyDown}
      className={cn("flex min-h-0 flex-1 flex-col", className)}
      {...props}
    />
  )
}

const isMac = () => /Mac|iPhone|iPad/.test(navigator.platform)

/** The shortcut of the main button of a form, to put inside it: `⌘↵` (`Ctrl ↵` elsewhere). */
export function SubmitShortcut() {
  return (
    <kbd className="ml-1 hidden font-sans text-[0.6875rem] opacity-70 sm:inline" aria-hidden>
      {isMac() ? "⌘↵" : "Ctrl ↵"}
    </kbd>
  )
}

/** A block of related fields, with a small heading (no frame: the space separates it). */
export function FormSheetSection({
  title,
  className,
  children,
}: {
  title: string
  className?: string
  children: ReactNode
}) {
  return (
    <section className={cn("flex flex-col gap-4", className)}>
      <h3 className="text-[0.6875rem] font-medium tracking-wider text-muted-foreground uppercase">
        {title}
      </h3>
      {children}
    </section>
  )
}

/** Two short fields side by side (one under the other on phones). */
export function FormSheetRow({ className, ...props }: ComponentProps<"div">) {
  return <div className={cn("grid gap-4 sm:grid-cols-2", className)} {...props} />
}

export function FormSheetBody({ className, ...props }: ComponentProps<"div">) {
  return (
    <div
      className={cn("flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-4", className)}
      {...props}
    />
  )
}

/** The fade above the buttons only shows where the content scrolls under them. */
export function FormSheetFooter({ className, ...props }: ComponentProps<"div">) {
  return (
    <div
      className={cn(
        "relative z-10 flex justify-end gap-2 bg-popover p-4 before:pointer-events-none before:absolute before:inset-x-0 before:-top-6 before:h-6 before:bg-linear-to-t before:from-popover before:to-transparent",
        className
      )}
      {...props}
    />
  )
}
