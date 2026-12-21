
"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  Bot,
  FileText,
  Database,
  LogOut,
  Plus,
  Send,
  User as UserIcon,
  MessageSquare,
  Sparkles,
  PanelLeft,
  Globe,
  ChevronDown,
  ChevronRight,
  ShieldCheck,
  X,
  Search,
} from "lucide-react";

import api, {
  ChatResponse,
  User,
  Conversation,
  ConversationDetail,
} from "@/lib/api";

type Message = {
  role: "user" | "assistant";
  content: string;
  response?: ChatResponse;
};

const suggestions = [
  {
    icon: FileText,
    title: "Document analysis",
    description: "Find answers in your documents",
    prompt: "Summarize the key information in my uploaded documents.",
  },
  {
    icon: Database,
    title: "Knowledge search",
    description: "Explore your knowledge base",
    prompt: "What information is available in my knowledge base?",
  },
  {
    icon: Globe,
    title: "Web research",
    description: "Explore information online",
    prompt: "Research the latest developments in artificial intelligence.",
  },
];

export default function HomePage() {
  const router = useRouter();

  const [user, setUser] = useState<User | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConversationId, setActiveConversationId] =
    useState<number | null>(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  // Resizable sidebar state
  const [sidebarWidth, setSidebarWidth] = useState(255);
  const [isResizing, setIsResizing] = useState(false);
  const resizeStartX = useRef(0);
  const resizeStartWidth = useRef(255);

  useEffect(() => {
    const token = localStorage.getItem("access_token");

    if (!token) {
      router.push("/login");
      return;
    }

    api
      .getCurrentUser(token)
      .then((currentUser) => {
        setUser(currentUser);

        api
          .getConversations(token)
          .then(setConversations)
          .catch((error) => {
            console.error("Failed to load conversations:", error);
          });
      })
      .catch(() => {
        localStorage.removeItem("access_token");
        router.push("/login");
      });
  }, [router]);

  // Handle dragging the sidebar resize handle
  useEffect(() => {
    if (!isResizing) return;

    const handlePointerMove = (event: PointerEvent) => {
      const difference = event.clientX - resizeStartX.current;
      const nextWidth = Math.min(
        380,
        Math.max(210, resizeStartWidth.current + difference)
      );

      setSidebarWidth(nextWidth);
    };

    const handlePointerUp = () => {
      setIsResizing(false);
    };

    window.addEventListener("pointermove", handlePointerMove);
    window.addEventListener("pointerup", handlePointerUp);

    document.body.style.cursor = "col-resize";
    document.body.style.userSelect = "none";

    return () => {
      window.removeEventListener("pointermove", handlePointerMove);
      window.removeEventListener("pointerup", handlePointerUp);
      document.body.style.cursor = "";
      document.body.style.userSelect = "";
    };
  }, [isResizing]);

  function handleResizeStart(event: React.PointerEvent<HTMLDivElement>) {
    if (window.innerWidth < 1024 || sidebarCollapsed) return;

    event.preventDefault();
    resizeStartX.current = event.clientX;
    resizeStartWidth.current = sidebarWidth;
    setIsResizing(true);
  }

  async function handleSelectConversation(conversationId: number) {
    const token = localStorage.getItem("access_token");

    if (!token || loading) return;

    try {
      setLoadingHistory(true);

      const conversation: ConversationDetail =
        await api.getConversation(conversationId, token);

      setActiveConversationId(conversation.id);

      setMessages(
        conversation.messages.map((message, index) => {
          const metadata = message.source_metadata;

          const previousUserMessage = conversation.messages
            .slice(0, index)
            .reverse()
            .find((item) => item.role === "user");

          const response: ChatResponse | undefined =
            message.role === "assistant" && metadata
              ? {
                  question: previousUserMessage?.content || "",
                  conversation_id: conversation.id,
                  company_answer: {
                    answer: message.content,
                    sources: metadata.company_sources || [],
                  },
                  combined_answer: {
                    answer: message.content,
                    source_type: "combined",
                    company_sources: metadata.company_sources || [],
                    web_sources: metadata.web_sources || [],
                  },
                }
              : undefined;

          return {
            role: message.role as "user" | "assistant",
            content: message.content,
            response,
          };
        })
      );

      setInput("");
      setSidebarOpen(false);
    } catch (error) {
      console.error("Failed to load conversation:", error);
      alert("Unable to load this conversation. Please try again.");
    } finally {
      setLoadingHistory(false);
    }
  }

  async function handleSend(event: React.FormEvent) {
    event.preventDefault();

    const message = input.trim();

    if (!message || loading) return;

    const token = localStorage.getItem("access_token");

    if (!token) {
      router.push("/login");
      return;
    }

    setInput("");

    setMessages((current) => [
      ...current,
      { role: "user", content: message },
    ]);

    try {
      setLoading(true);

      const response = await api.sendChat(
        {
          message,
          conversation_id: activeConversationId ?? undefined,
          top_k: 5,
          similarity_threshold: 0.55,
        },
        token
      );

      setActiveConversationId(response.conversation_id);

      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: response.combined_answer.answer,
          response,
        },
      ]);

      const updatedConversations = await api.getConversations(token);
      setConversations(updatedConversations);
    } catch (error: unknown) {
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content:
            error instanceof Error
              ? error.message
              : "Something went wrong while processing your question.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleNewChat() {
    if (loading) return;

    setActiveConversationId(null);
    setMessages([]);
    setInput("");
    setSidebarOpen(false);
  }

  function handleLogout() {
    localStorage.removeItem("access_token");
    router.push("/login");
  }

  return (
    <main
      className={`relative flex h-dvh overflow-hidden bg-[#111113] text-[#ededf0] ${
        isResizing ? "cursor-col-resize select-none" : ""
      }`}
    >
      {/* Ambient background */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute -right-32 -top-48 h-[520px] w-[520px] rounded-full bg-purple-600/[0.10] blur-[140px]" />
        <div className="absolute bottom-[-260px] left-[40%] h-[480px] w-[480px] rounded-full bg-violet-500/[0.07] blur-[150px]" />
      </div>

      {/* Mobile overlay */}
      {sidebarOpen && (
        <button
          aria-label="Close sidebar"
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-40 bg-black/70 lg:hidden"
        />
      )}

      {/* Sidebar */}
      <aside
        style={{
          width: sidebarCollapsed ? 76 : sidebarWidth,
          transition: isResizing ? "none" : "width 200ms ease",
        }}
        className={`relative z-50 flex shrink-0 flex-col border-r border-white/[0.07] bg-[#171719] ${
          sidebarCollapsed ? "lg:w-[76px]" : ""
        } fixed inset-y-0 left-0 w-[255px] lg:relative ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
      >
        {/* Brand */}
<div
  className={`relative flex h-[68px] shrink-0 items-center border-b border-white/[0.06] ${
    sidebarCollapsed ? "justify-center px-2" : "justify-between px-4"
  }`}
>
  <div
    className={`flex min-w-0 items-center ${
      sidebarCollapsed ? "justify-center" : "gap-3"
    }`}
  >
    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-violet-400 via-purple-500 to-fuchsia-500 shadow-lg shadow-purple-950/40">
      <Bot className="h-5 w-5 text-white" />
    </div>

    {!sidebarCollapsed && (
      <div className="min-w-0">
        <h1 className="text-sm font-semibold tracking-wide text-white">
          Enterprise AI
        </h1>
        <p className="mt-0.5 text-[10px] text-zinc-500">
          Intelligent Workspace
        </p>
      </div>
    )}
  </div>



  <button
    onClick={() => setSidebarOpen(false)}
    className="rounded-lg p-2 text-zinc-500 hover:bg-white/5 lg:hidden"
    aria-label="Close sidebar"
  >
    <X className="h-4 w-4" />
  </button>
</div>

        {/* New conversation */}
        <div className="shrink-0 px-3 py-4">
          <button
            onClick={handleNewChat}
            disabled={loading}
            title="New conversation"
            className="flex w-full items-center justify-center gap-2 rounded-xl border border-violet-400/40 bg-gradient-to-r from-violet-500/[0.12] to-purple-500/[0.05] px-3 py-2.5 text-xs font-medium text-white transition hover:border-violet-300/70 hover:bg-violet-500/15 disabled:opacity-40"
          >
            <Plus className="h-4 w-4 shrink-0" />
            {!sidebarCollapsed && "New conversation"}
          </button>
        </div>

        {/* Navigation */}
        <div className="shrink-0 px-3">
          {!sidebarCollapsed && (
            <p className="mb-2 px-2 text-[9px] font-semibold uppercase tracking-[0.18em] text-zinc-600">
              Workspace
            </p>
          )}

          <nav className="space-y-1">
            <Link
              href="/"
              title="AI Assistant"
              onClick={() => setSidebarOpen(false)}
              className="flex items-center gap-3 rounded-lg bg-white/[0.07] px-3 py-2.5 text-xs font-medium text-white"
            >
              <MessageSquare className="h-4 w-4 shrink-0 text-violet-300" />
              {!sidebarCollapsed && "AI Assistant"}
            </Link>

            <Link
              href="/documents"
              title="Knowledge Base"
              onClick={() => setSidebarOpen(false)}
              className="flex items-center gap-3 rounded-lg px-3 py-2.5 text-xs text-zinc-400 transition hover:bg-white/[0.05] hover:text-white"
            >
              <Database className="h-4 w-4 shrink-0" />
              {!sidebarCollapsed && "Knowledge Base"}
            </Link>
          </nav>
        </div>

        {/* Conversation history */}
        {!sidebarCollapsed && (
          <div className="mt-7 min-h-0 flex-1 overflow-y-auto px-3">
            <div className="mb-3 flex items-center justify-between px-2">
              <p className="text-[9px] font-semibold uppercase tracking-[0.18em] text-zinc-600">
                Recent conversations
              </p>
              <Search className="h-3.5 w-3.5 text-zinc-600" />
            </div>

            {loadingHistory && (
              <p className="px-2 py-3 text-xs text-zinc-500">
                Loading conversations...
              </p>
            )}

            {!loadingHistory && conversations.length === 0 && (
              <p className="px-2 py-3 text-xs text-zinc-600">
                No conversations yet.
              </p>
            )}

            <div className="space-y-1">
              {conversations.map((conversation) => (
                <button
  key={conversation.id}
  onClick={() => handleSelectConversation(conversation.id)}
  disabled={loading || loadingHistory}
  title={conversation.title}
  style={{ fontSize: "12px" }}
  className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-xs text-zinc-400 transition hover:bg-white/[0.05] hover:text-white ${
    activeConversationId === conversation.id
      ? "bg-white/[0.08] text-white"
      : ""
  } disabled:opacity-40`}
>
  <MessageSquare className="h-4 w-4 shrink-0" />
  <span className="truncate">{conversation.title}</span>
</button>
              ))}
            </div>
          </div>
        )}

        {/* Account */}
