"use client";

import { useState } from "react";
import { MapPin, MessageSquare, ShieldCheck, Wallet } from "lucide-react";
import { SectionHeading } from "@/components/shared/SectionHeading";
import { SAMPLE_KERALA_PREVIEW } from "@/lib/sampleItinerary";
import { cn } from "@/lib/utils";

function formatInr(amount: number): string {
  return `₹${amount.toLocaleString("en-IN")}`;
}

export function ProductPreview() {
  const [selectedDayNum, setSelectedDayNum] = useState(1);
  const activeDay =
    SAMPLE_KERALA_PREVIEW.days.find((d) => d.day === selectedDayNum) ??
    SAMPLE_KERALA_PREVIEW.days[0];

  // SVG donut geometry (circumference = 2 * pi * 42 ≈ 263.89)
  const radius = 42;
  const circumference = 2 * Math.PI * radius;
  const donutSegments = SAMPLE_KERALA_PREVIEW.categories.reduce<
    Array<{
      label: string;
      color: string;
      strokeLength: number;
      offset: number;
      nextPct: number;
    }>
  >((acc, cat) => {
    const startPct = acc.length > 0 ? acc[acc.length - 1].nextPct : 0;
    const strokeLength = (cat.pct / 100) * circumference;
    const offset = -((startPct / 100) * circumference);
    acc.push({
      label: cat.label,
      color: cat.color,
      strokeLength,
      offset,
      nextPct: startPct + cat.pct,
    });
    return acc;
  }, []);

  return (
    <section
      aria-labelledby="preview-heading"
      className="border-y border-[#122F29]/10 bg-[#EFECE3]/70 py-16 sm:py-24"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
          <SectionHeading
            eyebrow="WORKSPACE PREVIEW"
            title="Everything from conversation to cost breakdown, side by side."
            description="See how Roamora turns a natural-language request into day-by-day stops, checked local transport, and a transparent budget."
          />
          <span className="inline-flex w-fit items-center gap-1.5 rounded-full border border-[#122F29]/15 bg-white px-3.5 py-1.5 text-xs font-medium text-[#122F29]">
            <ShieldCheck className="h-3.5 w-3.5 text-[#164E43]" aria-hidden="true" />
            <span>Illustrative example · Verified ₹50,000 demo</span>
          </span>
        </div>

        {/* 3-column bento preview inspired by the travel workspace reference */}
        <div className="mt-10 grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Left column: Conversation & Context */}
          <div className="flex flex-col justify-between rounded-3xl border border-[#122F29]/12 bg-white p-5 sm:p-6 lg:col-span-4">
            <div>
              <div className="flex items-center justify-between border-b border-[#122F29]/10 pb-3.5">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#164E43]">
                  <MessageSquare className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Concierge Thread</span>
                </div>
                <span className="rounded-full bg-[#DCE8DC] px-2.5 py-0.5 text-[11px] font-semibold text-[#122F29]">
                  Balanced
                </span>
              </div>

              <div className="mt-4 space-y-3 text-sm">
                <div className="ml-6 rounded-2xl rounded-tr-sm bg-[#122F29] px-4 py-3 text-[#F6F4EE]">
                  Plan a 5-day family trip to Kerala under ₹50,000 for 2 adults and 2 kids.
                </div>
                <div className="mr-4 rounded-2xl rounded-tl-sm border border-[#122F29]/10 bg-[#F6F4EE] px-4 py-3 text-[#172522]">
                  <p className="font-semibold text-[#122F29]">
                    Kerala Family Circuit Ready
                  </p>
                  <p className="mt-1 text-xs leading-relaxed text-[#4E5F5A]">
                    Balanced Kochi → Munnar → Alleppey route for 4 travelers with 2 rooms per
                    night, private AC transfers, and a ₹3,255 contingency buffer.
                  </p>
                </div>
                <div className="ml-6 rounded-2xl rounded-tr-sm bg-[#122F29] px-4 py-3 text-[#F6F4EE]">
                  Keep Day 3 relaxed for the kids.
                </div>
              </div>
            </div>

            <div className="mt-5 rounded-2xl border border-[#122F29]/10 bg-[#F6F4EE] px-4 py-3 text-xs text-[#4E5F5A]">
              Saved preference: <strong className="text-[#122F29]">Relaxed family pacing</strong> ·{" "}
              <strong className="text-[#122F29]">Kochi round-trip</strong>
            </div>
          </div>

          {/* Center column: Day pills + time-stamped itinerary */}
          <div className="flex flex-col rounded-3xl border border-[#122F29]/12 bg-white p-5 sm:p-6 lg:col-span-4">
            <div className="flex items-center justify-between gap-2">
              <div>
                <p className="text-xs font-medium text-[#4E5F5A]">
                  {SAMPLE_KERALA_PREVIEW.subtitle}
                </p>
                <h3 className="font-editorial text-xl font-semibold text-[#122F29]">
                  {SAMPLE_KERALA_PREVIEW.title}
                </h3>
              </div>
              <span className="inline-flex items-center gap-1 rounded-full bg-[#DCE8DC] px-2.5 py-1 text-xs font-semibold text-[#122F29]">
                <MapPin className="h-3 w-3 text-[#164E43]" aria-hidden="true" />
                {activeDay.location}
              </span>
            </div>

            {/* Interactive Day selector pills */}
            <div
              role="group"
              aria-label="Preview itinerary day selector"
              className="mt-4 flex items-center gap-2"
            >
              {SAMPLE_KERALA_PREVIEW.days.map((day) => {
                const isActive = day.day === activeDay.day;
                return (
                  <button
                    key={day.day}
                    type="button"
                    aria-pressed={isActive}
                    onClick={() => setSelectedDayNum(day.day)}
                    className={cn(
                      "flex h-9 w-9 items-center justify-center rounded-full text-xs font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#164E43] cursor-pointer",
                      isActive
                        ? "bg-[#122F29] text-[#F6F4EE] ring-2 ring-[#C97652] ring-offset-2"
                        : "border border-[#122F29]/15 bg-[#F6F4EE] text-[#172522] hover:bg-[#DCE8DC]"
                    )}
                  >
                    {day.day}
                  </button>
                );
              })}
            </div>

            <p className="mt-3 text-xs font-medium text-[#4E5F5A]">
              Day {activeDay.day}: {activeDay.summary}
            </p>

            {/* Time-stamped rows */}
            <ul className="mt-3 space-y-2.5">
              {activeDay.stops.map((stop) => (
                <li
                  key={`${activeDay.day}-${stop.time}-${stop.title}`}
                  className="flex items-center justify-between gap-3 rounded-2xl border border-[#122F29]/8 bg-[#F6F4EE]/75 px-3.5 py-2.5 text-xs"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <span className="font-mono text-[11px] font-medium text-[#4E5F5A] tabular-nums shrink-0">
                      {stop.time}
                    </span>
                    <span className="truncate font-medium text-[#172522]">
                      {stop.title}
                    </span>
                  </div>
                  <span className="shrink-0 font-semibold text-[#122F29] tabular-nums">
                    {stop.costInr === 0 ? "Free" : formatInr(stop.costInr)}
                  </span>
                </li>
              ))}
            </ul>
          </div>

          {/* Right column: Budget Donut + Category Legend */}
          <div className="flex flex-col justify-between rounded-3xl border border-[#122F29]/12 bg-white p-5 sm:p-6 lg:col-span-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Wallet className="h-4 w-4 text-[#164E43]" aria-hidden="true" />
                <h3 className="font-editorial text-lg font-semibold text-[#122F29]">
                  Budget Details
                </h3>
              </div>
              <span className="rounded-full bg-[#DCE8DC] px-2.5 py-0.5 text-xs font-semibold text-[#122F29]">
                Within ₹50,000
              </span>
            </div>

            <div className="my-5 flex items-center gap-5">
              <div className="relative h-32 w-32 shrink-0">
                <svg viewBox="0 0 110 110" className="h-full w-full -rotate-90" aria-hidden="true">
                  {donutSegments.map((seg) => (
                    <circle
                      key={seg.label}
                      cx="55"
                      cy="55"
                      r={radius}
                      fill="none"
                      stroke={seg.color}
                      strokeWidth="13"
                      strokeDasharray={`${seg.strokeLength} ${circumference}`}
                      strokeDashoffset={seg.offset}
                    />
                  ))}
                </svg>
                <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                  <span className="text-[10px] font-medium uppercase tracking-wider text-[#4E5F5A]">
                    5-Day Est.
                  </span>
                  <span className="font-editorial text-lg font-semibold text-[#122F29] tabular-nums">
                    {formatInr(SAMPLE_KERALA_PREVIEW.totalEstimatedInr)}
                  </span>
                </div>
              </div>

              <ul className="flex-1 space-y-2 text-xs">
                {SAMPLE_KERALA_PREVIEW.categories.map((cat) => (
                  <li key={cat.label} className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-2 text-[#172522]">
                      <span
                        className="h-2.5 w-2.5 rounded-full shrink-0"
                        style={{ backgroundColor: cat.color }}
                        aria-hidden="true"
                      />
                      <span>{cat.label}</span>
                    </span>
                    <span className="font-semibold text-[#122F29] tabular-nums">
                      {formatInr(cat.amountInr)}
                    </span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-2xl bg-[#122F29] px-4 py-3 text-xs text-[#F6F4EE] flex items-center justify-between">
              <span>Remaining budget buffer</span>
              <strong className="text-sm font-semibold text-[#DCE8DC] tabular-nums">
                {formatInr(SAMPLE_KERALA_PREVIEW.remainingBudgetInr)}
              </strong>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
