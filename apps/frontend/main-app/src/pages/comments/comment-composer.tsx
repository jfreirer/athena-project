import { useState, type KeyboardEvent } from "react"
import { PaperPlaneRightIcon } from "@phosphor-icons/react"

import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { getErrorMessage } from "@/lib/http/error-message"
import { cn } from "@/lib/utils"

const MAX_LENGTH = 10_000
const isMac = typeof navigator !== "undefined" && /Mac|iPhone|iPad/.test(navigator.platform)
const SUBMIT_SHORTCUT = isMac ? "⌘ + Enter" : "Ctrl + Enter"

interface CommentComposerProps {
  /** Saves the text; resolves when saved (the composer clears itself). */
  onSubmit: (body: string) => Promise<unknown>
  pending: boolean
  error?: unknown
  placeholder?: string
  initialValue?: string
  submitLabel?: string
  /** Shows a "Cancelar" button (when editing). */
  onCancel?: () => void
  autoFocus?: boolean
  className?: string
}

/** Text box to write a comment: grows with the text, ⌘/Ctrl + Enter sends, Esc cancels. */
export function CommentComposer({
  onSubmit,
  pending,
  error,
  placeholder = "Escribe un comentario…",
  initialValue = "",
  submitLabel = "Comentar",
  onCancel,
  autoFocus,
  className,
}: CommentComposerProps) {
  const [text, setText] = useState(initialValue)
  const body = text.trim()

  const submit = () => {
    if (!body || pending) return
    void onSubmit(body).then(() => setText(""), () => undefined)
  }

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
      event.preventDefault()
      submit()
    } else if (event.key === "Escape" && onCancel) {
      event.preventDefault()
      onCancel()
    }
  }

  return (
    <div className={cn("flex flex-col gap-2", className)}>
      <Textarea
        value={text}
        onChange={(event) => setText(event.target.value)}
        onKeyDown={onKeyDown}
        placeholder={placeholder}
        aria-label={placeholder}
        maxLength={MAX_LENGTH}
        autoFocus={autoFocus}
        className="min-h-20 text-sm"
      />
      {!!error && <p className="text-xs text-destructive">{getErrorMessage(error)}</p>}
      <div className="flex items-center justify-end gap-2">
        <span className="mr-auto text-xs text-muted-foreground">{SUBMIT_SHORTCUT} para enviar</span>
        {onCancel && (
          <Button type="button" variant="ghost" size="sm" onClick={onCancel}>
            Cancelar
          </Button>
        )}
        <Button type="button" size="sm" disabled={!body || pending} onClick={submit}>
          {pending ? <Spinner data-icon="inline-start" /> : <PaperPlaneRightIcon data-icon="inline-start" />}
          {submitLabel}
        </Button>
      </div>
    </div>
  )
}
