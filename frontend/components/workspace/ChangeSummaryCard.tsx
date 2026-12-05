"use client";

import { ArrowDownRight, ArrowUpRight, CheckCircle2, Minus } from "lucide-react";
import type { EditSummary } from "@/lib/chatApi";
import { formatInr } from "@/lib/workspaceHelpers";
import { cn } from "@/lib/utils";

interface ChangeSummaryCardProps {
  summary: EditSummary;
}

export function ChangeSummaryCard({ summary }: ChangeSummaryCardProps) {
  const delta = summary.cost_delta_inr ?? 0;
  const isSavings = delta < 0;
  const isIncrease = delta > 0;

  return (
    <div className="rounded-2xl border border-[#122F29]/12 bg-[#F6F4EE] p-3.5 text-xs">
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold text-[#122F29]">
          Itinerary Change Summary
          {summary.previous_version != null && summary.updated_version != null
            ? ` (v${summary.previous_version} → v${summary.updated_version})`
            : ""}
        </span>

        <span
          className={cn(
            "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold tabular-nums",
            isSavings
              ? "bg-[#DCE8DC] text-[#122F29]"
              : isIncrease
                ? "bg-[#C97652]/15 text-[#9A4E2E]"
                : "bg-white text-[#4E5F5A]"
          )}
        >
          {isSavings ? (
            <ArrowDownRight className="h-3 w-3 text-[#164E43]" aria-hidden="true" />
          ) : isIncrease ? (
            <ArrowUpRight className="h-3 w-3 text-[#C97652]" aria-hidden="true" />
          ) : (
            <Minus className="h-3 w-3" aria-hidden="true" />
          )}
          <span>
            {isSavings
              ? `Saved ${formatInr(Math.abs(delta))}`
              : isIncrease
                ? `+${formatInr(delta)}`
                : "No cost change"}
          </span>
        </span>
      </div>

      {summary.changed_items && summary.changed_items.length > 0 && (
        <ul className="mt-2 space-y-1 text-[11px] text-[#172522]">
          {summary.changed_items.map((item) => (
            <li key={item} className="flex items-start gap-1.5">
              <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-[#C97652] shrink-0" aria-hidden="true" />
              <span>{item}</span>
            </li>
          ))}
        </ul>
      )}

      {summary.affected_days && summary.affected_days.length > 0 && (
        <p className="mt-2 text-[11px] text-[#4E5F5A]">
          Affected days:{" "}
          <strong className="text-[#122F29]">
            Day {summary.affected_days.join(", Day ")}
          </strong>
        </p>
      )}

      {summary.preserved_decisions && summary.preserved_decisions.length > 0 && (
        <p className="mt-1.5 inline-flex items-center gap-1 text-[11px] text-[#164E43]">
          <CheckCircle2 className="h-3 w-3 shrink-0" aria-hidden="true" />
          <span>{summary.preserved_decisions.slice(-1)[0]}</span>
        </p>
      )}
    </div>
  );
}
