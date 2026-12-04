# Roamora Deterministic Budget Engine (`backend/planner/`)

**Status:** Implemented & Verified (Phase 3)  
**Modules:** `pricing.py`, `budget.py`, `ranking.py`, `solver.py`, `variants.py`

---

## 1. Architecture & Principles

- **Zero LLM / Paid API Dependency:** Operates purely in Python using integer Indian Rupees (`int`) and validated `TravelCandidate` records.
- **Authoritative Calculation:** Never accepts LLM- or frontend-supplied totals. Every itinerary is independently costed and reconciled via `calculate_itinerary_cost()`.

---

## 2. Pricing Formulas (`pricing.py`)

Let `headcount = max(1, (adults or 0) + children + seniors)`:
- `PER_PERSON`: `unit_price_inr * headcount` (children are not assumed free).
- `PER_ROOM`: `unit_price_inr * ceil(headcount / (max_occupancy or 2))`.
- `PER_ROOM_PER_NIGHT`: `unit_price_inr * rooms_required * nights` (a 5-day trip charges `4` nights).
- `PER_VEHICLE`: `unit_price_inr * ceil(headcount / (passenger_capacity or 4))`.
- `PER_GROUP` / `PER_TRIP`: `unit_price_inr * quantity`.
- `FREE`: `0`.
- `UNKNOWN`: `subtotal_inr = None` (never coerced to `0`; causes `validate_budget()` to reject validation).

---

## 3. Contingency & Reconciliation

- **Single Contingency Rule:** `contingency_inr = ceil(uncertain_subtotal * contingency_pct)` (default `0.15`), where `uncertain_subtotal` sums all non-verified (`FIXTURE`, `ESTIMATED`, `UNKNOWN`) positive items.
- **Reconciliation Invariant:**
  `total_estimated_inr = accommodation_inr + transport_inr + dining_inr + activities_inr + contingency_inr`  
  `remaining_budget_inr = max_budget_inr - total_estimated_inr`

---

## 4. Allocation Methodology (`budget.py`)

Soft initial spendable target `spendable = floor(budget / (1 + contingency_pct))`:
- **Family / Seniors:** 40% Accommodation, 28% Transport, 22% Dining, 10% Activities.
- **Solo:** 35% Accommodation, 22% Transport, 23% Dining, 20% Activities.
- **Couple / Group:** 38% Accommodation, 25% Transport, 22% Dining, 15% Activities.

Unused allocation is freely reallocated across categories; authoritative contingency is applied once at final reconciliation.

---

## 5. Candidate Ranking, Bounded Solver & Variants (`ranking.py`, `solver.py`, `variants.py`)

- **Hard Constraints:** Exclusions, wheelchair accessibility (`wheelchair_accessible is True` only), `low_walking`, dietary attributes, and companion suitability are enforced before scoring.
- **Deterministic Tie-Breaking:** Candidates sort by `(-score, candidate_id)`.
- **Bounded Repair Loop (`MAX_REPAIR_ITERATIONS = 16`):** If an initial schedule exceeds `budget_inr`, the solver evaluates cost-saving downgrades (cheaper stay -> cheaper transport -> cheaper/free non-mandatory activity -> cheaper dietary-compliant meal) ranked by `savings_inr`, re-scheduling and re-validating after each step.
- **Variants:** `generate_variants()` independently solves `BUDGET`, `BALANCED`, and `COMFORT`. Any variant unable to fit `<= budget_inr` is marked `available=False` with `unavailable_reason`.
- **Computational Limits:** Bounded greedy + single-step repair (`<= 16` iterations) does not guarantee a global optimum over all combinatorial subsets; search exhaustion or budget shortfall returns `StructuredPlanningFailure` with concrete `TradeOffAlternative`s.

---

## 6. Worked Example (`family_kerala_50k`)

- **Request:** 5 days (4 nights), 2 adults + 2 children (ages 8, 11), Kochi start/end, `destination_only` budget `₹50,000`.
- **Balanced Output:** Accommodation `₹12,100` + Transport `₹5,880` + Dining `₹19,520` + Activities `₹3,200` + Contingency (15%) `₹6,105` = **`₹46,805`** (`₹3,195` remaining; `within_budget=True`, `validation_status="valid"`).
