"use client";

import * as React from "react";
import dynamic from "next/dynamic";
import { AlertTriangle, LocateFixed, MapPin } from "lucide-react";
import type { Itinerary } from "@/types/roamora";
import { extractMapMarkers, formatInr } from "@/lib/workspaceHelpers";
import { EmptyState } from "@/components/shared/StateViews";
import { cn } from "@/lib/utils";

const WorkspaceMap = dynamic(() => import("@/components/workspace/WorkspaceMap"), {
  ssr: false,
  loading: () => (
    <div className="h-[380px] w-full animate-pulse rounded-2xl bg-[#EAE6DC]" />
  ),
});

interface MapTabProps {
  itinerary: Itinerary | null;
  selectedDay: number;
  onSelectDay: (day: number) => void;
}

export function MapTab({ itinerary, selectedDay, onSelectDay }: MapTabProps) {
  const [filterMode, setFilterMode] = React.useState<"all" | "selected">("all");
  const [fitTrigger, setFitTrigger] = React.useState(0);
  const [tileError, setTileError] = React.useState(false);

  const activeDayFilter = filterMode === "all" ? "all" : selectedDay;
  const markers = React.useMemo(
    () => (itinerary ? extractMapMarkers(itinerary, activeDayFilter) : []),
    [itinerary, activeDayFilter]
  );

  if (!itinerary) {
    return (
      <EmptyState
        title="No itinerary locations yet"
        description="Generate a trip plan to explore stays, attractions, dining, and estimated connections on the map."
      />
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#122F29]/12 bg-white px-4 py-3">
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            aria-pressed={filterMode === "all"}
            onClick={() => setFilterMode("all")}
            className={cn(
              "rounded-full px-3 py-1 text-xs font-semibold transition-colors cursor-pointer",
              filterMode === "all"
                ? "bg-[#122F29] text-[#F6F4EE]"
                : "bg-[#F6F4EE] text-[#172522] hover:bg-[#DCE8DC]"
            )}
          >
            All days
          </button>
          {itinerary.days.map((day) => {
            const isActive = filterMode === "selected" && selectedDay === day.day_number;
            return (
              <button
                key={day.day_number}
                type="button"
                aria-pressed={isActive}
                onClick={() => {
                  onSelectDay(day.day_number);
                  setFilterMode("selected");
                }}
                className={cn(
                  "rounded-full px-3 py-1 text-xs font-semibold transition-colors cursor-pointer",
                  isActive
                    ? "bg-[#122F29] text-[#F6F4EE]"
                    : "bg-[#F6F4EE] text-[#172522] hover:bg-[#DCE8DC]"
                )}
              >
                Day {day.day_number}
              </button>
            );
          })}
        </div>

        <button
          type="button"
          onClick={() => setFitTrigger((c) => c + 1)}
          className="inline-flex items-center gap-1.5 rounded-full border border-[#122F29]/15 bg-[#F6F4EE] px-3 py-1 text-xs font-semibold text-[#122F29] hover:bg-[#DCE8DC] cursor-pointer"
        >
          <LocateFixed className="h-3.5 w-3.5 text-[#164E43]" aria-hidden="true" />
          <span>Fit route</span>
        </button>
      </div>

      {tileError && (
        <div
          role="status"
          className="flex items-center gap-2 rounded-2xl border border-[#C97652]/30 bg-[#FFFBEB] px-4 py-2.5 text-xs text-[#92400E]"
        >
          <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            OpenStreetMap tiles could not load in this network environment. Coordinate list
            below remains available.
          </span>
        </div>
      )}

      {markers.length === 0 ? (
        <EmptyState
          title="No valid map coordinates for this selection"
          description="Some stops do not have verified latitude/longitude coordinates. Switch to All days or inspect the Itinerary tab."
        />
      ) : (
        <div className="rounded-3xl border border-[#122F29]/12 bg-white p-3 space-y-2.5">
          <div className="h-[360px] w-full overflow-hidden rounded-2xl">
            <WorkspaceMap
              markers={markers}
              fitTrigger={fitTrigger}
              onTileError={() => setTileError(true)}
            />
          </div>
          <p className="px-2 text-[11px] text-[#4E5F5A]">
            Dashed lines indicate approximate straight-line geographic connections between
            stops (not live road navigation). Map data &copy; OpenStreetMap contributors.
          </p>
        </div>
      )}

      {/* Accessible coordinate & stop fallback list */}
      <div className="rounded-3xl border border-[#122F29]/12 bg-white p-4">
        <h3 className="font-editorial text-base font-semibold text-[#122F29]">
          Mapped Stops ({markers.length})
        </h3>
        <ul className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
          {markers.map((m, idx) => (
            <li
              key={m.id}
              className="flex items-start justify-between gap-2 rounded-xl bg-[#F6F4EE]/75 px-3 py-2 text-xs"
            >
              <div className="flex items-start gap-2 min-w-0">
                <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#122F29] text-[10px] font-bold text-[#F6F4EE]">
                  {idx + 1}
                </span>
                <div className="min-w-0">
                  <p className="truncate font-semibold text-[#122F29]">{m.title}</p>
                  <p className="text-[11px] text-[#4E5F5A] inline-flex items-center gap-1">
                    <MapPin className="h-3 w-3 text-[#C97652]" aria-hidden="true" />
                    Day {m.dayNumber} · {m.destination}
                  </p>
                </div>
              </div>
              <span className="shrink-0 font-semibold text-[#122F29] tabular-nums">
                {m.costInr === 0 ? "Free" : formatInr(m.costInr)}
              </span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
