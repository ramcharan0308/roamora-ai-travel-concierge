"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Loader2, Sparkles } from "lucide-react";
import { createSession } from "@/lib/chatApi";
import { savePendingPrompt } from "@/lib/sessionHandoff";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/shared/StateViews";
import { cn } from "@/lib/utils";

export const STARTER_PROMPTS = [
  "Plan a 5-day family trip to Kerala under ₹50,000.",
  "A relaxing Munnar getaway for two.",
  "A heritage and food trip to Kochi.",
  "Explore Alleppey backwaters on a budget.",
];

interface TravelPromptComposerProps {
  promptValue?: string;
  onPromptChange?: (value: string) => void;
  composerRef?: React.RefObject<HTMLTextAreaElement | null>;
  className?: string;
}

export function TravelPromptComposer({
  promptValue,
  onPromptChange,
  composerRef,
  className,
}: TravelPromptComposerProps) {
  const router = useRouter();
  const internalRef = React.useRef<HTMLTextAreaElement | null>(null);
  const textareaRef = composerRef ?? internalRef;

  const [uncontrolledValue, setUncontrolledValue] = React.useState("");
  const value = promptValue !== undefined ? promptValue : uncontrolledValue;
  const setValue = (next: string) => {
    if (onPromptChange) onPromptChange(next);
    else setUncontrolledValue(next);
  };

  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [errorMsg, setErrorMsg] = React.useState<string | null>(null);
  const submitLockRef = React.useRef(false);
  const textareaId = React.useId();
  const errorId = React.useId();

  const submitPrompt = async () => {
    const trimmed = value.trim();
    if (!trimmed) {
      setErrorMsg("Tell Roamora where you would like to travel, for how long, or your target budget.");
      textareaRef.current?.focus();
      return;
    }
    if (trimmed.length < 6) {
      setErrorMsg("Add a little more detail — for example, a destination or trip duration.");
      textareaRef.current?.focus();
      return;
    }
    if (submitLockRef.current || isSubmitting) return;

    submitLockRef.current = true;
    setIsSubmitting(true);
    setErrorMsg(null);

    try {
      const derivedTitle =
        trimmed.length > 44 ? `${trimmed.slice(0, 44).trimEnd()}…` : trimmed;
      const session = await createSession(derivedTitle);
      savePendingPrompt(session.session_id, trimmed);
      router.push(`/chat/${encodeURIComponent(session.session_id)}`);
    } catch (err) {
      submitLockRef.current = false;
      setIsSubmitting(false);
      setErrorMsg(
        err instanceof Error
          ? `We couldn't start your planning session right now (${err.message}). Please try again.`
          : "We couldn't start your planning session right now. Please try again."
      );
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void submitPrompt();
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void submitPrompt();
    }
  };

  return (
    <div id="plan-composer" className={cn("w-full scroll-mt-24", className)}>
      <form
        onSubmit={handleSubmit}
        noValidate
        className="rounded-3xl border border-[#122F29]/15 bg-[#FFFFFF]/95 p-3 shadow-[0_24px_60px_-20px_rgba(18,47,41,0.32)] backdrop-blur-md sm:p-4"
      >
        <label htmlFor={textareaId} className="sr-only">
          Describe your trip destination, duration, travelers, and budget
        </label>
        <textarea
          ref={textareaRef}
          id={textareaId}
          rows={2}
          value={value}
          onChange={(e) => {
            setValue(e.target.value);
            if (errorMsg) setErrorMsg(null);
          }}
          onKeyDown={handleKeyDown}
          disabled={isSubmitting}
          aria-invalid={Boolean(errorMsg)}
          aria-describedby={errorMsg ? errorId : undefined}
          placeholder="Plan a 5-day family trip to Kerala under ₹50,000..."
          className="w-full resize-none rounded-2xl bg-transparent px-3 py-2 text-base text-[#172522] placeholder:text-[#4E5F5A]/75 focus:outline-none sm:text-lg"
        />

        <div className="mt-2 flex flex-col gap-3 border-t border-[#122F29]/10 pt-3 sm:flex-row sm:items-center sm:justify-between">
          <p className="flex items-center gap-1.5 px-2 text-xs text-[#4E5F5A]">
            <Sparkles className="h-3.5 w-3.5 text-[#C97652]" aria-hidden="true" />
            <span>Press Enter to plan · Shift+Enter for a new line</span>
          </p>
          <Button
            type="submit"
            disabled={isSubmitting}
            className="h-11 rounded-full bg-[#122F29] px-6 text-sm font-semibold text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer"
          >
            {isSubmitting ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
                <span>Starting trip…</span>
              </>
            ) : (
              <>
                <span>Plan my trip</span>
                <ArrowRight className="ml-2 h-4 w-4" aria-hidden="true" />
              </>
            )}
          </Button>
        </div>
      </form>

      {/* Starter prompt chips */}
      <div
        aria-label="Suggested trip ideas"
        className="mt-4 flex flex-wrap items-center gap-2"
      >
        {STARTER_PROMPTS.map((prompt) => {
          const isSelected = value.trim() === prompt;
          return (
            <button
              key={prompt}
              type="button"
              aria-pressed={isSelected}
              onClick={() => {
                setValue(prompt);
                setErrorMsg(null);
                textareaRef.current?.focus();
              }}
              className={cn(
                "rounded-full border px-3.5 py-1.5 text-left text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#DCE8DC] cursor-pointer sm:text-sm",
                isSelected
                  ? "border-[#DCE8DC] bg-[#DCE8DC] text-[#122F29]"
                  : "border-[#F6F4EE]/30 bg-[#122F29]/75 text-[#F6F4EE] hover:bg-[#164E43]"
              )}
            >
              {prompt}
            </button>
          );
        })}
      </div>

      {errorMsg && (
        <div id={errorId} className="mt-3">
          <ErrorState
            title="Check your trip prompt"
            message={errorMsg}
            onRetry={() => {
              setErrorMsg(null);
              textareaRef.current?.focus();
            }}
          />
        </div>
      )}
    </div>
  );
}