<div className="shrink-0 border-t border-white/[0.06] p-3">
  {!sidebarCollapsed && (
    <div className="mb-2 flex items-center gap-3 rounded-xl bg-white/[0.035] px-3 py-3">
      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-violet-400/20 bg-violet-500/10">
        <UserIcon className="h-5 w-5 text-violet-300" />
      </div>

      <div className="min-w-0 flex-1">
        <p className="truncate text-xs font-semibold text-zinc-200">
          {user?.full_name || "Workspace Member"}
        </p>
        <p className="mt-0.5 truncate text-[10px] text-zinc-500">
          {user?.email || ""}
        </p>
      </div>

      <ShieldCheck className="h-[18px] w-[18px] shrink-0 text-emerald-400" />
    </div>
  )}

  <button
    onClick={handleLogout}
    title="Sign out"
    className="flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm text-zinc-500 transition hover:bg-red-500/10 hover:text-red-400"
  >
    <LogOut className="h-[18px] w-[18px] shrink-0" />
    {!sidebarCollapsed && "Sign out"}
  </button>
</div>
        {/* Desktop resize handle */}
        <div
          role="separator"
          aria-label="Resize sidebar"
          aria-orientation="vertical"
          onPointerDown={handleResizeStart}
          className={`absolute right-[-3px] top-0 z-[60] hidden h-full w-[6px] cursor-col-resize touch-none lg:block ${
            sidebarCollapsed
              ? "pointer-events-none"
              : "hover:bg-violet-400/50"
          }`}
        >
          <div
            className={`mx-auto h-full w-px transition-colors ${
              isResizing ? "bg-violet-400" : "bg-transparent"
            }`}
          />
        </div>
      </aside>

      {/* Main content */}
      <section className="relative z-10 flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
        {/* Top bar */}
