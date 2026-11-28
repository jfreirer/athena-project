import { useEffect, useState } from "react"
import { Outlet } from "@tanstack/react-router"

import { AppBreadcrumb } from "@/components/app-breadcrumb"
import {
  COMMAND_PALETTE_KEY,
  CommandPalette,
} from "@/components/command-palette"
import { AppSidebar } from "@/components/app-sidebar"
import {
  ASSISTANT_SHORTCUT_KEY,
  AssistantSidebar,
  AssistantTrigger,
} from "@/components/assistant-sidebar"
import { Separator } from "@/components/ui/separator"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { usePermissions } from "@/hooks/use-permissions"
import {
  SidebarInset,
  SidebarProvider,
  SidebarTrigger,
  useSidebar,
} from "@/components/ui/sidebar"

const isMac = () => /Mac|iPhone|iPad/.test(navigator.platform)

/** Button at the start of the header that folds the navigation sidebar to its icons and back. */
function NavigationToggle() {
  const { open } = useSidebar()
  const label = open ? "Contraer barra lateral" : "Expandir barra lateral"
  const shortcut = isMac() ? "⌘B" : "Ctrl+B"

  return (
    <Tooltip>
      <TooltipTrigger
        render={
          <SidebarTrigger
            size="icon-lg"
            className="text-muted-foreground hover:text-foreground"
          />
        }
      />
      <TooltipContent side="bottom">
        <p>
          {label} <kbd className="ml-1 rounded border px-1 font-mono text-[0.7rem]">{shortcut}</kbd>
        </p>
      </TooltipContent>
    </Tooltip>
  )
}

/** The assistant is a bit wider than the navigation sidebar: it is for reading answers. */
const ASSISTANT_WIDTH = "28rem"

/**
 * Shell for the authenticated area: navigation sidebar on the left, header, routed content and
 * the collapsible assistant sidebar on the right.
 *
 * Each sidebar has its own `SidebarProvider`. The assistant's goes outside, so `useSidebar()`
 * in the header and in the navigation keeps resolving to the navigation's one, and it is
 * controlled from here because the logo that toggles it lives in that header.
 */
export function AppLayout() {
  const [assistantOpen, setAssistantOpen] = useState(false)
  const [paletteOpen, setPaletteOpen] = useState(false)
  const canUseAssistant = usePermissions().can("organization:read")

  // Ctrl+J (Cmd+J on Mac) shows and hides the assistant; Ctrl+K (Cmd+K) the command palette
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (!(event.metaKey || event.ctrlKey) || event.altKey || event.shiftKey) return
      const key = event.key.toLowerCase()
      if (key === ASSISTANT_SHORTCUT_KEY) {
        if (!canUseAssistant) return
        event.preventDefault()
        setAssistantOpen((open) => !open)
      } else if (key === COMMAND_PALETTE_KEY) {
        event.preventDefault()
        setPaletteOpen((open) => !open)
      }
    }
    window.addEventListener("keydown", onKeyDown)
    return () => window.removeEventListener("keydown", onKeyDown)
  }, [canUseAssistant])

  return (
    <SidebarProvider
      open={assistantOpen}
      onOpenChange={setAssistantOpen}
      cookieName={null}
      shortcut={null}
      style={{ "--sidebar-width": ASSISTANT_WIDTH } as React.CSSProperties}
    >
      <SidebarProvider className="min-w-0 flex-1">
        <AppSidebar onOpenPalette={() => setPaletteOpen(true)} />
        <SidebarInset>
          <header className="flex h-16 shrink-0 items-center justify-between gap-2 transition-[width,height] ease-linear group-has-data-[collapsible=icon]/sidebar-wrapper:h-12">
            <div className="flex min-w-0 items-center gap-2 px-4">
              <NavigationToggle />
              <Separator orientation="vertical" className="mr-1 h-4 data-vertical:self-center" />
              <AppBreadcrumb />
            </div>
            {canUseAssistant && (
              <div className="flex items-center px-4">
                <AssistantTrigger
                  open={assistantOpen}
                  onToggle={() => setAssistantOpen((open) => !open)}
                />
              </div>
            )}
          </header>
          <Outlet />
        </SidebarInset>
      </SidebarProvider>
      {canUseAssistant && <AssistantSidebar />}
      <CommandPalette
        open={paletteOpen}
        onOpenChange={setPaletteOpen}
        onOpenAssistant={canUseAssistant ? () => setAssistantOpen(true) : undefined}
      />
    </SidebarProvider>
  )
}
