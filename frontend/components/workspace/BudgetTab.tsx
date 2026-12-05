"use client";

import * as React from "react";
import { AlertTriangle, CheckCircle2, Wallet } from "lucide-react";
import type { Itinerary } from "@/types/roamora";
import { formatInr, reconcileBudget } from "@/lib/workspaceHelpers";
import { EmptyState } from "@/components/shared/StateViews";
import { cn } from "@/lib/utils";

interface BudgetTabProps {
  itinerary: Itinerary | null;
}

export function BudgetTab({ itinerary }: BudgetTabProps) {
  const [activeKey, setActiveKey] = React.useState<string | null>(null);

  if (!itinerary) {
    return (
      <EmptyState
        title="No budget breakdown yet"
        description="Your category totals, contingency buffer, and utilization chart will appear once an itinerary is generated."
      />
    );
  }

  const budget = reconcileBudget(itinerary);
  const radius = 52;
  const circumference = 2 * Math.PI * radius;

  const arcSegments = budget.segments.reduce<
    Array<{
      key: string;
      label: string;
      amountInr: number;
      pct: number;
      color: string;
      strokeLength: number;
      offset: number;
      nextPct: number;
    }>
  >((acc, seg) => {
    const startPct = acc.length > 0 ? acc[acc.length - 1].nextPct : 0;
    const strokeLength = (seg.pct / 100) * circumference;
    const offset = -((startPct / 100) * circumference);
    acc.push({
      ...seg,
      strokeLength,
      offset,
      nextPct: startPct + seg.pct,
    });
    return acc;
  }, []);

  const highlighted = arcSegments.find((s) => s.key === activeKey) ?? null;

  return (
    <div className="space-y-5">
      {!budget.reconciled && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-2xl border border-[#B91C1C]/30 bg-[#FEF2F2] p-4 text-xs text-[#991B1B]"
        >
          <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" aria-hidden="true" />
          <div>
            <p className="font-semibold">Budget data discrepancy detected</p>
            <p className="mt-0.5">
              Category sum ({formatInr(budget.computedSumInr)}) differs from backend total (
              {formatInr(budget.totalEstimatedInr)}). Please regenerate or refresh the itinerary.
            </p>
          </div>
        </div>
      )}

      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="rounded-2xl border border-[#122F29]/12 bg-white p-4">
          <p className="text-xs font-medium text-[#4E5F5A]">Total estimated</p>
          <p className="font-editorial mt-1 text-2xl font-semibold text-[#122F29] tabular-nums">
            {formatInr(budget.totalEstimatedInr)}
          </p>
          <p className="mt-1 text-[11px] text-[#4E5F5A]">Includes contingency buffer</p>
        </div>

        <div className="rounded-2xl border border-[#122F29]/12 bg-white p-4">
          <p className="text-xs font-medium text-[#4E5F5A]">Max budget</p>
          <p className="font-editorial mt-1 text-2xl font-semibold text-[#122F29] tabular-nums">
            {formatInr(budget.maxBudgetInr)}
          </p>
          <p className="mt-1 text-[11px] text-[#4E5F5A]">
            {budget.utilizationPct != null ? `${budget.utilizationPct}% utilized` : "No cap set"}
          </p>
        </div>

        <div className="rounded-2xl border border-[#122F29]/12 bg-white p-4">
          <p className="text-xs font-medium text-[#4E5F5A]">Remaining buffer</p>
          <p className="font-editorial mt-1 text-2xl font-semibold text-[#164E43] tabular-nums">
            {formatInr(budget.remainingBudgetInr)}
          </p>
          <p className="mt-1 inline-flex items-center gap-1 text-[11px] text-[#164E43]">
            <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
            <span>{itinerary.within_budget ? "Within budget" : itinerary.validation_status}</span>
          </p>
        </div>
      </div>

      {/* Interactive Donut + Legend */}
      <div className="rounded-3xl border border-[#122F29]/12 bg-white p-6">
        <div className="flex items-center justify-between gap-2 mb-6">
          <div className="flex items-center gap-2">
            <Wallet className="h-4 w-4 text-[#164E43]" aria-hidden="true" />
            <h2 className="font-editorial text-xl font-semibold text-[#122F29]">
              Category Breakdown
            </h2>
          </div>
          {budget.utilizationPct != null && (
            <div className="flex items-center gap-2">
              <div className="h-2 w-24 overflow-hidden rounded-full bg-[#EAE6DC]">
                <div
                  className="h-full rounded-full bg-[#164E43]"
                  style={{ width: `${budget.utilizationPct}%` }}
                />
              </div>
              <span className="text-xs font-semibold text-[#122F29] tabular-nums">
                {budget.utilizationPct}%
              </span>
            </div>
          )}
        </div>

        <div className="flex flex-col items-center gap-8 sm:flex-row">
          <div className="relative h-44 w-44 shrink-0">
            <svg
              viewBox="0 0 140 140"
              className="h-full w-full -rotate-90"
              role="img"
              aria-label={`Budget donut chart totaling ${formatInr(budget.totalEstimatedInr)}`}
            >
              {arcSegments.map((seg) => {
                const isActive = activeKey === seg.key;
                return (
                  <circle
                    key={seg.key}
                    cx="70"
                    cy="70"
                    r={radius}
                    fill="none"
                    stroke={seg.color}
                    strokeWidth={isActive ? 19 : 15}
                    strokeDasharray={`${seg.strokeLength} ${circumference}`}
                    strokeDashoffset={seg.offset}
                    className="transition-all duration-200 cursor-pointer"
                    onMouseEnter={() => setActiveKey(seg.key)}
                    onMouseLeave={() => setActiveKey(null)}
                  />
                );
              })}
            </svg>
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center px-4">
              <span className="text-[10px] font-semibold uppercase tracking-wider text-[#4E5F5A]">
                {highlighted ? highlighted.label : "Total Est."}
              </span>
              <span className="font-editorial text-xl font-semibold text-[#122F29] tabular-nums">
                {highlighted
                  ? formatInr(highlighted.amountInr)
                  : formatInr(budget.totalEstimatedInr)}
              </span>
              {highlighted && (
                <span className="text-[11px] font-medium text-[#C97652] tabular-nums">
                  {highlighted.pct}%
                </span>
              )}
            </div>
          </div>

          <ul className="w-full flex-1 space-y-2.5">
            {arcSegments.map((seg) => {
              const isActive = activeKey === seg.key;
              return (
                <li key={seg.key}>
                  <button
                    type="button"
                    onMouseEnter={() => setActiveKey(seg.key)}
                    onMouseLeave={() => setActiveKey(null)}
                    onFocus={() => setActiveKey(seg.key)}
                    onBlur={() => setActiveKey(null)}
                    className={cn(
                      "flex w-full items-center justify-between gap-3 rounded-xl px-3 py-2 text-sm transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43]",
                      isActive ? "bg-[#F6F4EE]" : "hover:bg-[#F6F4EE]/60"
                    )}
                  >
                    <span className="flex items-center gap-2.5">
                      <span
                        className="h-3 w-3 rounded-full shrink-0"
                        style={{ backgroundColor: seg.color }}
                        aria-hidden="true"
                      />
                      <span className="font-medium text-[#172522]">{seg.label}</span>
                    </span>
                    <span className="flex items-center gap-3 tabular-nums">
                      <span className="text-xs text-[#4E5F5A]">{seg.pct}%</span>
                      <span className="font-semibold text-[#122F29]">
                        {formatInr(seg.amountInr)}
                      </span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      </div>
    </div>
  );
}
