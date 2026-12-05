"use client";

import * as React from "react";
import {
  AlertTriangle,
  ArrowDown,
  Loader2,
  RotateCcw,
  Send,
  Sparkles,
  Square,
} from "lucide-react";
import type { EditSummary, PersistedMessage } from "@/lib/chatApi";
import { ChangeSummaryCard } from "@/components/workspace/ChangeSummaryCard";
import type {
  ClarificationRequest,
  Itinerary,
  StructuredPlanningFailure,
  TripMemory,
} from "@/types/roamora";
import { deriveContextualActions } from "@/lib/workspaceHelpers";
import { PlanningProgress, type ProgressStep } from "@/components/workspace/PlanningProgress";
import { SafeMessageText } from "@/components/workspace/SafeMessageText";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/shared/StateViews";
import { cn } from "@/lib/utils";

interface ConversationPanelProps {
  messages: PersistedMessage[];
  memory: TripMemory | null;
  itinerary: Itinerary | null;
  clarification: ClarificationRequest | null;
  failure: StructuredPlanningFailure | null;
  progressSteps: ProgressStep[];
  elapsedMs: number | null;
  editSummary: EditSummary | null;
  streaming: boolean;
  streamingReply: string;
  summarizedNotice: string | null;
  sendError: string | null;
  composerInput: string;
  onComposerInputChange: (val: string) => void;
  onSendMessage: (text: string) => void;
  onCancelStream: () => void;
  onRetryLast: () => void;
}

