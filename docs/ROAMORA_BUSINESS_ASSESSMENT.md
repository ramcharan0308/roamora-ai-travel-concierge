# Roamora — Business Assessment, Market Research & Commercialization Report

**Prepared For:** Bandhan Tech Technical Assessment — Assignment 1: Intelligent Travel Concierge  
**Product:** Roamora — *Less planning. More exploring.*  
**Evidence Standard:** Every external statistic traces to [docs/research/SOURCE_REGISTER.md](./research/SOURCE_REGISTER.md); prototype metrics reflect verified Phase 9–10 runs (`75/75` backend `pytest`, `7/7` frontend unit tests, 3 healthy Docker containers); financial models and personas are explicitly labeled *Illustrative*.

---

## 1. Executive Overview
Roamora is a constraint-first, MCP-grounded conversational AI travel concierge that turns natural-language multi-stop trip requests into budget-verified, route-feasible, multi-variant itineraries (`Budget`, `Balanced`, `Comfort`). Unlike consumer-only OTA chatbots or ungrounded foundation LLMs, Roamora pairs **LangGraph + Groq/Gemini** intent parsing with a **deterministic Python budget and feasibility engine** over an independent **FastMCP** tool server—making it directly deployable both as a consumer showcase and as a vendor-neutral **B2B Copilot and Planning API** for travel agencies, DMCs, regional OTAs, and hospitality brands.

## 2. Problem Statement & Opportunity
Multi-stop leisure planning suffers from three structural failures:
1. **Fragmented Multi-Tab Research:** Travelers stitch together OTAs, maps, weather forecasts, and spreadsheets across 8–15 tabs.
2. **LLM Hallucination & Budget Drift:** General-purpose chatbots invent venues, underestimate hill-road transit (e.g., Kochi to Munnar), and silently breach fixed budgets.
3. **High Manual Quoting Cost for Travel Sellers:** Travel advisors spend ~45 minutes per custom domestic quote and revision loop (`Illustrative Baseline`), eroding margins on ₹40,000–₹80,000 family packages.

## 3. Global & Indian Travel Market Overview
- **Global Macro (`EXT-01`, `EXT-02`):** UN Tourism reports **1.52–1.54 billion** international arrivals in 2025 (**+4%** YoY). WTTC reports Travel & Tourism contributed **US\$11.6 trillion** (**9.8%** of global GDP, **+4.1%** YoY) and **366 million jobs** in 2025, with Asia-Pacific growing **8.1%** (~US\$3.3T). H1 2026 growth moderated under geopolitical and cost pressures—intensifying demand for budget-accurate planning.
- **India Domestic Scale (`EXT-03`):** India recorded **2,948.19 million (2.95 billion)** domestic tourist visits in 2024 (**+17.51%** YoY; ~99.3% of total tourism volume).
- **Kerala Pilot Justification (`EXT-04`):** Kerala grew to **25,058,366** domestic visits in 2025 (**+12.46%–12.64%** YoY, **+36.3%** vs 2019) plus **821,999** foreign visits (**25,880,365** total). Top 2025 domestic districts are **Idukki** (**4,679,800** — includes **Munnar**) and **Ernakulam** (**4,429,899** — includes **Kochi**), validating Roamora's `Kochi → Munnar → Alleppey` pilot corridor.

![India and Kerala Tourism Growth](./research/assets/market-kerala-growth.png)

## 4. Target Audience & Illustrative Personas
*(Research hypotheses derived from market structure; see [MARKET_RESEARCH.md](./research/MARKET_RESEARCH.md).)*
- **B2C Family Travelers:** Multi-generational/kid-friendly domestic planners managing fixed INR caps (₹50,000) and realistic drive times.
- **Travel Agencies & DMCs:** Operations leads and advisors needing rapid, margin-safe multi-stop quotes and fast client revision loops.
- **Regional OTAs & Boutique Hospitality:** Product/revenue teams seeking multi-item cart conversion and direct-site excursion attachment without surrendering brand ownership.

## 5. Bottom-Up Market Sizing (TAM / SAM / SOM)
*(Software & AI orchestration layer only—not conflated with US\$11.6T physical travel GDP; `Illustrative Model`.)*
- **TAM:** ~150,000 global agencies/DMCs/operators/OTAs × \$6,000/yr + consumer affiliate/pro software ≈ **US\$1.2B – \$1.8B / yr**.
- **SAM:** ~25,000 digitally active India & APAC leisure agencies, DMCs, boutique chains & regional OTAs × ₹2.5L/yr ≈ **₹625 Cr / yr (~US\$75M / yr)**.
- **SOM (Year 3 Target):** 2% SAM penetration = **500 B2B accounts** ≈ **₹9.0 Cr – ₹12.5 Cr ARR (~US\$1.1M – \$1.5M ARR)**.

## 6. Competitive Landscape & Market Validation
- **Expedia Group acquired Layla (July 31, 2026) (`CMP-01`):** Validates strategic M&A appetite for conversational AI planners, while locking Layla inside Expedia/Hotels.com/Vrbo.
- **Mindtrip (`CMP-02`):** Strong visual split-screen UX + Priceline/Viator affiliate booking, but consumer-affiliate focused rather than B2B white-label MCP orchestration.
- **MakeMyTrip Myra (`CMP-04`) & TripGenie (`CMP-05`):** Strong vernacular/OTA execution, but closed walled gardens tied to first-party inventory.
- **Wanderlog (`CMP-03`) & ChatGPT/Gemini (`CMP-06`):** Either DIY logistics without an autonomous budget-repair solver, or ungrounded chat prone to arithmetic and routing errors.

