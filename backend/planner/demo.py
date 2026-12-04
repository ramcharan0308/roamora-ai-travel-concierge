from __future__ import annotations

import argparse
import json
from pathlib import Path

from backend.data.scenarios import OFFLINE_SCENARIOS, get_scenario
from backend.planner.variants import generate_variants
from backend.schemas.trip import TripVariant


def main() -> None:
    parser = argparse.ArgumentParser(description="Roamora Deterministic Travel Planner Demo")
    parser.add_argument(
        "--scenario",
        default="family_kerala_50k",
        choices=sorted(OFFLINE_SCENARIOS.keys()),
        help="Offline scenario key from backend/data/scenarios.py",
    )
    parser.add_argument("--json", action="store_true", help="Print full validated JSON output")
    parser.add_argument("--out", type=str, default=None, help="Optional path to write JSON output")
    args = parser.parse_args()

    req = get_scenario(args.scenario)
    variants = generate_variants(req)

    balanced_itin, balanced_summary, balanced_fail = variants[TripVariant.BALANCED]

    if args.out:
        payload = {
            "scenario": args.scenario,
            "trip_request": req.model_dump(mode="json"),
            "variants": {
                v.value: {
                    "summary": summary.model_dump(mode="json"),
                    "itinerary": itin.model_dump(mode="json") if itin else None,
                    "failure": fail.model_dump(mode="json") if fail else None,
                }
                for v, (itin, summary, fail) in variants.items()
            },
        }
        Path(args.out).write_text(json.dumps(payload, indent=2), encoding="utf-8")

    if args.json:
        if balanced_itin:
            print(balanced_itin.model_dump_json(indent=2))
        elif balanced_fail:
            print(balanced_fail.model_dump_json(indent=2))
        return

    print(f"=== Roamora Deterministic Demo: {args.scenario} ===")
    print(
        f"Destination: {req.destination} | Days: {req.duration_days} | "
        f"Party: {req.adults}A+{req.children}C+{req.seniors}S | Budget: ₹{req.budget_inr:,} ({req.budget_scope.value})"
    )

    if balanced_itin:
        ct = balanced_itin.category_totals
        print(f"\n[BALANCED] Status: {balanced_itin.validation_status.value} | Within Budget: {balanced_itin.within_budget}")
        print(
            f"Accommodation: ₹{ct.accommodation_inr:,} | Transport: ₹{ct.transport_inr:,} | "
            f"Dining: ₹{ct.dining_inr:,} | Activities: ₹{ct.activities_inr:,} | "
            f"Contingency (15%): ₹{balanced_itin.contingency_inr:,}"
        )
        print(f"Total Estimated: ₹{balanced_itin.total_estimated_inr:,} | Remaining: ₹{balanced_itin.remaining_budget_inr:,}")
        for day in balanced_itin.days:
            print(f"\n  Day {day.day_number} ({day.primary_destination}) — Day Subtotal ₹{day.day_total_inr:,}")
            for item in day.items:
                cost = item.cost_item.subtotal_inr
                print(f"    {item.start_time}-{item.end_time} | {item.category.value:19s} | {item.title} (₹{cost:,})")
    elif balanced_fail:
        print(f"\n[FAILURE] {balanced_fail.reason_code}: {balanced_fail.summary}")
        for alt in balanced_fail.alternatives:
            print(f"  - Alternative: {alt.title} ({alt.description})")

    print("\n--- Variant Summary ---")
    for v, (_, summary, _) in variants.items():
        if summary.available:
            print(f"  {v.value:8s}: AVAILABLE | Total ₹{summary.total_estimated_inr:,} | Remaining ₹{summary.remaining_budget_inr:,}")
        else:
            print(f"  {v.value:8s}: UNAVAILABLE | {summary.unavailable_reason}")


if __name__ == "__main__":
    main()
