import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react"
import {
  ArrowClockwiseIcon,
  ArrowsClockwiseIcon,
  ArrowUpIcon,
  CaretDownIcon,
  CaretRightIcon,
} from "@phosphor-icons/react"

import { SourceRef } from "@/components/assistant-source-ref"
import { Markdown } from "@/components/markdown"
import { Badge } from "@/components/ui/badge"
import { Bubble, BubbleContent } from "@/components/ui/bubble"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupTextarea,
} from "@/components/ui/input-group"
import { Message, MessageContent, MessageFooter } from "@/components/ui/message"
import {
  MessageScroller,
  MessageScrollerButton,
  MessageScrollerContent,
  MessageScrollerItem,
  MessageScrollerProvider,
  MessageScrollerViewport,
} from "@/components/ui/message-scroller"
import { Sidebar, useSidebar } from "@/components/ui/sidebar"
import { Spinner } from "@/components/ui/spinner"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { useQueryAssistant } from "@/hooks/queries/assistant/use-assistant"
import { useProjects } from "@/hooks/queries/projects/use-projects"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { getAssistantErrorMessage } from "@/services/assistant/assistant.service"
import type { AssistantSource } from "@/services/assistant/assistant.types"

const LOGO_SRC = "/halo_logo_v5.svg"

interface ChatMessage {
  id: string
  role: "user" | "assistant"
  content: string
  sources: AssistantSource[]
}

const ALL_PROJECTS = "all"

/**
 * Project the question is limited to, as a menu next to the send button. "Todos los
 * proyectos" (the default) searches everything the person can see. It is mounted the first time
 * the assistant is shown, so the projects are not loaded with every page.
 */
