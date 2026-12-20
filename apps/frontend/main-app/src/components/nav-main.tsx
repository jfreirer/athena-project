import { cloneElement, isValidElement } from "react"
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

/** Entries of the menu: a bit bigger than the base size of the sidebar (text and icon). */
const ITEM = "h-9 gap-3 text-[15px] [&_svg]:size-5"
const SUB_ITEM = "text-sm"

export interface NavSubItem {
  title: string
  /** Omit it while the page doesn't exist yet: the entry is shown disabled. */
  to?: RoutePath
  /** Hide the entry unless the user has this permission. */
  permission?: Permission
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
}

/** The active icon is filled and the rest stay in the regular weight. */
function withIconWeight(icon: React.ReactNode, active: boolean) {
  return isValidElement<{ weight?: string }>(icon)
    ? cloneElement(icon, { weight: active ? "fill" : "regular" })
    : icon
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
  // Nested pages (e.g. a project detail) keep their section highlighted
  const isItemActive = (item: NavItem) => isActive(item.to, item.to !== "/")

  return (
    <SidebarGroup className={className}>
      <SidebarGroupLabel className="text-[10px] font-medium tracking-[0.1em] text-sidebar-foreground/55 uppercase">
        {label}
      </SidebarGroupLabel>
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
                render={<SidebarMenuButton tooltip={item.title} className={ITEM} />}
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
                          className={`${SUB_ITEM} rounded-md data-active:bg-transparent data-active:font-medium data-active:text-sidebar-primary`}
                          render={<Link to={subItem.to} />}
                        >
                          <span>{subItem.title}</span>
                        </SidebarMenuSubButton>
                      ) : (
                        <SidebarMenuSubButton aria-disabled="true" className={SUB_ITEM}>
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
                tooltip={item.title}
                isActive={isItemActive(item)}
                className={`${ITEM} rounded-lg before:absolute before:inset-y-2 before:left-0 before:w-[3px] before:rounded-full before:bg-sidebar-primary before:opacity-0 data-active:bg-transparent data-active:text-sidebar-primary data-active:before:opacity-100`}
                render={<Link to={item.to} />}
              >
                {withIconWeight(item.icon, isItemActive(item))}
                <span>{item.title}</span>
              </SidebarMenuButton>
            </SidebarMenuItem>
          ) : (
            // The disabled button ignores pointer events, so the hint lives on the <li>.
            <SidebarMenuItem key={item.title} title={`${item.title} · ${COMING_SOON}`}>
              <SidebarMenuButton disabled className={ITEM}>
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
