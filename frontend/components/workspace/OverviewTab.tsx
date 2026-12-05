"use client";

import Image from "next/image";
import {
  Calendar,
  CheckCircle2,
  CloudSun,
  Compass,
  Info,
  MapPin,
  ShieldCheck,
  Users,
  Wallet,
} from "lucide-react";
import type { Itinerary, TripMemory } from "@/types/roamora";
import { formatInr } from "@/lib/workspaceHelpers";
import { Badge } from "@/components/ui/badge";

interface OverviewTabProps {
  itinerary: Itinerary | null;
  memory: TripMemory | null;
  onSelectTab: (tab: string) => void;
}

function getDestinationHeroImage(destination?: string | null): { src: string; alt: string } {
  const lower = (destination ?? "").toLowerCase();
  if (lower.includes("kochi")) {
    return {
      src: "/destinations/kochi-heritage.webp",
      alt: "Illustrative golden-hour view of Fort Kochi coastline",
    };
  }
  if (lower.includes("munnar")) {
    return {
      src: "/destinations/munnar-tea.webp",
      alt: "Illustrative sunrise over Munnar tea plantations",
    };
  }
  if (lower.includes("alleppey") || lower.includes("alappuzha")) {
    return {
      src: "/destinations/alleppey-backwaters.webp",
      alt: "Illustrative morning view of Alleppey backwaters",
    };
  }
  return {
    src: "/destinations/kerala-hero.webp",
    alt: "Illustrative view of Kerala backwaters and palm canals",
  };
}

