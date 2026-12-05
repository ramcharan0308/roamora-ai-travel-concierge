import test from "node:test";
import assert from "node:assert/strict";
import { parseSSEBlock } from "../lib/chatApi.ts";
import {
  deriveContextualActions,
  extractMapMarkers,
  extractStayGroups,
  extractTransportSegments,
  formatTripSummaryText,
  mapStatusStepToLabel,
  reconcileBudget,
} from "../lib/workspaceHelpers.ts";
import type { Itinerary } from "../types/roamora.ts";

const SAMPLE_ITINERARY: Itinerary = {
  itinerary_id: "itin-balanced-001",
  version: 1,
  session_id: "sess-1",
  variant: "balanced",
  trip_request: {
    destination: "Kerala",
    departure_city: "Kochi",
    duration_days: 3,
    adults: 2,
    children: 2,
    child_ages: [8, 11],
    seniors: 0,
    budget_inr: 50000,
    budget_scope: "destination_only",
    interests: ["nature", "culture"],
    pace: "moderate",
    accommodation_preferences: [],
    transport_preferences: [],
    dietary_restrictions: [],
    mobility_requirements: [],
    must_visit: [],
    excluded_places: [],
    explicit_assumptions: [],
    clarification_needed: [],
  },
  days: [
    {
      day_number: 1,
      primary_destination: "Kochi",
      items: [
        {
          item_id: "i1",
          candidate_id: "stay-kochi-1",
          category: "accommodation",
          title: "Fort Kochi Courtyard Stay",
          destination: "Kochi",
          start_time: "19:00",
          end_time: "22:00",
          lat: 9.9658,
          lon: 76.2421,
          cost_item: {
            candidate_id: "stay-kochi-1",
            label: "Fort Kochi Courtyard Stay",
            category: "accommodation",
            pricing_unit: "per_room_per_night",
            unit_price_inr: 2200,
            quantity: 2,
            subtotal_inr: 4400,
            price_confidence: "verified",
            assumptions: ["2 rooms"],
          },
        },
        {
          item_id: "i2",
          candidate_id: "trans-1",
          category: "intercity_transport",
          title: "Kochi to Munnar Private AC Cab Transfer",
          destination: "Munnar",
          start_time: "08:30",
          end_time: "12:30",
          lat: 10.0889,
          lon: 77.0595,
          cost_item: {
            candidate_id: "trans-1",
            label: "Private Cab",
            category: "intercity_transport",
            pricing_unit: "per_trip",
            unit_price_inr: 3200,
            quantity: 1,
            subtotal_inr: 3200,
            price_confidence: "estimated",
            assumptions: [],
          },
        },
      ],
      day_total_inr: 7600,
    },
    {
      day_number: 2,
      primary_destination: "Munnar",
      items: [
        {
          item_id: "i3",
          candidate_id: "stay-kochi-1",
          category: "accommodation",
          title: "Fort Kochi Courtyard Stay",
          destination: "Kochi",
          start_time: "19:00",
          end_time: "22:00",
          lat: 9.9658,
          lon: 76.2421,
          cost_item: {
            candidate_id: "stay-kochi-1",
            label: "Fort Kochi Courtyard Stay",
            category: "accommodation",
            pricing_unit: "per_room_per_night",
            unit_price_inr: 2200,
            quantity: 2,
            subtotal_inr: 4400,
            price_confidence: "verified",
            assumptions: [],
          },
        },
        {
          item_id: "i4",
          candidate_id: "bad-coords",
          category: "activity",
          title: "Unmapped Stop",
          destination: "Munnar",
          start_time: "10:00",
          end_time: "12:00",
          lat: 0,
          lon: 0,
          cost_item: {
            candidate_id: "bad-coords",
            label: "Unmapped Stop",
            category: "activity",
            pricing_unit: "per_person",
            unit_price_inr: 500,
            quantity: 4,
            subtotal_inr: 2000,
            price_confidence: "verified",
            assumptions: [],
          },
        },
      ],
      day_total_inr: 6400,
    },
  ],
  itemized_costs: [],
  category_totals: {
    accommodation_inr: 8800,
    transport_inr: 3200,
    dining_inr: 0,
    activities_inr: 2000,
  },
  contingency_inr: 1000,
  total_estimated_inr: 15000,
  max_budget_inr: 50000,
  remaining_budget_inr: 35000,
  validation_status: "valid",
  within_budget: true,
  feasibility_warnings: [],
  explanations: [],
  source_attribution: [],
};

test("parseSSEBlock handles standard, CRLF, and heartbeat frames", () => {
  assert.equal(parseSSEBlock(": heartbeat"), null);
  const status = parseSSEBlock('event: status\r\ndata: {"step":"planning","message":"Working"}');
  assert.deepEqual(status, {
    eventType: "status",
    payload: { step: "planning", message: "Working" },
  });
});

test("extractStayGroups groups repeated nights without double counting", () => {
  const stays = extractStayGroups(SAMPLE_ITINERARY);
  assert.equal(stays.length, 1);
  assert.equal(stays[0].nightCount, 2);
  assert.equal(stays[0].rooms, 2);
  assert.equal(stays[0].totalInr, 8800);
});

test("extractTransportSegments classifies mode and scope", () => {
  const segs = extractTransportSegments(SAMPLE_ITINERARY);
  assert.equal(segs.length, 1);
  assert.equal(segs[0].modeLabel, "Private Vehicle");
  assert.equal(segs[0].scopeLabel, "Intercity Transfer");
});

test("reconcileBudget verifies exact backend sum and flags discrepancies", () => {
  const ok = reconcileBudget(SAMPLE_ITINERARY);
  assert.equal(ok.reconciled, true);
  assert.equal(ok.utilizationPct, 30);

  const tampered: Itinerary = { ...SAMPLE_ITINERARY, total_estimated_inr: 99999 };
  const bad = reconcileBudget(tampered);
  assert.equal(bad.reconciled, false);
});

test("extractMapMarkers filters invalid (0,0) coordinates and filters by day", () => {
  const allMarkers = extractMapMarkers(SAMPLE_ITINERARY, "all");
  assert.equal(allMarkers.length, 3);
  const day2Markers = extractMapMarkers(SAMPLE_ITINERARY, 2);
  assert.equal(day2Markers.length, 1);
  assert.equal(day2Markers[0].dayNumber, 2);
});

test("deriveContextualActions and mapStatusStepToLabel return grounded labels", () => {
  const actions = deriveContextualActions(SAMPLE_ITINERARY, null);
  assert.ok(actions.includes("Make day 2 more relaxed."));
  assert.equal(mapStatusStepToLabel("solve_budget"), "Validating estimated expenses");
});

test("formatTripSummaryText formats itinerary totals and disclaimers without secrets", () => {
  const summary = formatTripSummaryText(SAMPLE_ITINERARY, "Kerala Family Trip");
  assert.match(summary, /Kerala Family Trip/);
  assert.match(summary, /₹15,000/);
  assert.match(summary, /Fort Kochi Courtyard Stay/);
  assert.match(summary, /indicative planning estimates/);
});
