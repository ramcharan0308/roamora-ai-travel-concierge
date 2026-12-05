"use client";

import * as React from "react";
import {
  BedDouble,
  Car,
  Clock,
  Compass,
  Utensils,
} from "lucide-react";
import type { Itinerary, ScheduledItem } from "@/types/roamora";
import { formatInr } from "@/lib/workspaceHelpers";
import { EmptyState } from "@/components/shared/StateViews";
import { cn } from "@/lib/utils";

interface ItineraryTabProps {
  itinerary: Itinerary | null;
  selectedDay: number;
  onSelectDay: (day: number) => void;
}

function getCategoryMeta(category: ScheduledItem["category"]) {
  switch (category) {
    case "accommodation":
      return { label: "Stay", icon: BedDouble, badge: "bg-[#122F29] text-[#F6F4EE]" };
    case "intercity_transport":
      return { label: "Intercity", icon: Car, badge: "bg-[#C97652]/15 text-[#9A4E2E]" };
    case "local_transport":
      return { label: "Local Transport", icon: Car, badge: "bg-[#C97652]/15 text-[#9A4E2E]" };
    case "dining":
      return { label: "Dining", icon: Utensils, badge: "bg-[#DCE8DC] text-[#122F29]" };
    default:
      return { label: "Activity", icon: Compass, badge: "bg-[#164E43]/12 text-[#164E43]" };
  }
}

export function ItineraryTab({
  itinerary,
  selectedDay,
  onSelectDay,
}: ItineraryTabProps) {
  if (!itinerary || itinerary.days.length === 0) {
    return (
      <EmptyState
        title="No itinerary generated yet"
        description="Once you share your trip details in the chat, your day-by-day schedule will appear here."
      />
    );
  }

  const activeDay =
    itinerary.days.find((d) => d.day_number === selectedDay) ?? itinerary.days[0];

  return (
    <div className="space-y-5">
      {/* Day Selector Pills */}
      <div className="rounded-3xl border border-[#122F29]/12 bg-white p-5">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-medium text-[#4E5F5A]">
              {itinerary.days.length}-Day Schedule · {activeDay.primary_destination}
              {activeDay.date_label ? ` · ${activeDay.date_label}` : ""}
            </p>
            <h2 className="font-editorial mt-0.5 text-2xl font-semibold text-[#122F29]">
              Day {activeDay.day_number}: {activeDay.primary_destination}
            </h2>
          </div>

          <div className="text-left sm:text-right">
            <p className="text-[11px] font-medium text-[#4E5F5A]">Day subtotal</p>
            <p className="font-editorial text-xl font-semibold text-[#122F29] tabular-nums">
              {formatInr(activeDay.day_total_inr)}
            </p>
          </div>
        </div>

        <div
          role="group"
          aria-label="Itinerary day selector"
          className="mt-4 flex flex-wrap items-center gap-2"
        >
          {itinerary.days.map((day) => {
            const isActive = day.day_number === activeDay.day_number;
            return (
              <button
                key={day.day_number}
                type="button"
                aria-pressed={isActive}
                onClick={() => onSelectDay(day.day_number)}
                className={cn(
                  "flex h-10 min-w-[2.5rem] items-center justify-center rounded-full px-3 text-xs font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer",
                  isActive
                    ? "bg-[#122F29] text-[#F6F4EE] ring-2 ring-[#C97652] ring-offset-2"
                    : "border border-[#122F29]/15 bg-[#F6F4EE] text-[#172522] hover:bg-[#DCE8DC]"
                )}
              >
                Day {day.day_number}
              </button>
            );
          })}
        </div>

        {activeDay.weather_note && (
          <p className="mt-3 rounded-xl bg-[#F6F4EE] px-3.5 py-2 text-xs text-[#4E5F5A]">
            {activeDay.weather_note}
          </p>
        )}
      </div>

      {/* Time-stamped Activity Rows */}
      <ol className="space-y-3">
        {activeDay.items.map((item) => {
          const meta = getCategoryMeta(item.category);
          const Icon = meta.icon;
          return (
            <li
              key={item.item_id}
              className="rounded-2xl border border-[#122F29]/12 bg-white p-4 transition-shadow hover:shadow-xs"
            >
              <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div className="flex items-start gap-3.5 min-w-0">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#F6F4EE] text-[#122F29]">
                    <Icon className="h-4 w-4" aria-hidden="true" />
                  </div>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="inline-flex items-center gap-1 font-mono text-xs font-medium text-[#4E5F5A] tabular-nums">
                        <Clock className="h-3 w-3 text-[#C97652]" aria-hidden="true" />
                        {item.start_time || "—"}–{item.end_time || "—"}
                      </span>
                      <span
                        className={cn(
                          "rounded-full px-2.5 py-0.5 text-[10px] font-semibold",
                          meta.badge
                        )}
                      >
                        {meta.label}
                      </span>
                      <span className="text-[11px] text-[#4E5F5A]">
                        {item.destination}
                      </span>
                    </div>

                    <h3 className="mt-1 text-base font-semibold text-[#122F29]">
                      {item.title}
                    </h3>

                    {item.explanation && (
                      <p className="mt-1 text-xs leading-relaxed text-[#4E5F5A]">
                        {item.explanation}
                      </p>
                    )}

                    {item.travel_duration_from_prev_min != null &&
                      item.travel_duration_from_prev_min > 0 && (
                        <p className="mt-1.5 text-[11px] text-[#4E5F5A]">
                          Est. travel from previous stop: ~{item.travel_duration_from_prev_min} min
                          {item.route_method ? ` (${item.route_method})` : ""}
                        </p>
                      )}
                  </div>
                </div>

                <div className="shrink-0 text-left sm:text-right">
                  <p className="font-editorial text-lg font-semibold text-[#122F29] tabular-nums">
                    {item.cost_item.subtotal_inr === 0
                      ? "Free"
                      : formatInr(item.cost_item.subtotal_inr)}
                  </p>
                  <p className="text-[10px] text-[#4E5F5A] capitalize">
                    {item.cost_item.price_confidence} est.
                  </p>
                </div>
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