function ProjectSelector({
  projectId,
  disabled,
  onChange,
}: {
  projectId: string | null
  disabled: boolean
  onChange: (projectId: string | null) => void
}) {
  const projects = useProjects({ page: 1, pageSize: 100, sort: "name", order: "asc" })
  const items = projects.data?.items ?? []
  const current = items.find((project) => project.id === projectId)
  const label = projectId ? (current?.key ?? "Proyecto") : "Todos los proyectos"

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        render={
          <InputGroupButton
            size="sm"
            variant="outline"
            disabled={disabled}
            aria-label={`Proyecto de búsqueda: ${current ? `${current.key} · ${current.name}` : "todos los proyectos"}`}
            className="min-w-0"
          />
        }
      >
        <span className="truncate">{label}</span>
        <CaretDownIcon />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" side="top" className="max-h-72 w-64 overflow-y-auto">
        <DropdownMenuRadioGroup
          value={projectId ?? ALL_PROJECTS}
          onValueChange={(value) => onChange(value === ALL_PROJECTS ? null : value)}
        >
          <DropdownMenuGroup>
            <DropdownMenuLabel>Limitar a un proyecto</DropdownMenuLabel>
            <DropdownMenuRadioItem value={ALL_PROJECTS} closeOnClick>
              Todos los proyectos
            </DropdownMenuRadioItem>
          </DropdownMenuGroup>
          {(items.length > 0 || projects.isPending) && <DropdownMenuSeparator />}
          <DropdownMenuGroup>
            {projects.isPending && (
              <DropdownMenuLabel className="font-normal">Cargando proyectos…</DropdownMenuLabel>
            )}
            {items.map((project) => (
              <DropdownMenuRadioItem key={project.id} value={project.id} closeOnClick>
                <span className="truncate">
                  {project.key} · {project.name}
                </span>
              </DropdownMenuRadioItem>
            ))}
          </DropdownMenuGroup>
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

/** Key that toggles the assistant together with Ctrl (Cmd on Mac). */
export const ASSISTANT_SHORTCUT_KEY = "j"

const isMac = () => /Mac|iPhone|iPad/.test(navigator.platform)

/** Button of the header that shows and hides the assistant (the logo). */
export function AssistantTrigger({ open, onToggle }: { open: boolean; onToggle: () => void }) {
  const label = open ? "Cerrar Athena Assistant" : "Abrir Athena Assistant"
  const shortcut = isMac() ? "⌘J" : "Ctrl+J"
  return (
    <Tooltip>
      <TooltipTrigger
        render={
          <button
            type="button"
            onClick={onToggle}
            aria-expanded={open}
            aria-keyshortcuts={isMac() ? "Meta+J" : "Control+J"}
            aria-label={`${label} (${shortcut})`}
            className="relative ml-1 flex size-10 shrink-0 items-center justify-center rounded-full border-[1.5px] border-border bg-primary outline-none focus-visible:ring-2 focus-visible:ring-ring/50"
          />
        }
      >
        <img
          src={LOGO_SRC}
          alt=""
          className="size-full rounded-full object-contain select-none"
          draggable={false}
        />
        {/* Only while it is open: clicking again folds it away, to the right */}
        {open && (
          <span
            aria-hidden
            className="absolute -right-1 -bottom-1 flex size-4 items-center justify-center rounded-full border border-ai bg-background text-foreground"
          >
            <CaretRightIcon weight="bold" className="size-2.5" />
          </span>
        )}
      </TooltipTrigger>
      <TooltipContent side="bottom">
        <p>
          {label} <kbd className="ml-1 rounded border px-1 font-mono text-[0.7rem]">{shortcut}</kbd>
        </p>
      </TooltipContent>
    </Tooltip>
  )
}

/**
 * The assistant: a collapsible sidebar on the right, toggled from the logo in the header.
 * Questions are one-off: the conversation lives only in this component (it is sent as
 * history with each question) and nothing is stored on the server. It must be rendered inside
 * the `SidebarProvider` of the assistant, not inside the one of the navigation sidebar.
 */
export function AssistantSidebar() {
  const organizationId = useActiveOrganizationId()
  const queryAssistant = useQueryAssistant()
  const { open, openMobile, isMobile, setOpenMobile } = useSidebar()
  const visible = isMobile ? openMobile : open

  // The projects load the first time the assistant is shown, not with every page
  const [everShown, setEverShown] = useState(visible)
  if (visible && !everShown) setEverShown(true)

  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [draft, setDraft] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)
  const [scopeProjectId, setScopeProjectId] = useState<string | null>(null)
  // Bumped on every reset so an answer that arrives afterwards is discarded.
  const epoch = useRef(0)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  function focusInput() {
    // preventScroll: the bar slides in from outside the viewport
    textareaRef.current?.focus({ preventScroll: true })
  }

  // The cursor goes to the message box as soon as the assistant is shown. The small delay lets
  // the slide-in (and the mobile sheet, which manages focus itself) settle first.
  useEffect(() => {
    if (!visible) return
    const timer = window.setTimeout(focusInput, 100)
    return () => window.clearTimeout(timer)
  }, [visible])

  const lastAssistantId = messages.findLast((message) => message.role === "assistant")?.id
  const lastIsAssistant = messages.at(-1)?.role === "assistant"

  function resetConversation() {
    epoch.current += 1
    setMessages([])
    setDraft("")
    setError(null)
    setPending(false)
  }

  function restartConversation() {
    resetConversation()
    focusInput()
  }

  // Conversations and projects belong to one organization.
  useEffect(() => {
    resetConversation()
    setScopeProjectId(null)
  }, [organizationId])

  /** Asks `query` given the turns before it; resolves to the answer, or `null` on failure. */
  async function ask(query: string, history: ChatMessage[]) {
    const current = epoch.current
    setError(null)
    setPending(true)
    try {
      const response = await queryAssistant.mutateAsync({
        query,
        projectId: scopeProjectId,
        history: history.map(({ role, content }) => ({ role, content })),
      })
      if (current !== epoch.current) return null
      return {
        id: `assistant-${Date.now()}`,
        role: "assistant",
        content: response.content,
        sources: response.sources,
      } satisfies ChatMessage
    } catch (caught) {
      if (current === epoch.current) setError(getAssistantErrorMessage(caught))
      return null
    } finally {
      if (current === epoch.current) setPending(false)
    }
  }

  async function send() {
    const query = draft.trim()
    if (!query || pending) return

    const history = messages
    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: query,
      sources: [],
    }
    const current = epoch.current
    setMessages([...history, userMessage])
    setDraft("")

    const answer = await ask(query, history)
    if (current !== epoch.current) return
    if (answer) {
      setMessages((all) => [...all, answer])
    } else {
      // Give the text back so the person can retry.
      setMessages(history)
      setDraft(query)
    }
  }

  /** Asks the last question again and replaces the last answer. */
  async function regenerate() {
    if (pending || !lastIsAssistant) return
    const lastQuestionIndex = messages.findLastIndex((message) => message.role === "user")
    if (lastQuestionIndex < 0) return

    const current = epoch.current
    const answer = await ask(
      messages[lastQuestionIndex].content,
      messages.slice(0, lastQuestionIndex),
    )
    if (answer && current === epoch.current) {
      setMessages((all) => [...all.slice(0, lastQuestionIndex + 1), answer])
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    void send()
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      void send()
    }
  }

  return (
    <Sidebar
      side="right"
      variant="inset"
      collapsible="offcanvas"
      // Hidden, it must not be reachable with the keyboard
      {...(!isMobile && !open ? { inert: true } : {})}
    >
      <>
        {messages.length === 0 && !pending ? (
          // Without a thread the empty state takes the whole space; the scroller mounts fresh
          // (no leftover scroll position) once there are messages again.
          <Empty className="flex-1 border-0">
            <EmptyHeader>
              <EmptyMedia>
                <img
                  src={LOGO_SRC}
                  alt=""
                  className="size-44 rounded-full border-[3px] border-border bg-primary object-contain"
                  draggable={false}
                />
              </EmptyMedia>
              <EmptyTitle>¿En qué puedo ayudarte?</EmptyTitle>
              <EmptyDescription>Escribe tu pregunta y pulsa Enter para enviarla.</EmptyDescription>
            </EmptyHeader>
          </Empty>
        ) : (
          <MessageScrollerProvider autoScroll>
            <MessageScroller className="flex-1">
              <MessageScrollerViewport>
                <MessageScrollerContent className="p-4">
                  {messages.map((message) => (
                    <MessageScrollerItem
                      key={message.id}
                      messageId={message.id}
                      scrollAnchor={message.role === "user"}
                    >
                      {message.role === "user" ? (
                        <Message align="end">
                          <MessageContent>
                            <Bubble align="end" variant="default">
                              <BubbleContent className="whitespace-pre-wrap">
                                {message.content}
                              </BubbleContent>
                            </Bubble>
                          </MessageContent>
                        </Message>
                      ) : (
                        <Message>
                          <MessageContent>
                            <Bubble variant="ghost">
                              <BubbleContent>
                                <Markdown>{message.content}</Markdown>
                              </BubbleContent>
                            </Bubble>
                            {(message.sources.length > 0 || message.id === lastAssistantId) && (
                              <MessageFooter className="flex-wrap gap-1.5 px-0">
                                {message.sources.map((source, index) => (
                                  <Badge key={index} variant="outline" className="h-5">
                                    <SourceRef
                                      source={source}
                                      onNavigate={() => {
                                        // Side by side you keep chatting while you navigate; the
                                        // mobile sheet covers the page, so it closes
                                        if (isMobile) setOpenMobile(false)
                                      }}
                                    />
                                  </Badge>
                                ))}
                                {message.id === lastAssistantId && (
                                  <Tooltip>
                                    <TooltipTrigger
                                      render={
                                        <Button
                                          variant="ghost"
                                          size="icon-xs"
                                          aria-label="Regenerar respuesta"
                                          onClick={() => void regenerate()}
                                          disabled={pending}
                                        />
                                      }
                                    >
                                      <ArrowsClockwiseIcon />
                                    </TooltipTrigger>
                                    <TooltipContent side="bottom">
                                      <p>Regenerar respuesta</p>
                                    </TooltipContent>
                                  </Tooltip>
                                )}
                              </MessageFooter>
                            )}
                          </MessageContent>
                        </Message>
                      )}
                    </MessageScrollerItem>
                  ))}
                  {pending && (
                    <MessageScrollerItem messageId="pending">
                      <Message>
                        <MessageContent>
                          <Bubble variant="ghost">
                            <BubbleContent className="flex items-center gap-2 text-muted-foreground">
                              <Spinner />
                              Pensando…
                            </BubbleContent>
                          </Bubble>
                        </MessageContent>
                      </Message>
                    </MessageScrollerItem>
                  )}
                </MessageScrollerContent>
              </MessageScrollerViewport>
              <MessageScrollerButton />
            </MessageScroller>
          </MessageScrollerProvider>
        )}

        <form onSubmit={onSubmit} noValidate className="flex flex-col gap-2 p-4">
          {error && (
            <p role="alert" className="text-xs text-destructive">
              {error}
            </p>
          )}
          <InputGroup variant="pill" className="bg-background dark:bg-background has-[[data-slot=input-group-control]:focus-visible]:border-ai has-[[data-slot=input-group-control]:focus-visible]:ring-ai/30">
            <InputGroupTextarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              ref={textareaRef}
              onKeyDown={onKeyDown}
              placeholder="Pregunta sobre tareas, bugs, comentarios, historial y documentos…"
              aria-label="Mensaje para Athena"
              rows={1}
              className="min-h-9 max-h-40"
              maxLength={4000}
            />
            <InputGroupAddon align="block-end">
              <Tooltip>
                <TooltipTrigger
                  render={
                    <InputGroupButton
                      type="button"
                      variant="outline"
                      size="icon-sm"
                      className="rounded-full"
                      aria-label="Reiniciar conversación"
                      onClick={restartConversation}
                      disabled={pending || messages.length === 0}
                    />
                  }
                >
                  <ArrowClockwiseIcon />
                </TooltipTrigger>
                <TooltipContent side="top">
                  <p>Reiniciar conversación</p>
                </TooltipContent>
              </Tooltip>
              <div className="ml-auto flex min-w-0 items-center gap-1.5">
                {everShown && (
                  <ProjectSelector
                    projectId={scopeProjectId}
                    disabled={pending}
                    onChange={setScopeProjectId}
                  />
                )}
                <InputGroupButton
                  type="submit"
                  variant="default"
                  size="icon-sm"
                  className="rounded-full bg-ai text-ai-foreground hover:bg-ai/90"
                  aria-label="Enviar"
                  disabled={pending || !draft.trim()}
                >
                  <ArrowUpIcon />
                </InputGroupButton>
              </div>
            </InputGroupAddon>
          </InputGroup>
        </form>
      </>
    </Sidebar>
  )
}
