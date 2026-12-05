# Roamora — Prototype Case Study: 5-Day Kerala Family Trip Under ₹50,000

**Document Status:** Phase 11 Prototype Evidence Deliverable  
**Source Traceability:** All figures below are directly observed in Phase 9 and Phase 10 verification runs (`INT-01`–`INT-05`). Runs are reported separately and never conflated.

---

## 1. Case Study Objective

Demonstrate how Roamora solves the primary assessment prompt—***"Plan a 5-day family trip to Kerala under ₹50,000"***—across the `Kochi → Munnar → Alleppey` corridor without budget overruns, impossible hill-road schedules, or destructive full-plan rewrites during follow-up edits.

---

## 2. Verified Architecture Behind the Run

- **Catalog Grounding (`INT-03`):** **93** validated Kerala candidates across Kochi, Munnar, and Alleppey (**27** stays, **36** activities, **18** dining, **12** transport options).
- **MCP Protocol Boundary (`INT-03`):** **11** typed tools hosted on `roamora-mcp`, executed in parallel (**1,427.4 ms** for 18 parallel MCP retrieval calls in Phase 9 benchmark).
- **Deterministic Solver (`INT-01`):** Pure-Python integer INR budget engine (`pricing.py`, `budget.py`, `solver.py`) enforcing `budget_inr <= 50000`, chronological city continuity, local transfer completeness, and weather-adaptive indoor prioritization.
- **Streaming & Persistence (`INT-05`, `INT-06`):** `~27–37 ms` time-to-first-status SSE event via `Next.js → FastAPI → LangGraph astream`, backed by atomic DB turn lease locking (`TURN_LEASE_SECONDS=120`).

---

## 3. Verified Multi-Turn Conversations (Reported Separately by Run)

### 3.1 Phase 9 Deterministic Verification Run (`INT-04`)
Verified in `test_phase9_refinements.py` / `e2e_phase9.py`:

| Turn | User Intent | Variant | Total Cost (INR) | Remaining Under ₹50,000 | Observed Behavior |
|---|---|---|---|---|---|
| **Turn 1 (`v1`)** | Initial 5-day Kerala family trip under ₹50,000 | `Balanced` | **₹48,921** | ₹1,079 | Feasible 5-day Kochi–Munnar–Alleppey plan with stays, transport, meals, activities, and contingency |
| **Turn 2 (`v2`)** | *"Swap to a cheaper hotel"* | `Balanced` | **₹47,196** | ₹2,804 | **-₹1,725** stay cost reduction surfaced via `ChangeSummaryCard` |
| **Turn 3 (`v3`)** | *"Make day 3 more relaxed."* | `Balanced` | **₹46,506** | ₹3,494 | **-₹690** activity reduction while **preserving** the accepted cheaper stay from `v2` |

![Prototype Budget Breakdown & Edit Progression](./assets/prototype-budget-breakdown.png)

### 3.2 Phase 10 Live Groq LLM SSE Verification Run (`INT-05`)
Verified end-to-end in Playwright (`e2e_phase9.py`) against live `openai/gpt-oss-120b` on Groq:

| Turn | User Intent | Total Cost (INR) | Remaining Under ₹50,000 | Observed Behavior |
|---|---|---|---|---|
| **Turn 1 (`v1`)** | Initial 5-day Kerala family trip under ₹50,000 | **₹49,473** | ₹527 | Live LLM intent extraction + deterministic MCP/budget solve |
| **Turn 2 (`v2`)** | *"Swap to a cheaper hotel"* | **₹47,748** | ₹2,252 | **-₹1,725** stay reduction verified in UI & DB |
| **Turn 3 (`v3`)** | *"Make day 3 more relaxed."* | **₹47,748** | ₹2,252 | Accepted cheaper stay preserved; Day 3 pacing relaxed without cost spike |

---

## 4. Commercial Proof Points Demonstrated by This Prototype
1. **Zero Budget Overruns Across Edits:** Unlike ungrounded LLMs that drift over budget on turn 2 or 3, every variant stays strictly under `₹50,000`.
2. **Sub-2-Second Parallel Tool Retrieval:** `1,427.4 ms` parallel MCP retrieval plus `~27–37 ms` SSE first-status latency delivers responsive B2C/B2B UX.
3. **Audit-Ready Outputs:** Deterministic category deltas (`ChangeSummaryCard`), clipboard summary, and A4 `/chat/[sessionId]/print` export directly support travel advisor workflows.