*Full matrix and SWOT in [COMPETITOR_ANALYSIS.md](./research/COMPETITOR_ANALYSIS.md).*

## 7. Roamora's Unique Value Proposition (UVP) & Technical Differentiation
1. **Deterministic Budget & Feasibility Engine:** Pure-Python integer INR cap enforcement, Haversine drive-time bounds, chronological city continuity, and weather-adaptive indoor prioritization (`INT-01`, `INT-04`).
2. **Scoped Conversational Edits (`v1 → v2 → v3`):** Preserves accepted choices (e.g., cheaper hotel) across subsequent edits and surfaces deterministic category deltas (`ChangeSummaryCard`).
3. **Instant 3-Variant Generation:** `Budget`, `Balanced`, and `Comfort` options generated simultaneously for transparent price-tiering.
4. **Protocol-Isolated `FastMCP` Architecture:** 11 typed tools on `roamora-mcp` with LLM keys isolated from supplier tools (`backend/.env.mcp`).
5. **Production-Grade Session & Streaming Plumbing:** Atomic DB lease locking (`TURN_LEASE_SECONDS=120`), HMAC `HttpOnly` cookies, CSRF checks, and `~27–37 ms` SSE first-status latency.

## 8. Prototype Case Study: 5-Day Kerala Family Trip Under ₹50,000
Across **93** curated Kerala candidates (`27` stays, `36` activities, `18` dining, `12` transport) and **18** parallel MCP calls (**1,427.4 ms**):
- **Phase 9 Deterministic Run (`INT-04`):** `v1` Balanced **₹48,921** → `v2` (*"Swap to a cheaper hotel"*) **₹47,196** (`-₹1,725`) → `v3` (*"Make day 3 more relaxed."*) **₹46,506** (`-₹690`, preserving `v2` stay).
- **Phase 10 Live Groq SSE Run (`INT-05`):** `v1` **₹49,473** → `v2` **₹47,748** (`-₹1,725`) → `v3` **₹47,748** (stay preserved, Day 3 relaxed).

![Prototype Budget Breakdown & Edit Progression](./research/assets/prototype-budget-breakdown.png)

## 9. Business Benefits Across All 8 Travel Industry Segments
1. **OTAs:** Embedded multi-stop bundling & `Balanced → Comfort` upsell (+conversion, +AOV).
2. **Traditional Travel Agencies:** Advisor Copilot cutting quote & revision time from ~45 min → 15 min, with A4 `/print` proposals.
3. **Tour Operators:** Rapid seasonal/monsoon circuit assembly with weather-adaptive indoor rules and contingency buffers.
4. **Hotels & Resorts:** Direct-site "Plan Your Stay" concierge driving direct bookings and local excursion attachment.
5. **DMCs:** Net-rate accurate, hill-road feasible ground proposals via private MCP rate-sheet connectors.
6. **Corporate TMCs *(Proposed Future)*:** Hard per-diem/hotel cap enforcement (`budget_inr`) + bleisure routing.
7. **Tourism Boards / DMOs:** Multi-district dispersal (beyond saturated hotspots) and off-peak itinerary curation.
8. **Travel Tech & API Providers:** Drop-in MCP + LangGraph conversational orchestration layer over existing REST APIs.

*Detailed KPIs in [BUSINESS_BENEFITS.md](./research/BUSINESS_BENEFITS.md).*

## 10. Business Model, Pricing & Agency ROI
- **Recommended GTM:** **B2B-First** (Agency Copilot SaaS → White-Label OTA/Hotel API → Affiliate/Booking handoff), using the public consumer app as a PLG showcase.
- **Illustrative Pricing:** `Copilot Pro` **₹12,000–₹18,000/mo** (agency workspace); `Enterprise API + MCP Adapter` **₹45,000+/mo** + **₹1,20,000–₹3,00,000** integration setup.
- **Illustrative Agency ROI (500 quotes/mo, 30 min saved/quote, ₹300/hr advisor cost):** **250 hrs/mo** saved = **₹75,000/mo** gross value less **₹25,000/mo** total cost (₹15k SaaS + ₹10k amortized setup) = **₹50,000/mo (₹6,00,000/yr) net benefit** (**3.0x** benefit-to-cost ratio; Conservative 300-quote breakeven; Optimistic 800-quote **₹1,38,333/mo** net).

![Agency ROI Sensitivity Chart](./research/assets/roi-sensitivity-chart.png)

## 11. Proposed B2B Integration Architecture & Product Roadmap
Roamora's existing `FastAPI + LangGraph + FastMCP` core extends cleanly to multi-tenant B2B embeds and private PMS/OTA connectors (*Proposed Future Integration*; see [PRODUCT_ROADMAP.md](./research/PRODUCT_ROADMAP.md)):

![Proposed B2B Integration Architecture](./research/assets/b2b-integration-architecture.svg)

## 12. Engineering Maturity, Risks & Phase 12 Next Steps
- **Verified Strength:** `75/75` backend `pytest`, `7/7` frontend unit tests, `0` `npm audit` vulnerabilities, clean secret scan, PostgreSQL/SQLite Alembic migrations.
- **Known Release Blockers Carried to Phase 12 (`INT-06`):** Single-instance in-memory `SlidingWindowLimiter` (needs Redis for multi-worker scale), `pip-audit` pending alongside `pip check`, 23 pre-existing legacy ESLint errors outside Phase 7–10 files, and live supplier inventory/checkout adapters.
- **Immediate Next Milestone (Phase 12):** Complete cloud/Docker release readiness, Redis rate limiting, CI `pip-audit`, and public GitHub repository publication upon human approval.
