"use client";

import { BedDouble, Info, MapPin } from "lucide-react";
import type { Itinerary } from "@/types/roamora";
import { extractStayGroups, formatInr } from "@/lib/workspaceHelpers";
import { EmptyState } from "@/components/shared/StateViews";

interface StaysTabProps {
  itinerary: Itinerary | null;
  streaming: boolean;
  onAskAction: (prompt: string) => void;
}

export function StaysTab({ itinerary, streaming, onAskAction }: StaysTabProps) {
  if (!itinerary) {
    return (
      <EmptyState
        title="No accommodations selected yet"
        description="Generate an itinerary first to review stays, room counts, and nightly estimates."
      />
    );
  }

  const stays = extractStayGroups(itinerary);
  if (stays.length === 0) {
    return (
      <EmptyState
        title="No overnight stays in this itinerary"
        description="This itinerary does not include overnight accommodation items."
      />
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#122F29]/12 bg-white px-5 py-3.5">
        <div>
          <h2 className="font-editorial text-xl font-semibold text-[#122F29]">
            Planned Stays
          </h2>
          <p className="text-xs text-[#4E5F5A]">
            Grouped by property across nights · Illustrative reference rates (not live booking inventory).
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={streaming}
            onClick={() => onAskAction("Find a cheaper hotel.")}
            className="rounded-full border border-[#122F29]/15 bg-[#F6F4EE] px-3.5 py-1.5 text-xs font-semibold text-[#122F29] hover:bg-[#DCE8DC] disabled:opacity-50 cursor-pointer"
          >
            Find a cheaper stay
          </button>
          <button
            type="button"
            disabled={streaming}
            onClick={() => onAskAction("Prefer more comfortable accommodation.")}
            className="rounded-full border border-[#122F29]/15 bg-[#F6F4EE] px-3.5 py-1.5 text-xs font-semibold text-[#122F29] hover:bg-[#DCE8DC] disabled:opacity-50 cursor-pointer"
          >
            Prefer more comfort
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4">
        {stays.map((stay) => (
          <article
            key={`${stay.candidateId}-${stay.destination}`}
            className="rounded-3xl border border-[#122F29]/12 bg-white p-5 space-y-3"
          >
            <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
              <div className="flex items-start gap-3">
                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-[#122F29] text-[#F6F4EE]">
                  <BedDouble className="h-5 w-5" aria-hidden="true" />
                </div>
                <div>
                  <div className="flex items-center gap-2 text-xs text-[#4E5F5A]">
                    <MapPin className="h-3.5 w-3.5 text-[#C97652]" aria-hidden="true" />
                    <span>{stay.destination}</span>
                    <span>·</span>
                    <span>
                      {stay.nightCount} {stay.nightCount === 1 ? "night" : "nights"} (Day{" "}
                      {stay.nights.join(", ")})
                    </span>
                  </div>
                  <h3 className="font-editorial mt-1 text-xl font-semibold text-[#122F29]">
                    {stay.title}
                  </h3>
                </div>
              </div>

              <div className="text-left sm:text-right">
                <p className="font-editorial text-xl font-semibold text-[#122F29] tabular-nums">
                  {formatInr(stay.totalInr)}
                </p>
                <p className="text-[11px] text-[#4E5F5A] tabular-nums">
                  {stay.rooms} {stay.rooms === 1 ? "room" : "rooms"} ·{" "}
                  {stay.unitPriceInr != null ? `${formatInr(stay.unitPriceInr)}/room/night` : "Est."}
                </p>
              </div>
            </div>

            {stay.explanation && (
              <p className="text-xs leading-relaxed text-[#4E5F5A]">{stay.explanation}</p>
            )}

            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#122F29]/10 pt-3 text-[11px] text-[#4E5F5A]">
              <span className="inline-flex items-center gap-1.5">
                <Info className="h-3.5 w-3.5 text-[#164E43]" aria-hidden="true" />
                <span className="capitalize">
                  {stay.priceConfidence} confidence · Reference catalog profile
                </span>
              </span>
              <button
                type="button"
                disabled={streaming}
                onClick={() => onAskAction(`Tell me more about ${stay.title} in ${stay.destination}.`)}
                className="font-semibold text-[#122F29] hover:underline cursor-pointer"
              >
                Ask about this stay
              </button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
