import { Link, useMatchRoute, type LinkOptions } from "@tanstack/react-router"
import { CaretRightIcon } from "@phosphor-icons/react"

import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible"
import {
  SidebarGroup,
  SidebarGroupLabel,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarMenuSub,
  SidebarMenuSubButton,
  SidebarMenuSubItem,
} from "@/components/ui/sidebar"
import type { Permission } from "@/lib/permissions"

type RoutePath = NonNullable<LinkOptions["to"]>

const COMING_SOON = "Próximamente"

/** The "G + key" shortcut of an entry, shown at its end while the entry is hovered or focused. */
function ShortcutHint({ shortcut }: { shortcut?: string }) {
  if (!shortcut) return null
  return (
    <kbd className="ml-auto font-mono text-[0.6875rem] text-muted-foreground opacity-0 transition-opacity group-hover/nav-entry:opacity-100 group-focus-within/nav-entry:opacity-100 group-data-[collapsible=icon]:hidden">
      G {shortcut.toUpperCase()}
    </kbd>
  )
}

export interface NavSubItem {
  title: string
  /** Omit it while the page doesn't exist yet: the entry is shown disabled. */
  to?: RoutePath
  /** Hide the entry unless the user has this permission. */
  permission?: Permission
  /** Key that follows "G" to go there (G then P: projects). */
  shortcut?: string
}

export interface NavItem {
  title: string
  /** Omit it while the page doesn't exist yet: the entry is shown disabled. */
  to?: RoutePath
  icon?: React.ReactNode
  /** When present, the item renders as a collapsible group of sub-links. */
  items?: NavSubItem[]
  /** Group starts expanded even when none of its pages is active. */
  defaultOpen?: boolean
  /** Hide the entry (and its sub-items) unless the user has this permission. */
  permission?: Permission
  /** Key that follows "G" to go there (G then P: projects). */
  shortcut?: string
}

export function NavMain({
  label,
  items,
  className,
}: {
  label: string
  items: NavItem[]
  className?: string
}) {
  const matchRoute = useMatchRoute()
  const isActive = (to: RoutePath | undefined, fuzzy = false) =>
    !!to && !!matchRoute({ to, fuzzy })

  return (
    <SidebarGroup className={className}>
      <SidebarGroupLabel>{label}</SidebarGroupLabel>
      <SidebarMenu>
        {items.map((item) =>
          item.items?.length ? (
            <Collapsible
              key={item.title}
              defaultOpen={
                item.defaultOpen ||
                isActive(item.to, true) || item.items.some((subItem) => isActive(subItem.to, true))
              }
              className="group/collapsible"
              render={<SidebarMenuItem />}
            >
              <CollapsibleTrigger
                render={<SidebarMenuButton tooltip={item.title} />}
              >
                {item.icon}
                <span>{item.title}</span>
                <CaretRightIcon className="ml-auto transition-transform duration-200 group-data-open/collapsible:rotate-90" />
              </CollapsibleTrigger>
              <CollapsibleContent>
                <SidebarMenuSub>
                  {item.items.map((subItem) => (
                    <SidebarMenuSubItem
                      key={subItem.title}
                      className="group/nav-entry"
                      title={subItem.to ? undefined : `${subItem.title} · ${COMING_SOON}`}
                    >
                      {subItem.to ? (
                        <SidebarMenuSubButton
                          isActive={isActive(subItem.to, true)}
                          render={<Link to={subItem.to} />}
                        >
                          <span>{subItem.title}</span>
                          <ShortcutHint shortcut={subItem.shortcut} />
                        </SidebarMenuSubButton>
                      ) : (
                        <SidebarMenuSubButton aria-disabled="true">
                          <span>{subItem.title}</span>
                        </SidebarMenuSubButton>
                      )}
                    </SidebarMenuSubItem>
                  ))}
                </SidebarMenuSub>
              </CollapsibleContent>
            </Collapsible>
          ) : item.to ? (
            <SidebarMenuItem key={item.title} className="group/nav-entry">
              <SidebarMenuButton
                tooltip={
                  item.shortcut
                    ? {
                        children: (
                          <>
                            {item.title}
                            <kbd className="ml-1 rounded border px-1 font-mono text-[0.7rem]">
                              G {item.shortcut.toUpperCase()}
                            </kbd>
                          </>
                        ),
                      }
                    : item.title
                }
                // Nested pages (e.g. a project detail) keep their section highlighted
                isActive={isActive(item.to, item.to !== "/")}
                render={<Link to={item.to} />}
              >
                {item.icon}
                <span>{item.title}</span>
                <ShortcutHint shortcut={item.shortcut} />
              </SidebarMenuButton>
            </SidebarMenuItem>
          ) : (
            // The disabled button ignores pointer events, so the hint lives on the <li>.
            <SidebarMenuItem key={item.title} title={`${item.title} · ${COMING_SOON}`}>
              <SidebarMenuButton disabled>
                {item.icon}
                <span>{item.title}</span>
              </SidebarMenuButton>
            </SidebarMenuItem>
          ),
        )}
      </SidebarMenu>
    </SidebarGroup>
  )
}
