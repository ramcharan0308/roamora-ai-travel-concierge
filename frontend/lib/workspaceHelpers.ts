import type {
  Itinerary,
  ScheduledItem,
  TripMemory,
} from "@/types/roamora";

export interface StayGroup {
  candidateId: string;
  title: string;
  destination: string;
  nights: number[];
  nightCount: number;
  rooms: number;
  unitPriceInr: number | null;
  totalInr: number;
  priceConfidence: string;
  assumptions: string[];
  explanation: string | null;
}

export interface TransportSegment {
  itemId: string;
  candidateId: string;
  dayNumber: number;
  title: string;
  destination: string;
  startTime: string;
  endTime: string;
  modeLabel: string;
  scopeLabel: "Intercity Transfer" | "Local Transport";
  quantity: number;
  pricingUnit: string;
  subtotalInr: number | null;
  priceConfidence: string;
  assumptions: string[];
  explanation: string | null;
}

export interface BudgetReconciliation {
  reconciled: boolean;
  accommodationInr: number;
  transportInr: number;
  diningInr: number;
  activitiesInr: number;
  contingencyInr: number;
  computedSumInr: number;
  totalEstimatedInr: number;
  maxBudgetInr: number | null;
  remainingBudgetInr: number | null;
  utilizationPct: number | null;
  segments: Array<{
    key: string;
    label: string;
    amountInr: number;
    pct: number;
    color: string;
  }>;
}

export interface MapMarkerItem {
  id: string;
  dayNumber: number;
  category: ScheduledItem["category"];
  title: string;
  destination: string;
  startTime: string;
  endTime: string;
  lat: number;
  lon: number;
  costInr: number | null;
  explanation: string | null;
}

export function formatInr(amount: number | null | undefined): string {
  if (amount == null || !Number.isFinite(amount)) return "Unknown";
  return `₹${Math.round(amount).toLocaleString("en-IN")}`;
}

export function extractStayGroups(itinerary: Itinerary): StayGroup[] {
  const groups = new Map<string, StayGroup>();
  const countedCostKeys = new Set<string>();

  for (const day of itinerary.days) {
    for (const item of day.items) {
      if (item.category !== "accommodation") continue;
      const key = `${item.candidate_id}::${item.destination}`;
      const costKey = `${item.item_id}::${day.day_number}`;

      const existing = groups.get(key);
      const subtotal = item.cost_item.subtotal_inr ?? 0;

      if (!existing) {
        countedCostKeys.add(costKey);
        groups.set(key, {
          candidateId: item.candidate_id,
          title: item.title,
          destination: item.destination,
          nights: [day.day_number],
          nightCount: 1,
          rooms: item.cost_item.quantity || 1,
          unitPriceInr: item.cost_item.unit_price_inr,
          totalInr: subtotal,
          priceConfidence: item.cost_item.price_confidence,
          assumptions: item.cost_item.assumptions ?? [],
          explanation: item.explanation ?? null,
        });
      } else {
        if (!existing.nights.includes(day.day_number)) {
          existing.nights.push(day.day_number);
          existing.nightCount = existing.nights.length;
        }
        if (!countedCostKeys.has(costKey)) {
          countedCostKeys.add(costKey);
          existing.totalInr += subtotal;
        }
      }
    }
  }

  return Array.from(groups.values());
}