<header className="relative z-10 flex h-[58px] shrink-0 items-center justify-between bg-[#111113]/75 px-4 backdrop-blur-xl sm:px-7">
<div className="pointer-events-none absolute left-0 right-0 top-[58px] z-[5] h-8 bg-gradient-to-b from-[#111113]/50 via-[#111113]/15 to-transparent" />
  {/* Left: Sidebar toggle + heading */}
  <div className="flex h-full items-center gap-3">

    {/* Mobile sidebar button */}
    <button
      onClick={() => setSidebarOpen(true)}
      className="rounded-lg p-2 text-zinc-400 transition hover:bg-white/[0.06] lg:hidden"
      aria-label="Open sidebar"
    >
      <PanelLeft className="h-4 w-4" />
    </button>

    {/* Desktop sidebar toggle */}
    <button
      onClick={() => setSidebarCollapsed((value) => !value)}
      className="hidden rounded-lg p-2 text-zinc-400 transition hover:bg-white/[0.06] hover:text-white lg:block"
      aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
      title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
    >
      <PanelLeft className="h-4 w-4" />
    </button>

    {/* Heading */}
    <div className="flex flex-col justify-center gap-0.5 py-2">
      <h2 className="text-xs font-medium leading-5 text-zinc-200">
        AI Assistant
      </h2>

      <p className="text-[10px] leading-4 text-zinc-600">
        Your intelligent knowledge companion
      </p>
    </div>
  </div>

  {/* Right: Workspace status */}
  <div className="flex items-center gap-2 rounded-full border border-emerald-400/10 bg-emerald-400/[0.05] px-3 py-1.5">
    <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />

    <span className="text-[9px] font-medium text-emerald-400">
      Workspace active
    </span>
  </div>