export function ConversationPanel({
  messages,
  memory,
  itinerary,
  clarification,
  failure,
  progressSteps,
  elapsedMs,
  editSummary,
  streaming,
  streamingReply,
  summarizedNotice,
  sendError,
  composerInput,
  onComposerInputChange,
  onSendMessage,
  onCancelStream,
  onRetryLast,
}: ConversationPanelProps) {
  const scrollContainerRef = React.useRef<HTMLDivElement | null>(null);
  const [userScrolledUp, setUserScrolledUp] = React.useState(false);
  const composerRef = React.useRef<HTMLTextAreaElement | null>(null);

  const quickActions = React.useMemo(
    () => deriveContextualActions(itinerary, memory),
    [itinerary, memory]
  );

  const handleScroll = () => {
    const el = scrollContainerRef.current;
    if (!el) return;
    const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
    setUserScrolledUp(distanceFromBottom > 96);
  };

  const scrollToBottom = () => {
    const el = scrollContainerRef.current;
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
    setUserScrolledUp(false);
  };

  React.useEffect(() => {
    if (!userScrolledUp) {
      const el = scrollContainerRef.current;
      if (el) el.scrollTop = el.scrollHeight;
    }
  }, [messages.length, streamingReply, clarification, failure, userScrolledUp]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!composerInput.trim() || streaming) return;
    const next = composerInput.trim();
    onComposerInputChange("");
    onSendMessage(next);
  };

  return (
    <section
      aria-label="Concierge conversation"
      className="flex h-full min-h-0 flex-col bg-white"
    >
      {/* Subtle memory / summarization indicator */}
      {(summarizedNotice || (memory?.rejected_candidates && memory.rejected_candidates.length > 0)) && (
        <div className="flex flex-wrap items-center gap-2 border-b border-[#122F29]/10 bg-[#F6F4EE]/75 px-4 py-2 text-[11px] text-[#4E5F5A]">
          {summarizedNotice && (
            <span className="rounded-full bg-[#DCE8DC] px-2.5 py-0.5 font-medium text-[#122F29]">
              {summarizedNotice}
            </span>
          )}
          {memory?.rejected_candidates && memory.rejected_candidates.length > 0 && (
            <span>
              Excluded:{" "}
              <strong className="font-semibold text-[#122F29]">
                {memory.rejected_candidates.join(", ")}
              </strong>
            </span>
          )}
        </div>
      )}

      {/* Messages scroll area */}
      <div
        ref={scrollContainerRef}
        onScroll={handleScroll}
        className="relative flex-1 overflow-y-auto px-4 py-4 space-y-4"
      >
        {messages.length === 0 && !streaming && (
          <div className="rounded-2xl border border-[#122F29]/10 bg-[#F6F4EE] p-4 text-sm text-[#4E5F5A]">
            <p className="font-semibold text-[#122F29]">
              Start planning your journey
            </p>
            <p className="mt-1 text-xs leading-relaxed">
              Share your destination, number of days, travelers, and target budget in INR.
            </p>
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            className={cn(
              "flex flex-col",
              msg.role === "user" ? "items-end" : "items-start"
            )}
          >
            <div
              className={cn(
                "max-w-[90%] rounded-2xl px-4 py-3",
                msg.role === "user"
                  ? "rounded-tr-sm bg-[#122F29] text-[#F6F4EE]"
                  : "rounded-tl-sm border border-[#122F29]/10 bg-[#F6F4EE] text-[#172522]"
              )}
            >
              <SafeMessageText content={msg.content} />
            </div>
            <span className="mt-1 px-1 text-[10px] text-[#4E5F5A]/80">
              {msg.role === "user" ? "You" : "Roamora"} ·{" "}
              {new Date(msg.created_at).toLocaleTimeString("en-IN", {
                hour: "2-digit",
                minute: "2-digit",
              })}
            </span>
          </div>
        ))}

        {streamingReply && (
          <div className="flex flex-col items-start">
            <div className="max-w-[90%] rounded-2xl rounded-tl-sm border border-[#122F29]/10 bg-[#F6F4EE] px-4 py-3 text-[#172522]">
              <SafeMessageText content={streamingReply} />
            </div>
          </div>
        )}

        {clarification && clarification.questions?.length > 0 && (
          <div className="rounded-2xl border border-[#C97652]/35 bg-[#F6F4EE] p-4 text-sm">
            <p className="font-semibold text-[#122F29]">
              A few details to tailor your plan
            </p>
            <ul className="mt-2 space-y-2 text-xs text-[#4E5F5A]">
              {clarification.questions.map((q) => (
                <li key={q.field_name} className="space-y-1.5">
                  <p className="font-medium text-[#172522]">{q.question}</p>
                  {q.options && q.options.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {q.options.map((opt) => (
                        <button
                          key={opt}
                          type="button"
                          onClick={() => {
                            const next = composerInput
                              ? `${composerInput.trim()} ${opt}`
                              : opt;
                            onComposerInputChange(next);
                            composerRef.current?.focus();
                          }}
                          className="rounded-full border border-[#122F29]/15 bg-white px-2.5 py-1 text-[11px] font-medium text-[#122F29] hover:bg-[#DCE8DC] cursor-pointer"
                        >
                          {opt}
                        </button>
                      ))}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}

        {failure && (
          <div
            role="status"
            className="rounded-2xl border border-[#C97652]/35 bg-[#FDF2EE] p-4 text-xs text-[#6B2D16]"
          >
            <div className="flex items-center gap-2 font-semibold text-[#9A3412]">
              <AlertTriangle className="h-4 w-4 shrink-0 text-[#C97652]" aria-hidden="true" />
              <span>{failure.summary}</span>
            </div>
            {failure.violations && failure.violations.length > 0 && (
              <ul className="mt-2 list-disc pl-4 space-y-0.5 text-[#7C2D12]">
                {failure.violations.map((v) => (
                  <li key={v}>{v}</li>
                ))}
              </ul>
            )}
            <div className="mt-3 space-y-1.5">
              <p className="font-semibold text-[#9A3412]">Try an adjusted option:</p>
              <div className="flex flex-wrap gap-1.5">
                {failure.alternatives?.map((alt) => {
                  const prompt = alt.suggested_budget_inr
                    ? `Increase the budget to ₹${alt.suggested_budget_inr}.`
                    : alt.suggested_duration_days
                      ? `Reduce the trip duration to ${alt.suggested_duration_days} days.`
                      : alt.title;
                  return (
                    <button
                      key={alt.title}
                      type="button"
                      disabled={streaming}
                      onClick={() => onSendMessage(prompt)}
                      className="rounded-full border border-[#C97652]/35 bg-white px-3 py-1 text-[11px] font-medium text-[#9A3412] hover:bg-[#FDE8E0] cursor-pointer"
                    >
                      {alt.title}
                    </button>
                  );
                })}
                <button
                  type="button"
                  disabled={streaming}
                  onClick={() => onSendMessage("Use budget accommodation and public transport to fit my budget.")}
                  className="rounded-full border border-[#164E43]/30 bg-white px-3 py-1 text-[11px] font-medium text-[#164E43] hover:bg-[#DCE8DC]/50 cursor-pointer"
                >
                  Try budget stays &amp; transport
                </button>
              </div>
            </div>
          </div>
        )}

        {editSummary && !streaming && <ChangeSummaryCard summary={editSummary} />}

        {progressSteps.length > 0 && (
          <PlanningProgress
            steps={progressSteps}
            isStreaming={streaming}
            elapsedMs={elapsedMs}
          />
        )}
      </div>

      {userScrolledUp && (
        <div className="flex justify-center pb-1">
          <button
            type="button"
            onClick={scrollToBottom}
            className="inline-flex items-center gap-1 rounded-full border border-[#122F29]/15 bg-white px-3 py-1 text-[11px] font-medium text-[#122F29] shadow-sm hover:bg-[#F6F4EE] cursor-pointer"
          >
            <ArrowDown className="h-3 w-3" aria-hidden="true" />
            <span>Latest messages</span>
          </button>
        </div>
      )}

      {/* Sticky Composer + Quick Follow-up Chips */}
      <div className="shrink-0 border-t border-[#122F29]/12 bg-[#F6F4EE]/60 p-3 space-y-2.5">
        {sendError && (
          <ErrorState
            message={sendError}
            onRetry={onRetryLast}
          />
        )}

        <div className="flex gap-1.5 overflow-x-auto pb-0.5">
          {quickActions.map((action) => (
            <button
              key={action}
              type="button"
              disabled={streaming}
              onClick={() => onSendMessage(action)}
              className="shrink-0 inline-flex items-center gap-1 rounded-full border border-[#122F29]/15 bg-white px-3 py-1 text-[11px] font-medium text-[#122F29] transition-colors hover:bg-[#DCE8DC] disabled:opacity-50 cursor-pointer"
            >
              <Sparkles className="h-3 w-3 text-[#C97652]" aria-hidden="true" />
              <span>{action}</span>
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="flex items-end gap-2">
          <label htmlFor="workspace-chat-input" className="sr-only">
            Ask Roamora or request an itinerary edit
          </label>
          <textarea
            ref={composerRef}
            id="workspace-chat-input"
            rows={2}
            value={composerInput}
            onChange={(e) => onComposerInputChange(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                if (!streaming && composerInput.trim()) {
                  const next = composerInput.trim();
                  onComposerInputChange("");
                  onSendMessage(next);
                }
              }
            }}
            disabled={streaming}
            placeholder="Ask to adjust stays, pacing, budget, or ask a question..."
            className="flex-1 resize-none rounded-2xl border border-[#122F29]/15 bg-white px-3.5 py-2.5 text-sm text-[#172522] placeholder:text-[#4E5F5A] focus:outline-none focus:ring-2 focus:ring-[#164E43]"
          />
          {streaming ? (
            <Button
              type="button"
              onClick={onCancelStream}
              aria-label="Stop current request"
              variant="outline"
              className="h-11 rounded-full border-[#B91C1C]/30 bg-white px-4 text-xs font-semibold text-[#B91C1C] hover:bg-[#FEF2F2] cursor-pointer"
            >
              <Square className="mr-1.5 h-3.5 w-3.5 fill-current" aria-hidden="true" />
              <span>Stop</span>
            </Button>
          ) : (
            <Button
              type="submit"
              disabled={!composerInput.trim()}
              aria-label="Send message"
              className="h-11 rounded-full bg-[#122F29] px-4 text-sm font-semibold text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer"
            >
              {streaming ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <Send className="h-4 w-4" aria-hidden="true" />
              )}
            </Button>
          )}
        </form>
        <div className="flex items-center justify-between px-1 text-[10px] text-[#4E5F5A]">
          <span>Enter to send · Shift+Enter for new line</span>
          {sendError && (
            <button
              type="button"
              onClick={onRetryLast}
              className="inline-flex items-center gap-1 font-semibold text-[#122F29] hover:underline cursor-pointer"
            >
              <RotateCcw className="h-3 w-3" aria-hidden="true" />
              <span>Retry</span>
            </button>
          )}
        </div>
      </div>
    </section>
  );
}