export function extractTransportSegments(itinerary: Itinerary): TransportSegment[] {
  const segments: TransportSegment[] = [];

  for (const day of itinerary.days) {
    for (const item of day.items) {
      if (item.category !== "local_transport" && item.category !== "intercity_transport") continue;
      const lower = item.title.toLowerCase();
      let modeLabel = "Regional Transfer";
      if (lower.includes("cab") || lower.includes("sedan") || lower.includes("innova") || lower.includes("suv") || lower.includes("private")) {
        modeLabel = "Private Vehicle";
      } else if (lower.includes("train") || lower.includes("rail")) {
        modeLabel = "Train";
      } else if (lower.includes("bus") || lower.includes("ksrtc") || lower.includes("shared")) {
        modeLabel = "Shared / Public";
      } else if (lower.includes("auto") || lower.includes("tuk") || lower.includes("local")) {
        modeLabel = "Local Cab / Auto";
      } else if (lower.includes("walk")) {
        modeLabel = "Walking";
      }

      const isIntercity = item.category === "intercity_transport";

      segments.push({
        itemId: item.item_id,
        candidateId: item.candidate_id,
        dayNumber: day.day_number,
        title: item.title,
        destination: item.destination,
        startTime: item.start_time,
        endTime: item.end_time,
        modeLabel,
        scopeLabel: isIntercity ? "Intercity Transfer" : "Local Transport",
        quantity: item.cost_item.quantity,
        pricingUnit: item.cost_item.pricing_unit,
        subtotalInr: item.cost_item.subtotal_inr,
        priceConfidence: item.cost_item.price_confidence,
        assumptions: item.cost_item.assumptions ?? [],
        explanation: item.explanation ?? null,
      });
    }
  }

  return segments;
}

export function reconcileBudget(itinerary: Itinerary): BudgetReconciliation {
  const c = itinerary.category_totals;
  const computedSum =
    c.accommodation_inr +
    c.transport_inr +
    c.dining_inr +
    c.activities_inr +
    itinerary.contingency_inr;

  const reconciled = computedSum === itinerary.total_estimated_inr;
  const total = itinerary.total_estimated_inr;
  const maxBudget = itinerary.max_budget_inr ?? null;
  const remaining = itinerary.remaining_budget_inr ?? (maxBudget != null ? maxBudget - total : null);
  const utilizationPct =
    maxBudget != null && maxBudget > 0 ? Math.min(100, Math.round((total / maxBudget) * 100)) : null;

  const rawSegments = [
    { key: "accommodation", label: "Stays", amountInr: c.accommodation_inr, color: "#122F29" },
    { key: "transport", label: "Transport", amountInr: c.transport_inr, color: "#C97652" },
    { key: "activities", label: "Activities", amountInr: c.activities_inr, color: "#164E43" },
    { key: "dining", label: "Meals", amountInr: c.dining_inr, color: "#8BA88E" },
    { key: "contingency", label: "Contingency", amountInr: itinerary.contingency_inr, color: "#D8CFC0" },
  ];

  const segments = rawSegments.map((seg) => ({
    ...seg,
    pct: total > 0 ? Math.round((seg.amountInr / total) * 1000) / 10 : 0,
  }));

  return {
    reconciled,
    accommodationInr: c.accommodation_inr,
    transportInr: c.transport_inr,
    diningInr: c.dining_inr,
    activitiesInr: c.activities_inr,
    contingencyInr: itinerary.contingency_inr,
    computedSumInr: computedSum,
    totalEstimatedInr: total,
    maxBudgetInr: maxBudget,
    remainingBudgetInr: remaining,
    utilizationPct,
    segments,
  };
}

export function extractMapMarkers(
  itinerary: Itinerary,
  dayFilter: number | "all" = "all"
): MapMarkerItem[] {
  const seen = new Set<string>();
  const markers: MapMarkerItem[] = [];

  for (const day of itinerary.days) {
    if (dayFilter !== "all" && day.day_number !== dayFilter) continue;
    for (const item of day.items) {
      if (
        !Number.isFinite(item.lat) ||
        !Number.isFinite(item.lon) ||
        (item.lat === 0 && item.lon === 0)
      ) {
        continue;
      }
      const dedupeKey = `${day.day_number}:${item.candidate_id}:${item.item_id}`;
      if (seen.has(dedupeKey)) continue;
      seen.add(dedupeKey);

      markers.push({
        id: dedupeKey,
        dayNumber: day.day_number,
        category: item.category,
        title: item.title,
        destination: item.destination,
        startTime: item.start_time,
        endTime: item.end_time,
        lat: item.lat,
        lon: item.lon,
        costInr: item.cost_item.subtotal_inr,
        explanation: item.explanation ?? null,
      });
    }
  }

  return markers;
}

