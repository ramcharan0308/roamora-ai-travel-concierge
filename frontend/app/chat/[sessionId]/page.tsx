"use client";

import * as React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, CheckCircle2, Loader2, Send, Sparkles } from "lucide-react";
import {
  getSession,
  sendSessionMessageStream,
  type ChatSessionDetail,
  type PersistedMessage,
} from "@/lib/chatApi";
import { consumePendingPrompt, generateClientRequestId } from "@/lib/sessionHandoff";
import type { ClarificationRequest, Itinerary } from "@/types/roamora";
import { RoamoraLogo } from "@/components/brand/RoamoraLogo";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/shared/StateViews";
import { cn } from "@/lib/utils";

export default function ChatSessionPage() {
  const params = useParams<{ sessionId: string }>();
  const sessionId = typeof params?.sessionId === "string" ? params.sessionId : "";

  const [session, setSession] = React.useState<ChatSessionDetail | null>(null);
  const [messages, setMessages] = React.useState<PersistedMessage[]>([]);
  const [itinerary, setItinerary] = React.useState<Itinerary | null>(null);
  const [clarification, setClarification] = React.useState<ClarificationRequest | null>(null);

  const [loading, setLoading] = React.useState(true);
  const [loadError, setLoadError] = React.useState<string | null>(null);

  const [input, setInput] = React.useState("");
  const [streaming, setStreaming] = React.useState(false);
  const [statusMessage, setStatusMessage] = React.useState<string | null>(null);
  const [streamingReply, setStreamingReply] = React.useState("");
  const [sendError, setSendError] = React.useState<string | null>(null);

  const handoffStartedRef = React.useRef(false);
  const abortRef = React.useRef<AbortController | null>(null);
  const messagesEndRef = React.useRef<HTMLDivElement | null>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  React.useEffect(() => {
    scrollToBottom();
  }, [messages.length, streamingReply, clarification]);

  const sendMessage = React.useCallback(
    async (text: string, clientRequestId: string = generateClientRequestId()) => {
      const trimmed = text.trim();
      if (!trimmed || !sessionId) return;

      setStreaming(true);
      setSendError(null);
      setClarification(null);
      setStreamingReply("");
      setStatusMessage("Connecting to Roamora…");

      setMessages((prev) => [
        ...prev,
        {
          id: `temp-${clientRequestId}`,
          role: "user",
          content: trimmed,
          sequence_no: prev.length + 1,
          turn_status: "completed",
          is_summarized: false,
          created_at: new Date().toISOString(),
        },
      ]);

      const controller = new AbortController();
      abortRef.current = controller;

      try {
        await sendSessionMessageStream(
          sessionId,
          trimmed,
          clientRequestId,
          {
            onStatus: (payload) => {
              const msg = payload?.message || payload?.step;
              if (msg) setStatusMessage(msg);
            },
            onClarification: (payload) => {
              setClarification(payload);
            },
            onToken: (payload) => {
              const chunk =
                (payload as { text?: string; delta?: string })?.text ??
                (payload as { delta?: string })?.delta ??
                "";
              if (chunk) {
                setStreamingReply((prev) => prev + chunk);
              }
            },
            onItinerary: (payload) => {
              setItinerary(payload);
            },
            onError: (payload) => {
              setSendError(payload?.message || "Something went wrong while planning.");
            },
            onDone: async () => {
              setStatusMessage(null);
              setStreamingReply("");
              try {
                const refreshed = await getSession(sessionId);
                setSession(refreshed);
                setMessages(refreshed.messages);
                setItinerary(refreshed.selected_itinerary);
              } catch {
                // Keep streamed state if refresh fails briefly
              }
            },
          },
          controller.signal
        );
      } catch (err) {
        if (!controller.signal.aborted) {
          setSendError(
            err instanceof Error
              ? err.message
              : "Unable to complete your request. Please try again."
          );
        }
      } finally {
        setStreaming(false);
        setStatusMessage(null);
      }
    },
    [sessionId]
  );

  const loadSession = React.useCallback(async () => {
    if (!sessionId) return;
    setLoading(true);
    setLoadError(null);
    try {
      const detail = await getSession(sessionId);
      setSession(detail);
      setMessages(detail.messages);
      setItinerary(detail.selected_itinerary);

      const pending = consumePendingPrompt(sessionId);
      if (pending && !handoffStartedRef.current && detail.messages.length === 0) {
        handoffStartedRef.current = true;
        void sendMessage(pending.content, pending.clientRequestId);
      }
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : "Could not load this trip session.");
    } finally {
      setLoading(false);
    }
  }, [sessionId, sendMessage]);

  React.useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  React.useEffect(() => {
    if (!sessionId) return;
    let active = true;
    getSession(sessionId)
      .then((detail) => {
        if (!active) return;
        setSession(detail);
        setMessages(detail.messages);
        setItinerary(detail.selected_itinerary);

        if (!handoffStartedRef.current && detail.messages.length === 0) {
          const pending = consumePendingPrompt(sessionId);
          if (pending) {
            handoffStartedRef.current = true;
            void sendMessage(pending.content, pending.clientRequestId);
          }
        }
      })
      .catch((err) => {
        if (active) {
          setLoadError(err instanceof Error ? err.message : "Could not load this trip session.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [sessionId, sendMessage]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || streaming) return;
    const text = input;
    setInput("");
    void sendMessage(text);
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#F6F4EE] text-[#172522]">
      <header className="sticky top-0 z-30 border-b border-[#122F29]/10 bg-[#F6F4EE]/95 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between gap-4 px-4 sm:px-6">
          <div className="flex items-center gap-3 min-w-0">
            <Link
              href="/chat"
              aria-label="Back to My trips"
              className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-[#122F29]/15 bg-white text-[#122F29] hover:bg-[#EAE6DC] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43]"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            </Link>
            <div className="min-w-0">
              <p className="truncate font-editorial text-lg font-semibold text-[#122F29]">
                {session?.title || "Trip Concierge"}
              </p>
              <p className="text-xs text-[#4E5F5A]">
                {session ? `Session · ${session.selected_variant} variant` : "Loading session…"}
              </p>
            </div>
          </div>

          <Link href="/" aria-label="Roamora home" className="shrink-0">
            <RoamoraLogo variant="dark" showWordmark={false} />
          </Link>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-6 px-4 py-6 sm:px-6 sm:py-8">
        {loading ? (
          <div className="space-y-4">
            <Skeleton className="h-16 w-3/4 rounded-2xl" />
            <Skeleton className="h-28 w-full rounded-2xl" />
          </div>
        ) : loadError ? (
          <ErrorState
            title="Could not open this trip"
            message={loadError}
            onRetry={() => void loadSession()}
          />
        ) : (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 flex-1">
            {/* Conversation column */}
            <section
              aria-label="Trip conversation"
              className="flex flex-col justify-between rounded-3xl border border-[#122F29]/12 bg-white p-4 sm:p-6 lg:col-span-7"
            >
              <div className="space-y-4 overflow-y-auto pr-1 max-h-[60vh]">
                {messages.length === 0 && !streaming && (
                  <p className="rounded-2xl border border-[#122F29]/10 bg-[#F6F4EE] p-4 text-sm text-[#4E5F5A]">
                    Ask Roamora where you want to go, your travel dates or duration, companions,
                    and budget in INR.
                  </p>
                )}

                {messages.map((msg) => (
                  <div
                    key={msg.id}
                    className={cn(
                      "rounded-2xl px-4 py-3 text-sm leading-relaxed",
                      msg.role === "user"
                        ? "ml-8 bg-[#122F29] text-[#F6F4EE]"
                        : "mr-6 border border-[#122F29]/10 bg-[#F6F4EE] text-[#172522]"
                    )}
                  >
                    <p className="whitespace-pre-wrap">{msg.content}</p>
                  </div>
                ))}

                {streamingReply && (
                  <div className="mr-6 rounded-2xl border border-[#122F29]/10 bg-[#F6F4EE] px-4 py-3 text-sm leading-relaxed text-[#172522]">
                    <p className="whitespace-pre-wrap">{streamingReply}</p>
                  </div>
                )}

                {clarification && clarification.questions?.length > 0 && (
                  <div className="rounded-2xl border border-[#C97652]/35 bg-[#F6F4EE] p-4 text-sm">
                    <p className="font-semibold text-[#122F29]">
                      Quick details needed to finalize your plan
                    </p>
                    <ul className="mt-2 list-disc pl-5 space-y-1 text-xs text-[#4E5F5A]">
                      {clarification.questions.map((q) => (
                        <li key={q.field_name}>{q.question}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {streaming && (
                  <div
                    role="status"
                    aria-live="polite"
                    className="inline-flex items-center gap-2 rounded-full bg-[#DCE8DC] px-3.5 py-1.5 text-xs font-medium text-[#122F29]"
                  >
                    <Loader2 className="h-3.5 w-3.5 animate-spin text-[#164E43]" aria-hidden="true" />
                    <span>{statusMessage || "Working on your itinerary…"}</span>
                  </div>
                )}

                <div ref={messagesEndRef} />
              </div>

              <div className="mt-5 border-t border-[#122F29]/10 pt-4">
                {sendError && (
                  <div className="mb-3">
                    <ErrorState message={sendError} />
                  </div>
                )}
                <form onSubmit={handleSubmit} className="flex items-end gap-2.5">
                  <label htmlFor="chat-reply-input" className="sr-only">
                    Message Roamora
                  </label>
                  <textarea
                    id="chat-reply-input"
                    rows={2}
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        if (!streaming && input.trim()) {
                          const text = input;
                          setInput("");
                          void sendMessage(text);
                        }
                      }
                    }}
                    disabled={streaming}
                    placeholder="Reply with missing details or ask to adjust your trip..."
                    className="flex-1 resize-none rounded-2xl border border-[#122F29]/15 bg-[#F6F4EE]/70 px-4 py-2.5 text-sm text-[#172522] placeholder:text-[#4E5F5A] focus:outline-none focus:ring-2 focus:ring-[#164E43]"
                  />
                  <Button
                    type="submit"
                    disabled={streaming || !input.trim()}
                    aria-label="Send message"
                    className="h-11 rounded-full bg-[#122F29] px-5 text-sm font-semibold text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer"
                  >
                    {streaming ? (
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                    ) : (
                      <Send className="h-4 w-4" aria-hidden="true" />
                    )}
                  </Button>
                </form>
              </div>
            </section>

            {/* Compact itinerary summary column (Phase 8 expands this into full 3-panel dashboard) */}
            <aside
              aria-label="Trip summary"
              className="rounded-3xl border border-[#122F29]/12 bg-white p-5 sm:p-6 lg:col-span-5"
            >
              <div className="flex items-center justify-between">
                <h2 className="font-editorial text-xl font-semibold text-[#122F29]">
                  Itinerary Summary
                </h2>
                <span className="inline-flex items-center gap-1 rounded-full bg-[#DCE8DC] px-2.5 py-0.5 text-xs font-semibold text-[#122F29]">
                  <Sparkles className="h-3 w-3 text-[#164E43]" aria-hidden="true" />
                  <span>{session?.selected_variant ?? "balanced"}</span>
                </span>
              </div>

              {!itinerary ? (
                <p className="mt-4 text-sm leading-relaxed text-[#4E5F5A]">
                  Once Roamora has your destination, duration, travelers, and budget, your
                  verified itinerary summary and INR estimate will appear here.
                </p>
              ) : (
                <div className="mt-4 space-y-4">
                  <div className="rounded-2xl bg-[#122F29] p-4 text-[#F6F4EE]">
                    <div className="flex items-center justify-between text-xs text-[#DCE8DC]">
                      <span>Estimated Total ({itinerary.days.length} Days)</span>
                      <span className="inline-flex items-center gap-1">
                        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                        {itinerary.within_budget ? "Within budget" : itinerary.validation_status}
                      </span>
                    </div>
                    <p className="font-editorial mt-1 text-2xl font-semibold tabular-nums">
                      ₹{itinerary.total_estimated_inr.toLocaleString("en-IN")}
                    </p>
                    <p className="mt-0.5 text-xs text-[#F6F4EE]/80 tabular-nums">
                      Remaining buffer:{" "}
                      {itinerary.remaining_budget_inr != null
                        ? `₹${itinerary.remaining_budget_inr.toLocaleString("en-IN")}`
                        : "—"}
                    </p>
                  </div>

                  <ul className="space-y-2.5 text-xs">
                    {itinerary.days.map((day) => (
                      <li
                        key={day.day_number}
                        className="rounded-2xl border border-[#122F29]/10 bg-[#F6F4EE]/70 px-3.5 py-2.5"
                      >
                        <p className="font-semibold text-[#122F29]">
                          Day {day.day_number} · {day.primary_destination}
                        </p>
                        <p className="mt-0.5 text-[#4E5F5A]">
                          {day.items.length} scheduled stops
                        </p>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </aside>
          </div>
        )}
      </main>
    </div>
  );
}
