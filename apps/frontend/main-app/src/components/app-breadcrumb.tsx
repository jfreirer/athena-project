import { Fragment, type ComponentType } from "react"
import { Link, isMatch, useMatches } from "@tanstack/react-router"

import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb"

/**
 * Builds the breadcrumb trail from the active routes that declare
 * `staticData: { breadcrumb: "..." }` (or a component, for dynamic labels).
 */
export function AppBreadcrumb() {
  const crumbs = useMatches({
    select: (matches) =>
      matches
        .filter((match) => isMatch(match, "staticData.breadcrumb"))
        .map((match) => ({
          id: match.id,
          label: match.staticData.breadcrumb!,
          href: match.pathname,
        })),
  })

  if (!crumbs.length) return null

  return (
    <Breadcrumb>
      <BreadcrumbList>
        {crumbs.map((crumb, index) => {
          const isLast = index === crumbs.length - 1
          return (
            <Fragment key={crumb.id}>
              {index > 0 && <BreadcrumbSeparator className="hidden md:block" />}
              <BreadcrumbItem className={isLast ? undefined : "hidden md:block"}>
                {isLast ? (
                  <BreadcrumbPage>
                    <CrumbLabel label={crumb.label} />
                  </BreadcrumbPage>
                ) : (
                  <BreadcrumbLink render={<Link to={crumb.href} />}>
                    <CrumbLabel label={crumb.label} />
                  </BreadcrumbLink>
                )}
              </BreadcrumbItem>
            </Fragment>
          )
        })}
      </BreadcrumbList>
    </Breadcrumb>
  )
}

function CrumbLabel({ label: Label }: { label: string | ComponentType }) {
  return typeof Label === "string" ? Label : <Label />
}