const STEP_LABELS: Record<string, string> = {
  context: "Understanding your trip",
  extract_intent: "Understanding your trip",
  clarify_or_confirm: "Checking trip requirements",
  planning: "Researching options & building plan",
  retrieve_candidates: "Researching stays, dining & activities",
  check_weather: "Checking weather outlook",
  solve_budget: "Validating estimated expenses",
  generate_variants: "Comparing budget, balanced & comfort options",
  narrate_response: "Preparing your travel plan",
};

export function mapStatusStepToLabel(step: string, fallbackMessage?: string): string {
  return STEP_LABELS[step] ?? fallbackMessage ?? "Working on your travel plan";
}

export function deriveContextualActions(
  itinerary: Itinerary | null,
  memory: TripMemory | null
): string[] {
  if (!itinerary) {
    return [
      "Plan a 5-day family trip to Kerala under ₹50,000.",
      "Two adults and two children aged 8 and 11, starting in Kochi.",
    ];
  }

  const actions: string[] = ["Find a cheaper hotel."];

  if (itinerary.days.length >= 3) {
    actions.push("Make day 3 more relaxed.");
  } else if (itinerary.days.length >= 2) {
    actions.push("Make day 2 more relaxed.");
  }

  actions.push("How much are we spending on transport?");

  const hasHouseboat = itinerary.days.some((d) =>
    d.items.some((i) => i.title.toLowerCase().includes("houseboat"))
  );
  const alreadyRejectedHouseboat = memory?.rejected_candidates?.some((r) =>
    r.toLowerCase().includes("houseboat")
  );
  if (hasHouseboat && !alreadyRejectedHouseboat) {
    actions.push("Do not include the houseboat.");
  } else {
    actions.push("Prefer private transportation.");
  }

  return actions;
}

export function formatTripSummaryText(
  itinerary: Itinerary,
  title: string
): string {
  const req = itinerary.trip_request;
  const totalTravelers = (req.adults ?? 0) + req.children + req.seniors;
  const stays = extractStayGroups(itinerary);
  const transports = extractTransportSegments(itinerary);

  const lines: string[] = [
    `${title} — Roamora Travel Plan (v${itinerary.version}, ${itinerary.variant})`,
    `Destination: ${req.destination} | Duration: ${itinerary.days.length} days | Travelers: ${totalTravelers}`,
    `Estimated Total: ${formatInr(itinerary.total_estimated_inr)} | Remaining Buffer: ${formatInr(itinerary.remaining_budget_inr)}`,
    "",
    "Day-by-Day Highlights:",
  ];

  for (const day of itinerary.days) {
    const acts = day.items
      .filter((i) => i.category === "activity")
      .map((i) => i.title)
      .join(", ");
    lines.push(
      `- Day ${day.day_number} (${day.primary_destination}): ${acts || "Travel & rest"} (${formatInr(day.day_total_inr)})`
    );
  }

  if (stays.length > 0) {
    lines.push("", "Stays:");
    for (const s of stays) {
      lines.push(`- ${s.title} (${s.destination}, ${s.nightCount} nights, ${s.rooms} rooms): ${formatInr(s.totalInr)}`);
    }
  }

  if (transports.length > 0) {
    lines.push("", "Transport:");
    for (const t of transports) {
      lines.push(`- Day ${t.dayNumber}: ${t.title} (${formatInr(t.subtotalInr)})`);
    }
  }

  lines.push(
    "",
    "Disclaimer: Prices are indicative planning estimates in INR (including contingency), not live booking quotes."
  );

  return lines.join("\n");
}