</header>
        {/* Chat area */}
        <div className="min-h-0 flex-1 overflow-y-auto">
          {messages.length === 0 ? (
            /* Welcome screen */
            <div className="flex min-h-full flex-col items-center justify-center px-5 py-8">
              <div className="mb-5 flex h-[66px] w-[66px] items-center justify-center rounded-[22px] border border-purple-400/20 bg-gradient-to-br from-violet-500/20 to-fuchsia-500/10 shadow-[0_0_55px_rgba(168,85,247,0.16)]">
                <Bot className="h-9 w-9 text-violet-300" />
              </div>

              <p className="mb-2 text-sm text-zinc-400">
                Welcome to Enterprise AI
              </p>

              <h2 className="text-center text-3xl font-medium tracking-tight text-white sm:text-5xl">
                How can I assist you?
              </h2>

              <p className="mt-4 max-w-lg text-center text-xs leading-6 text-zinc-500 sm:text-sm">
                Bring your documents, knowledge and research together.
                Ask anything and let your intelligent workspace help.
              </p>

              {/* Suggestion cards */}
              <div className="mt-9 grid w-full max-w-[700px] grid-cols-1 gap-3 sm:grid-cols-3">
                {suggestions.map((item) => (
                  <button
                    key={item.title}
                    onClick={() => setInput(item.prompt)}
                    className="group min-h-[116px] rounded-2xl border border-white/[0.08] bg-[#1b1b1e]/80 p-4 text-left transition duration-200 hover:-translate-y-1 hover:border-purple-400/40 hover:bg-[#222126] hover:shadow-[0_8px_35px_rgba(168,85,247,0.08)]"
                  >
                    <div className="mb-4 flex h-9 w-9 items-center justify-center rounded-xl border border-violet-400/15 bg-violet-500/[0.10]">
                      <item.icon className="h-4 w-4 text-violet-300" />
                    </div>

                    <p className="text-xs font-semibold text-zinc-200">
                      {item.title}
                    </p>

                    <p className="mt-1.5 text-[10px] leading-5 text-zinc-500">
                      {item.description}
                    </p>

                    <ChevronRight className="mt-3 h-3.5 w-3.5 text-zinc-600 transition group-hover:translate-x-1 group-hover:text-violet-300" />
                  </button>
                ))}
              </div>
            </div>
          ) : (
            /* Conversation messages */
            <div className="mx-auto w-full max-w-5xl space-y-8 px-4 py-8 sm:px-8">
              {messages.map((message, index) => (
                <div
                  key={index}
                  className={`flex gap-3 sm:gap-4 ${
                    message.role === "user"
                      ? "justify-end"
                      : "justify-start"
                  }`}
                >
                  {message.role === "assistant" && (
                    <div className="mt-1 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-purple-400/20 bg-purple-500/10">
                      <Bot className="h-5 w-5 text-violet-300" />
                    </div>
                  )}

                  <div
                    className={`min-w-0 rounded-2xl px-4 py-4 text-sm leading-7 sm:px-5 ${
                      message.role === "user"
                        ? "max-w-[82%] rounded-tr-sm border border-violet-400/20 bg-violet-600/20 text-white"
                        : "w-full max-w-[92%] border border-white/[0.07] bg-[#1b1b1e]/90 text-zinc-300"
                    }`}
                  >
                    {message.role === "assistant" ? (
                      <div className="prose prose-invert prose-sm max-w-none break-words prose-headings:text-zinc-100 prose-p:leading-7 prose-a:text-violet-300 prose-strong:text-white prose-code:text-violet-200 prose-pre:overflow-x-auto prose-pre:rounded-xl prose-pre:bg-[#111113] prose-blockquote:border-violet-400/40 prose-li:marker:text-violet-400">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {message.content}
                        </ReactMarkdown>
                      </div>
                    ) : (
                      <p className="whitespace-pre-wrap break-words">
                        {message.content}
                      </p>
                    )}

                    {/* Sources */}
                    {message.role === "assistant" && message.response && (
                      <div className="mt-5 space-y-4 border-t border-white/[0.07] pt-4">
                        {/* Document sources */}
                        {message.response.combined_answer.company_sources.length > 0 && (
                          <div>
                            <div className="mb-3 flex items-center gap-2">
                              <FileText className="h-4 w-4 text-violet-300" />
                              <span className="text-xs font-semibold text-zinc-200">
                                Document sources
                              </span>
                              <span className="rounded-full bg-violet-500/10 px-2 py-0.5 text-[10px] text-violet-300">
                                {message.response.combined_answer.company_sources.length}
                              </span>
                            </div>

                            <div className="space-y-2">
                              {message.response.combined_answer.company_sources.map(
                                (source, sourceIndex) => (
                                  <details
                                    key={`${source.document_id}-${source.chunk_id}-${sourceIndex}`}
                                    className="group overflow-hidden rounded-xl border border-white/[0.07] bg-[#151518] transition hover:border-violet-400/25"
                                  >
                                    <summary className="flex cursor-pointer list-none items-center gap-3 px-3 py-3">
                                      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-violet-500/10">
                                        <FileText className="h-4 w-4 text-violet-300" />
                                      </div>

                                      <div className="min-w-0 flex-1">
                                        <p className="truncate text-xs font-medium text-zinc-200">
                                          {source.document_name}
                                        </p>
                                        <p className="mt-1 text-[10px] text-zinc-500">
                                          Chunk {source.chunk_index}
                                          {" · "}
                                          Similarity {(source.similarity * 100).toFixed(1)}%
                                        </p>
                                      </div>

                                      <ChevronDown className="h-4 w-4 shrink-0 text-zinc-500 transition group-open:rotate-180" />
                                    </summary>

                                    <div className="border-t border-white/[0.06] px-4 py-3">
                                      <p className="whitespace-pre-wrap text-xs leading-6 text-zinc-400">
                                        {source.content || "No source excerpt available."}
                                      </p>
                                    </div>
                                  </details>
                                )
                              )}
                            </div>
                          </div>
                        )}

                        {/* Web sources */}
                        {message.response.combined_answer.web_sources.length > 0 && (
                          <div>
                            <div className="mb-3 flex items-center gap-2">
                              <Globe className="h-4 w-4 text-emerald-400" />
                              <span className="text-xs font-semibold text-zinc-200">
                                Web sources
                              </span>
                              <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-[10px] text-emerald-400">
                                {message.response.combined_answer.web_sources.length}
                              </span>
                            </div>

                            <div className="space-y-2">
                              {message.response.combined_answer.web_sources.map(
                                (source, sourceIndex) => (
                                  <a
                                    key={`${source.url}-${sourceIndex}`}
                                    href={source.url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="flex items-center gap-3 rounded-xl border border-white/[0.07] bg-[#151518] px-3 py-3 transition hover:border-emerald-400/25 hover:bg-[#1d1d20]"
                                  >
                                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-emerald-500/10">
                                      <Globe className="h-4 w-4 text-emerald-400" />
                                    </div>

                                    <span className="min-w-0 flex-1 truncate text-xs text-zinc-300">
                                      {source.title}
                                    </span>

                                    <ChevronRight className="h-4 w-4 shrink-0 text-zinc-600" />
                                  </a>
                                )
                              )}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  {message.role === "user" && (
                    <div className="mt-1 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-white/10 bg-white/[0.06]">
                      <UserIcon className="h-4 w-4 text-zinc-300" />
                    </div>
                  )}
                </div>
              ))}

              {loading && (
                <div className="flex items-start gap-3">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-purple-400/20 bg-purple-500/10">
                    <Bot className="h-5 w-5 animate-pulse text-violet-300" />
                  </div>

                  <div className="rounded-2xl border border-white/[0.07] bg-[#1b1b1e] px-5 py-4">
                    <div className="flex items-center gap-2">
                      <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-violet-400" />
                      <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-violet-400 [animation-delay:150ms]" />
                      <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-violet-400 [animation-delay:300ms]" />
                      <span className="ml-2 text-xs text-zinc-500">
                        Thinking...
                      </span>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>


{/* Floating ChatGPT-inspired composer */}
<div className="relative z-20 shrink-0 bg-transparent px-4 pb-5 pt-3 sm:px-8 sm:pb-6">
  <form onSubmit={handleSend} className="mx-auto w-full max-w-[760px]">

    {/* Floating composer box */}
    <div className="rounded-2xl border border-white/[0.14] bg-[#1c1c20]/95 px-3 py-2 shadow-[0_8px_35px_rgba(0,0,0,0.35)] backdrop-blur-xl transition-all duration-200 hover:border-violet-400/60 hover:shadow-[0_0_22px_rgba(139,92,246,0.14)] focus-within:border-violet-400/70 focus-within:shadow-[0_0_24px_rgba(139,92,246,0.16)]">

      {/* Input row */}
      <div className="flex min-h-[32px] items-center gap-2.5">
        <Sparkles className="h-4 w-4 shrink-0 text-violet-300" />

        <input
          type="text"
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Ask your workspace anything..."
          disabled={loading || loadingHistory}
          aria-label="Message"
          className="h-8 min-w-0 flex-1 appearance-none border-0 bg-transparent py-1 text-sm text-zinc-100 outline-none ring-0 shadow-none focus:outline-none focus:ring-0 placeholder:text-zinc-500 disabled:opacity-50"
        />

        <button
          type="submit"
          disabled={loading || loadingHistory || !input.trim()}
          aria-label="Send message"
          className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#29292e] text-zinc-300 transition hover:bg-violet-600 hover:text-white disabled:cursor-not-allowed disabled:opacity-30"
        >
          <Send className="h-4 w-4" />
        </button>
      </div>

      {/* Bottom toolbar */}
      <div className="mt-1 flex items-center justify-between">
        <div className="flex items-center gap-0.5">
          <button
            type="button"
            title="Knowledge Base"
            onClick={() => router.push("/documents")}
            className="rounded-full p-1.5 text-zinc-500 transition hover:bg-white/[0.07] hover:text-violet-300"
          >
            <Database className="h-[15px] w-[15px]" />
          </button>

          <button
            type="button"
            title="Web research"
            onClick={() =>
              setInput(
                "Research the latest developments in artificial intelligence."
              )
            }
            className="rounded-full p-1.5 text-zinc-500 transition hover:bg-white/[0.07] hover:text-violet-300"
          >
            <Globe className="h-[15px] w-[15px]" />
          </button>

          <span className="ml-2 text-[10px] text-zinc-600">
            Enterprise AI
          </span>
        </div>

        <span className="text-[10px] text-zinc-600">
          AI Workspace
        </span>
      </div>
    </div>

    {/* Footer */}
    <p className="mt-2 text-center text-[9px] text-zinc-600">
      Powered by semantic retrieval, enterprise documents and web research.
      Always verify important information.
    </p>

  </form>
</div>

      </section>
    </main>
  );
}