export function OverviewTab({ itinerary, memory, onSelectTab }: OverviewTabProps) {
  const req = itinerary?.trip_request ?? memory?.trip_request ?? null;

  if (!itinerary) {
    return (
      <div className="space-y-5">
        <div className="rounded-3xl border border-[#122F29]/12 bg-white p-6">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#DCE8DC] text-[#122F29]">
              <Compass className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h2 className="font-editorial text-xl font-semibold text-[#122F29]">
                Your trip dashboard will appear here
              </h2>
              <p className="text-xs text-[#4E5F5A]">
                Confirm your destination, duration, travelers, and budget in the chat to
                generate a validated itinerary.
              </p>
            </div>
          </div>

          {req && (
            <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-2xl bg-[#F6F4EE] p-3">
                <p className="text-[11px] font-medium text-[#4E5F5A]">Destination</p>
                <p className="mt-1 text-sm font-semibold text-[#122F29]">
                  {req.destination || "Pending"}
                </p>
              </div>
              <div className="rounded-2xl bg-[#F6F4EE] p-3">
                <p className="text-[11px] font-medium text-[#4E5F5A]">Duration</p>
                <p className="mt-1 text-sm font-semibold text-[#122F29]">
                  {req.duration_days ? `${req.duration_days} days` : "Pending"}
                </p>
              </div>
              <div className="rounded-2xl bg-[#F6F4EE] p-3">
                <p className="text-[11px] font-medium text-[#4E5F5A]">Travelers</p>
                <p className="mt-1 text-sm font-semibold text-[#122F29]">
                  {req.adults != null
                    ? `${req.adults} adults${req.children ? `, ${req.children} kids` : ""}`
                    : "Pending"}
                </p>
              </div>
              <div className="rounded-2xl bg-[#F6F4EE] p-3">
                <p className="text-[11px] font-medium text-[#4E5F5A]">Max budget</p>
                <p className="mt-1 text-sm font-semibold text-[#122F29] tabular-nums">
                  {req.budget_inr ? formatInr(req.budget_inr) : "Pending"}
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  }

  const hero = getDestinationHeroImage(itinerary.trip_request.destination);
  const totalTravelers =
    (itinerary.trip_request.adults ?? 0) +
    itinerary.trip_request.children +
    itinerary.trip_request.seniors;
  const weatherNotes = itinerary.days
    .map((d) => ({ day: d.day_number, note: d.weather_note }))
    .filter((x) => Boolean(x.note));

  return (
    <div className="space-y-5">
      {/* Editorial Hero Summary Card */}
      <div className="overflow-hidden rounded-3xl border border-[#122F29]/12 bg-white">
        <div className="relative h-44 w-full bg-[#122F29]">
          <Image
            src={hero.src}
            alt={hero.alt}
            fill
            sizes="(max-width: 1024px) 100vw, 60vw"
            className="object-cover opacity-85"
          />
          <div
            aria-hidden="true"
            className="absolute inset-0 bg-gradient-to-t from-[#122F29] via-[#122F29]/45 to-transparent"
          />
          <div className="absolute bottom-4 left-5 right-5 flex flex-wrap items-end justify-between gap-3 text-[#F6F4EE]">
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#DCE8DC]">
                {itinerary.days.length}-DAY PERSONALIZED PLAN · V{itinerary.version}
              </p>
              <h2 className="font-editorial mt-1 text-2xl font-semibold sm:text-3xl">
                {itinerary.trip_request.destination}
              </h2>
            </div>
            <Badge className="rounded-full border-0 bg-[#DCE8DC] px-3 py-1 text-xs font-semibold capitalize text-[#122F29]">
              {itinerary.variant} variant
            </Badge>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 p-5 sm:grid-cols-4">
          <div className="rounded-2xl bg-[#F6F4EE] p-3.5">
            <div className="flex items-center gap-1.5 text-[11px] font-medium text-[#4E5F5A]">
              <Wallet className="h-3.5 w-3.5 text-[#164E43]" aria-hidden="true" />
              <span>Estimated total</span>
            </div>
            <p className="font-editorial mt-1 text-xl font-semibold text-[#122F29] tabular-nums">
              {formatInr(itinerary.total_estimated_inr)}
            </p>
          </div>

          <div className="rounded-2xl bg-[#F6F4EE] p-3.5">
            <div className="flex items-center gap-1.5 text-[11px] font-medium text-[#4E5F5A]">
              <ShieldCheck className="h-3.5 w-3.5 text-[#164E43]" aria-hidden="true" />
              <span>Remaining buffer</span>
            </div>
            <p className="font-editorial mt-1 text-xl font-semibold text-[#164E43] tabular-nums">
              {formatInr(itinerary.remaining_budget_inr)}
            </p>
          </div>

          <div className="rounded-2xl bg-[#F6F4EE] p-3.5">
            <div className="flex items-center gap-1.5 text-[11px] font-medium text-[#4E5F5A]">
              <Users className="h-3.5 w-3.5 text-[#C97652]" aria-hidden="true" />
              <span>Travelers</span>
            </div>
            <p className="mt-1 text-sm font-semibold text-[#122F29]">
              {totalTravelers} ({itinerary.trip_request.adults ?? 0}A
              {itinerary.trip_request.children ? `, ${itinerary.trip_request.children}C` : ""}
              {itinerary.trip_request.seniors ? `, ${itinerary.trip_request.seniors}S` : ""})
            </p>
          </div>

          <div className="rounded-2xl bg-[#F6F4EE] p-3.5">
            <div className="flex items-center gap-1.5 text-[11px] font-medium text-[#4E5F5A]">
              <MapPin className="h-3.5 w-3.5 text-[#C97652]" aria-hidden="true" />
              <span>Scope</span>
            </div>
            <p className="mt-1 text-sm font-semibold text-[#122F29] capitalize">
              {itinerary.trip_request.departure_city || "Local"} ·{" "}
              {itinerary.trip_request.budget_scope.replace("_", " ")}
            </p>
          </div>
        </div>
      </div>

      {/* Quick navigation cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="rounded-3xl border border-[#122F29]/12 bg-white p-5">
          <div className="flex items-center justify-between">
            <h3 className="font-editorial text-lg font-semibold text-[#122F29]">
              Validation &amp; Highlights
            </h3>
            <span className="inline-flex items-center gap-1 rounded-full bg-[#DCE8DC] px-2.5 py-0.5 text-[11px] font-semibold text-[#122F29]">
              <CheckCircle2 className="h-3 w-3 text-[#164E43]" aria-hidden="true" />
              {itinerary.within_budget ? "Within budget" : itinerary.validation_status}
            </span>
          </div>
          <ul className="mt-3 space-y-1.5 text-xs text-[#4E5F5A]">
            {itinerary.explanations.slice(0, 4).map((exp) => (
              <li key={exp} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-[#164E43] shrink-0" aria-hidden="true" />
                <span>{exp}</span>
              </li>
            ))}
          </ul>
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => onSelectTab("itinerary")}
              className="rounded-full bg-[#122F29] px-3.5 py-1.5 text-xs font-semibold text-[#F6F4EE] hover:bg-[#164E43] cursor-pointer"
            >
              Open day-by-day timeline
            </button>
            <button
              type="button"
              onClick={() => onSelectTab("variants")}
              className="rounded-full border border-[#122F29]/15 px-3.5 py-1.5 text-xs font-semibold text-[#122F29] hover:bg-[#F6F4EE] cursor-pointer"
            >
              Compare variants
            </button>
          </div>
        </div>

        {/* Weather & Data Disclosures */}
        <div className="rounded-3xl border border-[#122F29]/12 bg-white p-5 space-y-4">
          <div>
            <div className="flex items-center gap-2 text-sm font-semibold text-[#122F29]">
              <CloudSun className="h-4 w-4 text-[#C97652]" aria-hidden="true" />
              <span>Weather outlook</span>
            </div>
            {weatherNotes.length > 0 ? (
              <ul className="mt-2 space-y-1 text-xs text-[#4E5F5A]">
                {weatherNotes.slice(0, 3).map((w) => (
                  <li key={w.day}>
                    <strong className="text-[#122F29]">Day {w.day}:</strong> {w.note}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="mt-2 text-xs leading-relaxed text-[#4E5F5A]">
                Live short-range forecast is unavailable or travel dates are outside the
                supported forecast window. Outdoor activities remain scheduled with standard
                seasonal caution.
              </p>
            )}
          </div>

          <div className="border-t border-[#122F29]/10 pt-3">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-[#122F29]">
              <Info className="h-3.5 w-3.5 text-[#164E43]" aria-hidden="true" />
              <span>Pricing &amp; source disclosure</span>
            </div>
            <p className="mt-1 text-[11px] leading-relaxed text-[#4E5F5A]">
              All figures are illustrative estimates in INR (₹) including a contingency buffer,
              not live booking quotes. Sources:{" "}
              {itinerary.source_attribution.length > 0
                ? itinerary.source_attribution.join(", ")
                : "Curated Kerala reference dataset & geographic estimates"}.
            </p>
          </div>
        </div>
      </div>

      {itinerary.feasibility_warnings.length > 0 && (
        <div className="rounded-2xl border border-[#C97652]/35 bg-[#FFFBEB] p-4 text-xs text-[#92400E]">
          <div className="flex items-center gap-2 font-semibold">
            <Calendar className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>Advisory notes</span>
          </div>
          <ul className="mt-1.5 list-disc pl-5 space-y-0.5">
            {itinerary.feasibility_warnings.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
