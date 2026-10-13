import { Link, useMatchRoute, type LinkOptions } from "@tanstack/react-router"
import { ChevronRightIcon } from "lucide-react"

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

type RoutePath = NonNullable<LinkOptions["to"]>

const COMING_SOON = "Próximamente"

export interface NavSubItem {
  title: string
  /** Omit it while the page doesn't exist yet: the entry is shown disabled. */
  to?: RoutePath
}

export interface NavItem {
  title: string
  /** Omit it while the page doesn't exist yet: the entry is shown disabled. */
  to?: RoutePath
  icon?: React.ReactNode
  /** When present, the item renders as a collapsible group of sub-links. */
  items?: NavSubItem[]
}

export function NavMain({ label, items }: { label: string; items: NavItem[] }) {
  const matchRoute = useMatchRoute()
  const isActive = (to: RoutePath | undefined, fuzzy = false) =>
    !!to && !!matchRoute({ to, fuzzy })

  return (
    <SidebarGroup>
      <SidebarGroupLabel>{label}</SidebarGroupLabel>
      <SidebarMenu>
        {items.map((item) =>
          item.items?.length ? (
            <Collapsible
              key={item.title}
              defaultOpen={isActive(item.to, true)}
              className="group/collapsible"
              render={<SidebarMenuItem />}
            >
              <CollapsibleTrigger
                render={<SidebarMenuButton tooltip={item.title} />}
              >
                {item.icon}
                <span>{item.title}</span>
                <ChevronRightIcon className="ml-auto transition-transform duration-200 group-data-open/collapsible:rotate-90" />
              </CollapsibleTrigger>
              <CollapsibleContent>
                <SidebarMenuSub>
                  {item.items.map((subItem) => (
                    <SidebarMenuSubItem
                      key={subItem.title}
                      title={subItem.to ? undefined : `${subItem.title} · ${COMING_SOON}`}
                    >
                      {subItem.to ? (
                        <SidebarMenuSubButton
                          isActive={isActive(subItem.to)}
                          render={<Link to={subItem.to} />}
                        >
                          <span>{subItem.title}</span>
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
            <SidebarMenuItem key={item.title}>
              <SidebarMenuButton
                tooltip={item.title}
                isActive={isActive(item.to)}
                render={<Link to={item.to} />}
              >
                {item.icon}
                <span>{item.title}</span>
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
