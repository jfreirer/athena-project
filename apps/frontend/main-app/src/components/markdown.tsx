import type { ComponentProps } from "react"
import ReactMarkdown, { type Components } from "react-markdown"
import remarkGfm from "remark-gfm"

import { cn } from "@/lib/utils"

/**
 * Elements styled to the app (there is no typography plugin). Raw HTML in the text is not
 * rendered: `react-markdown` escapes it, so model output can't inject markup.
 */
const components: Components = {
  p: ({ className, ...props }) => <p className={cn("leading-relaxed", className)} {...props} />,
  h1: ({ className, ...props }) => (
    <h1 className={cn("text-base font-semibold", className)} {...props} />
  ),
  h2: ({ className, ...props }) => (
    <h2 className={cn("text-sm font-semibold", className)} {...props} />
  ),
  h3: ({ className, ...props }) => (
    <h3 className={cn("text-sm font-medium", className)} {...props} />
  ),
  h4: ({ className, ...props }) => (
    <h4 className={cn("text-xs font-semibold", className)} {...props} />
  ),
  ul: ({ className, ...props }) => (
    <ul className={cn("list-disc space-y-1 pl-5", className)} {...props} />
  ),
  ol: ({ className, ...props }) => (
    <ol className={cn("list-decimal space-y-1 pl-5", className)} {...props} />
  ),
  li: ({ className, ...props }) => <li className={cn("pl-0.5", className)} {...props} />,
  a: ({ className, ...props }) => (
    <a
      className={cn("text-primary underline underline-offset-2 hover:opacity-80", className)}
      target="_blank"
      rel="noopener noreferrer"
      {...props}
    />
  ),
  blockquote: ({ className, ...props }) => (
    <blockquote
      className={cn("border-l-2 pl-3 text-muted-foreground italic", className)}
      {...props}
    />
  ),
  hr: ({ className, ...props }) => <hr className={cn("border-border", className)} {...props} />,
  // Block code is `<pre><code>`: only inline code gets the pill style (see `pre`).
  code: ({ className, ...props }) => (
    <code
      className={cn(
        "rounded bg-muted px-1 py-0.5 font-mono text-[0.85em] [pre_&]:bg-transparent [pre_&]:p-0",
        className,
      )}
      {...props}
    />
  ),
  pre: ({ className, ...props }) => (
    <pre
      className={cn(
        "overflow-x-auto rounded-md border bg-muted/50 p-3 font-mono text-xs leading-relaxed",
        className,
      )}
      {...props}
    />
  ),
  table: ({ className, ...props }) => (
    <div className="overflow-x-auto">
      <table className={cn("w-full border-collapse text-left text-xs", className)} {...props} />
    </div>
  ),
  th: ({ className, ...props }) => (
    <th className={cn("border-b px-2 py-1.5 font-medium", className)} {...props} />
  ),
  td: ({ className, ...props }) => (
    <td className={cn("border-b px-2 py-1.5 align-top", className)} {...props} />
  ),
}

/** Renders Markdown (GitHub flavour: tables, task lists, strikethrough) with the app's styles. */
export function Markdown({
  children,
  className,
  ...props
}: { children: string } & Omit<ComponentProps<"div">, "children">) {
  return (
    <div className={cn("flex min-w-0 flex-col gap-3 wrap-break-word", className)} {...props}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {children}
      </ReactMarkdown>
    </div>
  )
}
