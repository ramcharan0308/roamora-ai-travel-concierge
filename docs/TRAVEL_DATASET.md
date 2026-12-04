# Roamora Curated Travel Dataset (`backend/data/kerala_catalog.py`)

**Verification Date:** `2026-12-04`  
**Module:** `backend/data/kerala_catalog.py`  
**Offline Scenarios:** `backend/data/scenarios.py`

---

## 1. Dataset Structure & Counts

Every record is validated at load time through `TravelCandidate` (`backend/schemas/trip.py`) with unique `candidate_id` enforcement.

| Destination | Accommodation | Activities | Dining | Transport | Total |
|---|---:|---:|---:|---:|---:|
| **Kochi** | 9 | 12 | 6 | 4 *(incl. Alleppey→Kochi & local)* | **31** |
| **Munnar** | 9 | 12 | 6 | 4 *(incl. Kochi→Munnar & local)* | **31** |
| **Alleppey** | 9 | 12 | 6 | 4 *(incl. Munnar→Alleppey & local)* | **31** |
| **Total** | **27** | **36** | **18** | **12** | **93** |

---

## 2. Pricing Units & Confidence Definitions

- **Supported `PricingUnit` values:** `per_person`, `per_room`, `per_room_per_night`, `per_vehicle`, `per_group`, `per_trip`, `free`, `unknown`.
- **Unknown Prices:** Represented as `estimated_price_inr = None` with `pricing_unit = "unknown"`. Unknown prices are **never** coerced to `0`.
- **Supported `PriceConfidence` values:**
  - `fixture`: Illustrative INR cost estimate curated for offline/demonstration planning.
  - `estimated`: Dynamically computed estimate (e.g., Haversine transport fallback).
  - `verified`: Live/verified external pricing (not claimed for fixture data).
  - `unknown`: Price unavailable.

---

## 3. Source & Provenance Conventions

- **Accommodations & Dining:** Explicitly prefixed with `[Demo Profile]` and tagged `provenance = "curated_demonstration"`, `availability_status = "available_illustrative"`, `source_url = null`. No hotel availability, ratings, or booking guarantees are fabricated.
- **Activities:** Tagged `provenance = "curated_demonstration"` with explicit `walking_intensity` (`low | moderate | high | unknown`), `weather_sensitive`, and `wheelchair_accessible` (`true | false | null` when unknown).
- **Transport:** Tagged `provenance = "geographic_estimate"` and `estimation_method = "geographic_haversine_demo_estimate"`. Clearly distinguished from verified Google Routes road routes.

---

## 4. Demonstration Assumptions & Offline Scenarios (`scenarios.py`)

8 structured `TripRequest` test scenarios are provided:
1. `family_kerala_50k` — 5 days, 2 adults + 2 children (ages 8, 11), `budget_inr=50000`, `budget_scope="destination_only"` (explicitly excludes intercity flights/trains to Kerala).
2. `couple_kerala` — 5 days, 2 adults, ₹45,000.
3. `solo_traveler` — 4 days, 1 adult, ₹18,000, public transit.
4. `family_with_seniors` — 5 days, 2 adults + 2 seniors + 1 child, ₹65,000, low walking.
5. `tight_budget` — 3 days, 2 adults, ₹15,000.
6. `infeasible_budget` — 5 days, 4 adults + 2 children, ₹5,000 (tests structured infeasibility).
7. `vegetarian_preference` — 4 days, 2 adults, ₹35,000, `dietary_restrictions=["vegetarian"]`.
8. `limited_mobility` — 4 days, 2 adults + 1 senior, ₹45,000, `wheelchair_accessible` + `low_walking`.

---

## 5. Extending the Dataset

1. Add new candidate dicts using `_stay`, `_act`, `_dine`, or `_trans` helpers in `backend/data/kerala_catalog.py`.
2. Ensure `candidate_id` follows `^[a-z0-9][a-z0-9\-_]+$` and is globally unique.
3. Never invent `source_url`s or set `wheelchair_accessible=True` without verification.
4. Run `docker exec roamora-backend pytest -p no:cacheprovider -v backend/tests/test_kerala_dataset.py` to validate.
