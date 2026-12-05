"use client";

import * as React from "react";
import { AlertTriangle, CheckCircle2, ChevronDown, ChevronUp, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

export interface ProgressStep {
  id: string;
  label: string;
  status: "active" | "completed" | "failed" | "fallback";
}

interface PlanningProgressProps {
  steps: ProgressStep[];
  isStreaming: boolean;
  elapsedMs: number | null;
}

export function PlanningProgress({
  steps,
  isStreaming,
  elapsedMs,
}: PlanningProgressProps) {
  const [expanded, setExpanded] = React.useState(false);

  if (steps.length === 0) return null;

  const latest = steps[steps.length - 1];
  const hasFallback = steps.some((s) => s.status === "fallback");
  const hasFailure = steps.some((s) => s.status === "failed");

  return (
    <div
      role="status"
      aria-live="polite"
      className="rounded-2xl border border-[#122F29]/12 bg-[#F6F4EE] px-3.5 py-2.5 text-xs"
    >
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        aria-expanded={expanded}
        className="flex w-full items-center justify-between gap-2 text-left cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] rounded-lg"
      >
        <div className="flex items-center gap-2 min-w-0">
          {isStreaming ? (
            <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin text-[#164E43]" aria-hidden="true" />
          ) : hasFailure ? (
            <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-[#B91C1C]" aria-hidden="true" />
          ) : (
            <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-[#164E43]" aria-hidden="true" />
          )}
          <span className="truncate font-medium text-[#122F29]">
            {latest.label}
          </span>
          {hasFallback && (
            <span className="rounded-full bg-[#FEF3C7] px-2 py-0.5 text-[10px] font-semibold text-[#92400E] shrink-0">
              Fallback estimate
            </span>
          )}
        </div>

        <div className="flex items-center gap-1.5 text-[11px] text-[#4E5F5A] shrink-0">
          {elapsedMs != null && !isStreaming && (
            <span className="tabular-nums">{(elapsedMs / 1000).toFixed(1)}s</span>
          )}
          {expanded ? (
            <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
          ) : (
            <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
          )}
        </div>
      </button>

      {expanded && (
        <ul className="mt-2.5 space-y-1.5 border-t border-[#122F29]/10 pt-2">
          {steps.map((step) => (
            <li
              key={step.id}
              className={cn(
                "flex items-center gap-2 text-[11px]",
                step.status === "failed"
                  ? "text-[#B91C1C]"
                  : step.status === "active"
                    ? "font-semibold text-[#122F29]"
                    : "text-[#4E5F5A]"
              )}
            >
              <span
                className={cn(
                  "h-1.5 w-1.5 rounded-full shrink-0",
                  step.status === "failed"
                    ? "bg-[#B91C1C]"
                    : step.status === "fallback"
                      ? "bg-[#C97652]"
                      : step.status === "active"
                        ? "bg-[#164E43] animate-pulse"
                        : "bg-[#164E43]"
                )}
                aria-hidden="true"
              />
              <span>{step.label}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
