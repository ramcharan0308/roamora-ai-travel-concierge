"use client";

import * as React from "react";
import { useParams, useRouter } from "next/navigation";
import {
  createSession,
  deleteSession,
  getSession,
  listSessions,
  renameSession,
  selectSessionVariant,
  sendSessionMessageStream,
  type ChatSessionDetail,
  type ChatSessionSummary,
  type EditSummary,
  type PersistedMessage,
} from "@/lib/chatApi";
import { consumePendingPrompt, generateClientRequestId } from "@/lib/sessionHandoff";
import { formatTripSummaryText, mapStatusStepToLabel } from "@/lib/workspaceHelpers";
import type {
  ClarificationRequest,
  Itinerary,
  ItineraryVariantSummary,
  StructuredPlanningFailure,
  TripMemory,
  TripVariant,
} from "@/types/roamora";
import { WorkspaceHeader } from "@/components/workspace/WorkspaceHeader";
import { SessionSidebar } from "@/components/workspace/SessionSidebar";
import { ConversationPanel } from "@/components/workspace/ConversationPanel";
import {
  TravelDashboardPanel,
  type DashboardTabId,
} from "@/components/workspace/TravelDashboardPanel";
import { HistoryDialog } from "@/components/workspace/HistoryDialog";
import { PreferencesDialog } from "@/components/workspace/PreferencesDialog";
import type { ProgressStep } from "@/components/workspace/PlanningProgress";
import { Skeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/shared/StateViews";
import { useToast } from "@/components/ui/toast";
import { cn } from "@/lib/utils";

export default function ChatSessionWorkspacePage() {
  const params = useParams<{ sessionId: string }>();
  const router = useRouter();
  const { pushToast } = useToast();
  const sessionId = typeof params?.sessionId === "string" ? params.sessionId : "";

  // Sidebar & layout state
  const [sessions, setSessions] = React.useState<ChatSessionSummary[]>([]);
  const [sidebarLoading, setSidebarLoading] = React.useState(true);
  const [sidebarOpenDesktop, setSidebarOpenDesktop] = React.useState(true);
  const [sidebarOpenMobile, setSidebarOpenMobile] = React.useState(false);
  const [mobilePane, setMobilePane] = React.useState<"chat" | "dashboard">("chat");
  const [chatWidthPx, setChatWidthPx] = React.useState(400);
  const [historyOpen, setHistoryOpen] = React.useState(false);
  const [preferencesOpen, setPreferencesOpen] = React.useState(false);

  // Server-persisted session state
  const [session, setSession] = React.useState<ChatSessionDetail | null>(null);
  const [messages, setMessages] = React.useState<PersistedMessage[]>([]);
  const [itinerary, setItinerary] = React.useState<Itinerary | null>(null);
  const [memory, setMemory] = React.useState<TripMemory | null>(null);
  const [variants, setVariants] = React.useState<Partial<Record<TripVariant, ItineraryVariantSummary>>>({});
  const [selectedVariant, setSelectedVariant] = React.useState<TripVariant>("balanced");
  const [loading, setLoading] = React.useState(true);
  const [loadError, setLoadError] = React.useState<string | null>(null);

  // Dashboard presentation state
  const [activeTab, setActiveTab] = React.useState<DashboardTabId>("overview");
  const [selectedDay, setSelectedDay] = React.useState(1);
  const [selectingVariant, setSelectingVariant] = React.useState<TripVariant | null>(null);

  // Streaming & composer state
  const [composerInput, setComposerInput] = React.useState("");
  const [streaming, setStreaming] = React.useState(false);
  const [streamingReply, setStreamingReply] = React.useState("");
  const [clarification, setClarification] = React.useState<ClarificationRequest | null>(null);
  const [failure, setFailure] = React.useState<StructuredPlanningFailure | null>(null);
  const [progressSteps, setProgressSteps] = React.useState<ProgressStep[]>([]);
  const [elapsedMs, setElapsedMs] = React.useState<number | null>(null);
  const [editSummary, setEditSummary] = React.useState<EditSummary | null>(null);
  const [summarizedNotice, setSummarizedNotice] = React.useState<string | null>(null);
  const [sendError, setSendError] = React.useState<string | null>(null);

  const activeSessionRef = React.useRef(sessionId);
  React.useEffect(() => {
    activeSessionRef.current = sessionId;
  }, [sessionId]);
  const handoffStartedRef = React.useRef<string | null>(null);
  const abortRef = React.useRef<AbortController | null>(null);
  const lastAttemptRef = React.useRef<{ text: string; requestId: string } | null>(null);

  const refreshSidebar = React.useCallback(async () => {
    try {
      const list = await listSessions();
      setSessions(list);
    } catch {
      // Keep existing sidebar items on transient failure
    } finally {
      setSidebarLoading(false);
    }
  }, []);

  React.useEffect(() => {
    let active = true;
    listSessions()
      .then((list) => {
        if (active) setSessions(list);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setSidebarLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  React.useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  const sendMessage = React.useCallback(
    async (text: string, clientRequestId: string = generateClientRequestId()) => {
      const trimmed = text.trim();
      const targetSessionId = sessionId;
      if (!trimmed || !targetSessionId) return;

      lastAttemptRef.current = { text: trimmed, requestId: clientRequestId };
      const startedAt = performance.now();

      setStreaming(true);
      setSendError(null);
      setClarification(null);
      setFailure(null);
      setEditSummary(null);
      setStreamingReply("");
      setElapsedMs(null);
      setProgressSteps([
        { id: "init", label: "Understanding your trip", status: "active" },
      ]);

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

      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      try {
        const { completed } = await sendSessionMessageStream(
          targetSessionId,
          trimmed,
          clientRequestId,
          {
            onStatus: (payload) => {
              if (activeSessionRef.current !== targetSessionId) return;
              const label = mapStatusStepToLabel(payload.step, payload.message);
              const isFallback =
                payload.message?.toLowerCase().includes("fallback") ||
                payload.message?.toLowerCase().includes("estimate");
              setProgressSteps((prev) => {
                const updated: ProgressStep[] = prev.map((s) => ({
                  ...s,
                  status: s.status === "active" ? "completed" : s.status,
                }));
                if (updated[updated.length - 1]?.label !== label) {
                  updated.push({
                    id: `${payload.step}-${updated.length}`,
                    label,
                    status: isFallback ? "fallback" : "active",
                  });
                }
                return updated;
              });
            },
            onClarification: (payload) => {
              if (activeSessionRef.current !== targetSessionId) return;
              setClarification(payload);
            },
            onToken: (payload) => {
              if (activeSessionRef.current !== targetSessionId) return;
              const chunk = payload.text ?? payload.delta ?? "";
              if (chunk) setStreamingReply((prev) => prev + chunk);
            },
            onItinerary: (payload) => {
              if (activeSessionRef.current !== targetSessionId) return;
              setItinerary(payload);
              setSelectedVariant(payload.variant);
              if (payload.days.length > 0) {
                setSelectedDay((prevDay) =>
                  prevDay <= payload.days.length ? prevDay : 1
                );
              }
            },
            onVariants: (payload) => {
              if (activeSessionRef.current !== targetSessionId) return;
              const map = payload.variants ?? (payload as Partial<Record<TripVariant, ItineraryVariantSummary>>);
              setVariants(map);
            },
            onMemory: (payload) => {
              if (activeSessionRef.current !== targetSessionId) return;
              if ("summarized" in payload && payload.summarized) {
                setSummarizedNotice(
                  `Earlier turns summarized (${payload.summarized_count ?? 0} messages)`
                );
              } else {
                setMemory(payload as TripMemory);
              }
            },
            onError: (payload) => {
              if (activeSessionRef.current !== targetSessionId) return;
              if (payload.failure) {
                setFailure(payload.failure);
                setProgressSteps((prev) =>
                  prev.map((s) => (s.status === "active" ? { ...s, status: "completed" } : s))
                );
              } else {
                setSendError(payload.message || "Planning encountered an error.");
                setProgressSteps((prev) =>
                  prev.map((s) => (s.status === "active" ? { ...s, status: "failed" } : s))
                );
              }
            },
            onDone: async (payload) => {
              if (activeSessionRef.current !== targetSessionId) return;
              setElapsedMs(performance.now() - startedAt);
              setEditSummary(payload.edit_summary ?? null);
              setProgressSteps((prev) =>
                prev.map((s) => (s.status === "active" ? { ...s, status: "completed" } : s))
              );
              setStreamingReply("");
              try {
                const refreshed = await getSession(targetSessionId);
                if (activeSessionRef.current !== targetSessionId) return;
                setSession(refreshed);
                setMessages(refreshed.messages);
                setItinerary(refreshed.selected_itinerary);
                setMemory(refreshed.memory);
                setVariants(refreshed.variants ?? {});
                setSelectedVariant(refreshed.selected_variant);
                void refreshSidebar();
              } catch {
                // Keep streamed state if immediate refresh fails
              }
            },
          },
          controller.signal
        );

        if (!completed && !controller.signal.aborted && activeSessionRef.current === targetSessionId) {
          // Stream ended ambiguously without terminal done event -> re-fetch persisted state
          const refreshed = await getSession(targetSessionId);
          setSession(refreshed);
          setMessages(refreshed.messages);
          setItinerary(refreshed.selected_itinerary);
          setSendError("Connection interrupted before completion. Restored latest saved state.");
        }
      } catch (err) {
        if (!controller.signal.aborted && activeSessionRef.current === targetSessionId) {
          // Attempt state recovery in case the backend persisted the turn before stream drop
          let recovered = false;
          try {
            const refreshed = await getSession(targetSessionId);
            const lastMsg = refreshed.messages[refreshed.messages.length - 1];
            if (activeSessionRef.current === targetSessionId && lastMsg?.role === "assistant") {
              setSession(refreshed);
              setMessages(refreshed.messages);
              setItinerary(refreshed.selected_itinerary);
              setMemory(refreshed.memory);
              setVariants(refreshed.variants ?? {});
              setSelectedVariant(refreshed.selected_variant);
              setProgressSteps((prev) =>
                prev.map((s) => (s.status === "active" ? { ...s, status: "completed" } : s))
              );
              recovered = true;
            }
          } catch {
            // Ignore recovery fetch error and show retryable message below
          }
          if (!recovered) {
            setSendError(
              err instanceof Error
                ? `${err.message}. Click Retry to resume safely without duplicating your message.`
                : "Stream interrupted before completion. Click Retry to resume safely."
            );
            setProgressSteps((prev) =>
              prev.map((s) => (s.status === "active" ? { ...s, status: "failed" } : s))
            );
          }
        }
      } finally {
        if (activeSessionRef.current === targetSessionId) {
          setStreaming(false);
        }
      }
    },
    [sessionId, refreshSidebar]
  );

  // Load session when sessionId changes & reset transient stream state cleanly
  React.useEffect(() => {
    if (!sessionId) return;
    let active = true;

    abortRef.current?.abort();

    getSession(sessionId)
      .then((detail) => {
        if (!active) return;
        setLoadError(null);
        setClarification(null);
        setFailure(null);
        setSendError(null);
        setStreaming(false);
        setStreamingReply("");
        setProgressSteps([]);
        setEditSummary(null);
        setSummarizedNotice(null);

        setSession(detail);
        setMessages(detail.messages);
        setItinerary(detail.selected_itinerary);
        setMemory(detail.memory);
        setVariants(detail.variants ?? {});
        setSelectedVariant(detail.selected_variant);
        setSelectedDay(1);

        if (handoffStartedRef.current !== sessionId && detail.messages.length === 0) {
          const pending = consumePendingPrompt(sessionId);
          if (pending) {
            handoffStartedRef.current = sessionId;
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

  const handleSelectVariant = async (variant: TripVariant) => {
    if (!sessionId || selectingVariant) return;
    const requestSessionId = sessionId;
    setSelectingVariant(variant);
    try {
      const res = await selectSessionVariant(requestSessionId, variant);
      if (activeSessionRef.current !== requestSessionId) return;
      setSelectedVariant(res.selected_variant);
      setItinerary(res.itinerary);
      setSession((prev) =>
        prev ? { ...prev, selected_variant: res.selected_variant, selected_itinerary: res.itinerary } : prev
      );
      void refreshSidebar();
      pushToast({
        title: `Switched to ${variant} variant`,
        variant: "success",
      });
    } catch (err) {
      pushToast({
        title: "Variant switch failed",
        description: err instanceof Error ? err.message : "Please try again.",
        variant: "error",
      });
    } finally {
      setSelectingVariant(null);
    }
  };

  const handleCreateSession = async () => {
    try {
      const created = await createSession("New Trip");
      await refreshSidebar();
      router.push(`/chat/${encodeURIComponent(created.session_id)}`);
    } catch (err) {
      pushToast({
        title: "Could not create trip",
        description: err instanceof Error ? err.message : "Please try again.",
        variant: "error",
      });
    }
  };

  const handleRenameSession = async (targetId: string, newTitle: string) => {
    await renameSession(targetId, newTitle);
    setSessions((prev) =>
      prev.map((s) => (s.session_id === targetId ? { ...s, title: newTitle } : s))
    );
    if (targetId === sessionId) {
      setSession((prev) => (prev ? { ...prev, title: newTitle } : prev));
    }
    pushToast({ title: "Trip renamed", variant: "success" });
  };

  const handleDeleteSession = async (targetId: string) => {
    await deleteSession(targetId);
    const remaining = sessions.filter((s) => s.session_id !== targetId);
    setSessions(remaining);
    pushToast({ title: "Trip deleted", variant: "success" });
    if (targetId === sessionId) {
      if (remaining.length > 0) {
        router.push(`/chat/${encodeURIComponent(remaining[0].session_id)}`);
      } else {
        router.push("/chat");
      }
    }
  };

  // Resizable center splitter (mouse + keyboard)
  const startResize = (e: React.MouseEvent) => {
    e.preventDefault();
    const startX = e.clientX;
    const startW = chatWidthPx;
    const onMove = (ev: MouseEvent) => {
      const next = Math.max(320, Math.min(540, startW + (ev.clientX - startX)));
      setChatWidthPx(next);
    };
    const onUp = () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
  };

  const handleCopySummary = async () => {
    if (!itinerary) return;
    const text = formatTripSummaryText(itinerary, session?.title || "Roamora Trip");
    try {
      await navigator.clipboard.writeText(text);
      pushToast({
        title: "Trip summary copied",
        description: "Ready to paste into messages or notes.",
        variant: "success",
      });
    } catch {
      pushToast({
        title: "Clipboard unavailable",
        description: "Use Print / Save as PDF to export your itinerary.",
        variant: "error",
      });
    }
  };

  return (
    <div className="flex h-[100dvh] w-full flex-col overflow-hidden bg-[#F6F4EE] text-[#172522]">
      <WorkspaceHeader
        sessionId={sessionId}
        title={session?.title || "Trip Concierge"}
        selectedVariant={selectedVariant}
        versionCount={session?.itinerary_versions?.length ?? 0}
        hasItinerary={Boolean(itinerary)}
        sidebarOpen={sidebarOpenDesktop}
        onToggleSidebar={() => {
          if (window.innerWidth < 1024) setSidebarOpenMobile((p) => !p);
          else setSidebarOpenDesktop((p) => !p);
        }}
        mobilePane={mobilePane}
        onChangeMobilePane={setMobilePane}
        onOpenHistory={() => setHistoryOpen(true)}
        onOpenPreferences={() => setPreferencesOpen(true)}
        onCopySummary={() => void handleCopySummary()}
      />

      <div className="flex flex-1 min-h-0 overflow-hidden">
        <SessionSidebar
          sessions={sessions}
          activeSessionId={sessionId}
          loading={sidebarLoading}
          isOpenDesktop={sidebarOpenDesktop}
          isOpenMobile={sidebarOpenMobile}
          onCloseMobile={() => setSidebarOpenMobile(false)}
          onCreateSession={() => void handleCreateSession()}
          onRenameSession={handleRenameSession}
          onDeleteSession={handleDeleteSession}
        />

        {loading ? (
          <div className="flex-1 p-6 space-y-4">
            <Skeleton className="h-14 w-1/2 rounded-2xl" />
            <Skeleton className="h-64 w-full rounded-3xl" />
          </div>
        ) : loadError ? (
          <div className="flex-1 p-6">
            <ErrorState
              title="Could not open this trip"
              message={loadError}
              onRetry={() => router.refresh()}
            />
          </div>
        ) : (
          <main className="flex flex-1 min-w-0 min-h-0 overflow-hidden">
            {/* Center panel — AI Conversation */}
            <div
              style={{ "--chat-width": `${chatWidthPx}px` } as React.CSSProperties}
              className={cn(
                "h-full min-h-0 flex-col border-r border-[#122F29]/12 lg:w-[var(--chat-width)] lg:shrink-0",
                mobilePane === "chat" ? "flex w-full lg:flex" : "hidden lg:flex"
              )}
            >
              <ConversationPanel
                messages={messages}
                memory={memory}
                itinerary={itinerary}
                clarification={clarification}
                failure={failure}
                progressSteps={progressSteps}
                elapsedMs={elapsedMs}
                editSummary={editSummary}
                streaming={streaming}
                streamingReply={streamingReply}
                summarizedNotice={summarizedNotice}
                sendError={sendError}
                composerInput={composerInput}
                onComposerInputChange={setComposerInput}
                onSendMessage={(text) => void sendMessage(text)}
                onCancelStream={() => abortRef.current?.abort()}
                onRetryLast={() => {
                  const last = lastAttemptRef.current;
                  if (last) void sendMessage(last.text, last.requestId);
                }}
              />
            </div>

            {/* Keyboard & Pointer Resizable Divider (Desktop) */}
            <div
              role="separator"
              aria-orientation="vertical"
              aria-label="Resize conversation and dashboard panels"
              tabIndex={0}
              onMouseDown={startResize}
              onKeyDown={(e) => {
                if (e.key === "ArrowLeft") setChatWidthPx((w) => Math.max(320, w - 20));
                if (e.key === "ArrowRight") setChatWidthPx((w) => Math.min(540, w + 20));
              }}
              className="hidden lg:block w-1.5 shrink-0 cursor-col-resize bg-transparent hover:bg-[#164E43]/25 focus-visible:bg-[#164E43] focus-visible:outline-none transition-colors"
            />

            {/* Right panel — Travel Dashboard */}
            <div
              className={cn(
                "h-full min-h-0 flex-1 min-w-0",
                mobilePane === "dashboard" ? "flex flex-col w-full lg:flex" : "hidden lg:flex lg:flex-col"
              )}
            >
              <TravelDashboardPanel
                activeTab={activeTab}
                onChangeTab={setActiveTab}
                selectedDay={selectedDay}
                onSelectDay={setSelectedDay}
                itinerary={itinerary}
                memory={memory}
                variants={variants}
                selectedVariant={selectedVariant}
                selectingVariant={selectingVariant}
                streaming={streaming}
                onSelectVariant={(v) => void handleSelectVariant(v)}
                onAskAction={(prompt) => {
                  setMobilePane("chat");
                  void sendMessage(prompt);
                }}
              />
            </div>
          </main>
        )}
      </div>

      <HistoryDialog
        open={historyOpen}
        onOpenChange={setHistoryOpen}
        versions={session?.itinerary_versions ?? []}
        activeItineraryId={itinerary?.itinerary_id}
      />

      <PreferencesDialog
        open={preferencesOpen}
        onOpenChange={setPreferencesOpen}
        tripRequest={itinerary?.trip_request ?? memory?.trip_request ?? null}
        memory={memory}
        streaming={streaming}
        onApplyPreferences={(msg) => void sendMessage(msg)}
      />
    </div>
  );
}
