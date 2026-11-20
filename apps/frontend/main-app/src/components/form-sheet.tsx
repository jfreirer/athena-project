import type { ComponentProps, ReactNode } from "react"
import { XIcon } from "@phosphor-icons/react"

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
export const FormSheet = Sheet
export const FormSheetTrigger = SheetTrigger
export const FormSheetClose = SheetClose

/** 384px wide on larger screens, full width on phones; floating, with rounded corners. */
export function FormSheetContent({ className, ...props }: ComponentProps<typeof SheetContent>) {
  return (
    <SheetContent
      side="right"
      showCloseButton={false}
      className={cn(
        // Floating panel with rounded corners, like the inset content of the app
        "gap-0 overflow-hidden rounded-2xl data-[side=right]:inset-y-2 data-[side=right]:right-2 data-[side=right]:h-[calc(100%-1rem)] data-[side=right]:w-[calc(100%-1rem)] data-[side=right]:border-l-0 data-[side=right]:sm:w-96",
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
  return <SheetTitle className={cn("text-base", className)} {...props} />
}

export const FormSheetDescription = SheetDescription

/** Wraps body and footer, so Enter in any field submits and the footer stays at the bottom. */
export function FormSheetForm({ className, ...props }: ComponentProps<"form">) {
  return (
    <form noValidate className={cn("flex min-h-0 flex-1 flex-col", className)} {...props} />
  )
}

export function FormSheetBody({ className, ...props }: ComponentProps<"div">) {
  return (
    <div
      className={cn("flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-4", className)}
      {...props}
    />
  )
}

export function FormSheetFooter({ className, ...props }: ComponentProps<"div">) {
  return <div className={cn("flex justify-end gap-2 p-4", className)} {...props} />
}
