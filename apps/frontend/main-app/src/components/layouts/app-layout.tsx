import { useEffect, useState } from "react"
import { Outlet } from "@tanstack/react-router"

import { AppBreadcrumb } from "@/components/app-breadcrumb"
import {
  COMMAND_PALETTE_KEY,
  CommandPalette,
  CommandPaletteTrigger,
} from "@/components/command-palette"
import { AppSidebar } from "@/components/app-sidebar"
import {
  ASSISTANT_SHORTCUT_KEY,
  AssistantSidebar,
  AssistantTrigger,
} from "@/components/assistant-sidebar"
import { Separator } from "@/components/ui/separator"
import { UserMenu } from "@/components/user-menu"
import { useGoToShortcuts } from "@/hooks/use-go-to-shortcuts"
import { usePermissions } from "@/hooks/use-permissions"
import { OrganizationSwitcher } from "@/components/organization-switcher"
import {
  SidebarInset,
  SidebarProvider,
} from "@/components/ui/sidebar"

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
  useGoToShortcuts()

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
        <AppSidebar />
        <SidebarInset>
          <header className="@container/header flex h-16 shrink-0 items-center justify-between gap-2 transition-[width,height] ease-linear group-has-data-[collapsible=icon]/sidebar-wrapper:h-12">
            <div className="flex min-w-0 items-center gap-2 px-4">
              <AppBreadcrumb />
            </div>
            <div className="flex items-center gap-1.5 px-4">
              <CommandPaletteTrigger onOpen={() => setPaletteOpen(true)} />
              <Separator orientation="vertical" className="mx-1.5 h-6 data-vertical:self-center" />
              <OrganizationSwitcher />
              <UserMenu />
              {canUseAssistant && (
                <>
                  {/* Optical spacing: the user's badge sticks out 4px to its right and the halo has
                      its own 4px margin, so the margins differ to leave 12px on both sides */}
                  <Separator orientation="vertical" className="ml-2.5 mr-0.5 h-6 data-vertical:self-center" />
                  <AssistantTrigger
                    open={assistantOpen}
                    onToggle={() => setAssistantOpen((open) => !open)}
                  />
                </>
              )}
            </div>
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
