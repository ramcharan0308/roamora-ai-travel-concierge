"use client";

import { Car, Info } from "lucide-react";
import type { Itinerary } from "@/types/roamora";
import { extractTransportSegments, formatInr } from "@/lib/workspaceHelpers";
import { EmptyState } from "@/components/shared/StateViews";

interface TransportTabProps {
  itinerary: Itinerary | null;
  streaming: boolean;
  onAskAction: (prompt: string) => void;
}

export function TransportTab({
  itinerary,
  streaming,
  onAskAction,
}: TransportTabProps) {
  if (!itinerary) {
    return (
      <EmptyState
        title="No transport segments yet"
        description="Generate an itinerary to inspect intercity transfers and local transport arrangements."
      />
    );
  }

  const segments = extractTransportSegments(itinerary);
  if (segments.length === 0) {
    return (
      <EmptyState
        title="No transport items scheduled"
        description="No dedicated transport legs appear in this itinerary."
      />
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#122F29]/12 bg-white px-5 py-3.5">
        <div>
          <h2 className="font-editorial text-xl font-semibold text-[#122F29]">
            Transportation &amp; Transfers
          </h2>
          <p className="text-xs text-[#4E5F5A]">
            Budget scope:{" "}
            <strong className="text-[#122F29] capitalize">
              {itinerary.trip_request.budget_scope.replace("_", " ")}
            </strong>{" "}
            · Travel times are geographic estimates unless verified by live routing.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={streaming}
            onClick={() => onAskAction("Prefer private transportation.")}
            className="rounded-full border border-[#122F29]/15 bg-[#F6F4EE] px-3 py-1.5 text-xs font-semibold text-[#122F29] hover:bg-[#DCE8DC] disabled:opacity-50 cursor-pointer"
          >
            Prefer private transport
          </button>
          <button
            type="button"
            disabled={streaming}
            onClick={() => onAskAction("Find cheaper transport options.")}
            className="rounded-full border border-[#122F29]/15 bg-[#F6F4EE] px-3 py-1.5 text-xs font-semibold text-[#122F29] hover:bg-[#DCE8DC] disabled:opacity-50 cursor-pointer"
          >
            Find cheaper transport
          </button>
          <button
            type="button"
            disabled={streaming}
            onClick={() => onAskAction("Reduce long transfers between destinations.")}
            className="rounded-full border border-[#122F29]/15 bg-[#F6F4EE] px-3 py-1.5 text-xs font-semibold text-[#122F29] hover:bg-[#DCE8DC] disabled:opacity-50 cursor-pointer"
          >
            Reduce long transfers
          </button>
        </div>
      </div>

      <div className="space-y-3">
        {segments.map((seg) => (
          <article
            key={`${seg.dayNumber}-${seg.itemId}`}
            className="rounded-2xl border border-[#122F29]/12 bg-white p-4 space-y-2.5"
          >
            <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-start">
              <div className="flex items-start gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#C97652]/15 text-[#9A4E2E]">
                  <Car className="h-4 w-4" aria-hidden="true" />
                </div>
                <div>
                  <div className="flex flex-wrap items-center gap-2 text-[11px] text-[#4E5F5A]">
                    <span className="font-semibold text-[#122F29]">Day {seg.dayNumber}</span>
                    <span>·</span>
                    <span className="rounded-full bg-[#F6F4EE] px-2 py-0.5 font-medium text-[#122F29]">
                      {seg.scopeLabel}
                    </span>
                    <span className="rounded-full bg-[#DCE8DC] px-2 py-0.5 font-medium text-[#122F29]">
                      {seg.modeLabel}
                    </span>
                  </div>
                  <h3 className="mt-1 text-base font-semibold text-[#122F29]">{seg.title}</h3>
                  <p className="text-xs text-[#4E5F5A]">
                    {seg.startTime}–{seg.endTime} · {seg.destination}
                  </p>
                </div>
              </div>

              <div className="text-left sm:text-right">
                <p className="font-editorial text-lg font-semibold text-[#122F29] tabular-nums">
                  {formatInr(seg.subtotalInr)}
                </p>
                <p className="text-[10px] text-[#4E5F5A]">
                  {seg.quantity} × {seg.pricingUnit.replace("_", " ")}
                </p>
              </div>
            </div>

            {seg.explanation && (
              <p className="text-xs leading-relaxed text-[#4E5F5A]">{seg.explanation}</p>
            )}

            <p className="flex items-center gap-1.5 text-[11px] text-[#4E5F5A]">
              <Info className="h-3.5 w-3.5 text-[#164E43]" aria-hidden="true" />
              <span className="capitalize">
                {seg.priceConfidence} estimate · Geographic transfer estimate
              </span>
            </p>
          </article>
        ))}
      </div>
    </div>
  );
}
