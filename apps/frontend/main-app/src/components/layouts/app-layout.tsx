import { useEffect, useState } from "react"
import { Outlet } from "@tanstack/react-router"

import { AppBreadcrumb } from "@/components/app-breadcrumb"
import { AppSidebar } from "@/components/app-sidebar"
import {
  ASSISTANT_SHORTCUT_KEY,
  AssistantSidebar,
  AssistantTrigger,
} from "@/components/assistant-sidebar"
import { UserMenu } from "@/components/user-menu"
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

  // Ctrl+J (Cmd+J on Mac) shows and hides the assistant
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (
        event.key.toLowerCase() === ASSISTANT_SHORTCUT_KEY &&
        (event.metaKey || event.ctrlKey) &&
        !event.altKey &&
        !event.shiftKey
      ) {
        event.preventDefault()
        setAssistantOpen((open) => !open)
      }
    }
    window.addEventListener("keydown", onKeyDown)
    return () => window.removeEventListener("keydown", onKeyDown)
  }, [])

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
          <header className="flex h-16 shrink-0 items-center justify-between gap-2 transition-[width,height] ease-linear group-has-data-[collapsible=icon]/sidebar-wrapper:h-12">
            <div className="flex items-center gap-2 px-4">
              <AppBreadcrumb />
            </div>
            <div className="flex items-center gap-1.5 px-4">
              <OrganizationSwitcher />
              <UserMenu />
              <AssistantTrigger
                open={assistantOpen}
                onToggle={() => setAssistantOpen((open) => !open)}
              />
            </div>
          </header>
          <Outlet />
        </SidebarInset>
      </SidebarProvider>
      <AssistantSidebar />
    </SidebarProvider>
  )
}
