# Roamora — Market Research & Opportunity Analysis

**Document Status:** Phase 11 Market Research Deliverable  
**Currency & Scope:** Global macro context, India domestic travel market, and Kerala pilot corridor (`Kochi → Munnar → Alleppey`)  
**Source Traceability:** All external figures trace to [SOURCE_REGISTER.md](./SOURCE_REGISTER.md).

---

## 1. Global Travel & Tourism Context

Global travel has moved beyond post-pandemic recovery into sustained structural expansion:

- **International Arrivals (`EXT-01`):** According to the **UN Tourism World Tourism Barometer**, 2025 international tourist arrivals grew **4%** YoY to **1.52–1.54 billion** (~60 million more trips than 2024), with Europe reaching **793 million** (+4%). H1 2026 growth moderated under geopolitical headwinds and inflation/operational cost pressures—making **budget transparency and cost-controlled planning** more valuable to travelers.
- **Macroeconomic Scale (`EXT-02`):** **WTTC Economic Impact Research (2025)** reports global Travel & Tourism GDP contribution at **US\$11.6 trillion** (**9.8%** of global GDP, growing **+4.1%** YoY vs ~2.8% wider global growth), supporting **366 million jobs** (~1 in 9 globally), with over **US\$1 trillion** in sector investment. Asia-Pacific grew **8.1%** (~US\$3.3 trillion), and WTTC forecasts >US\$12 trillion near-term and **US\$17.1 trillion by 2036**.

> **Methodological Guardrail:** Total Travel & Tourism GDP (**US\$11.6T**) measures the entire physical travel economy (aviation, hospitality, food, retail), **not** the addressable market for AI trip-planning software. Section 5 models software/platform TAM bottom-up.

---

## 2. India Domestic Market & Kerala Pilot Justification

### 2.1 India's Domestic Scale (`EXT-03`)
- The **Ministry of Tourism (India)** recorded **2,948.19 million (2.95 billion)** domestic tourist visits in 2024 (**+17.51%** YoY), representing **~99.3%** of India's total tourism visit volume.
- Domestic Indian family and group travel is uniquely **budget-sensitive, multi-generational, and multi-stop**: travelers routinely balance fixed INR budgets (e.g., ₹35,000–₹75,000 for 4–6 days), inter-city road transfer times, dietary/kid-friendly pacing, and monsoon/seasonal weather shifts.

### 2.2 Why Kerala (`Kochi → Munnar → Alleppey`) Is the Ideal Pilot Corridor (`EXT-04`)
- **Verified Demand Growth:** Kerala recorded **22,246,989** domestic tourist visits in 2024 and **25,058,366** in 2025 (**+12.46%–12.64%** YoY across official releases, **+36.3%** above 2019), alongside **821,999** foreign visits (**+11.3%** YoY) for **25,880,365** total visits.
- **Corridor Alignment:** Kerala's top 2025 districts by domestic footfall include **Idukki** (**4,679,800** visits — home to **Munnar**) at #1 and **Ernakulam** (**4,429,899** — home to **Kochi**) at #2, paired with **Alleppey** backwaters as the iconic 5-day family triangle.
- **Regional Feeder Dynamics:** Intra-state travelers account for **68.3%** of domestic visits, followed by **Tamil Nadu (11.19%)** and **Karnataka (6.46%)**—high-frequency regional weekend and family trips that require fast, realistic road-time sequencing rather than generic flight-only OTA search.

![India and Kerala Tourism Growth](./assets/market-kerala-growth.png)

---

## 3. Traveler & Travel-Business Problem Analysis

### 3.1 Traveler Pain Points
1. **Fragmented Multi-Tab Research:** Planning a 5-day multi-stop trip requires juggling 8–15 tabs (OTAs, Google Maps, weather apps, blogs, spreadsheets).
2. **LLM Hallucination & Budget Drift:** General-purpose chatbots (ChatGPT/Gemini) invent closed venues, underestimate inter-city mountain drive times (e.g., Kochi to Munnar hill roads), or silently exceed the user's ₹50,000 cap.
3. **Brittle Re-Planning:** Changing one constraint (*"swap to a cheaper hotel"* or *"make Day 3 relaxed"*) in a static chat forces the traveler to manually recalculate every downstream cost and travel leg.

### 3.2 Travel-Business Pain Points
1. **Low Search-to-Book Conversion:** OTAs face high bounce rates when travelers leave booking portals to plan itineraries elsewhere (`CMP-01`, `CMP-02`).
2. **High Manual Quoting Cost for Agencies & DMCs:** Travel consultants spend **30–60+ minutes** assembling and revising custom quotes (`Illustrative Industry Estimate`) before a customer even commits, squeezing margins on domestic mid-budget packages.
3. **Lack of Auditable Constraint Enforcement:** Enterprise travel sellers cannot deploy ungrounded LLMs directly to customers if the AI quotes impossible routes or non-existent prices.

---

## 4. Target Segments & Illustrative Personas

*Note: Personas below are explicitly framed as **illustrative research hypotheses** derived from market structure, not primary customer interviews.*

| Segment | Illustrative Persona | Core Job-to-be-Done | Primary Pain Point |
|---|---|---|---|
| **B2C Family Travelers** | *Ananya & Vikram (Bengaluru, 2 kids, ₹50,000 cap)* | Plan a 5-day Kochi–Munnar–Alleppey holiday without overpacking drive days | Generic AI blows the ₹50,000 budget or schedules 7 hours of hill driving with kids |
| **Mid-Size Travel Agency / DMC** | *Rohan, Operations Lead (Kochi Boutique DMC)* | Generate accurate, margin-safe multi-stop quotes & revisions in minutes | Consultants spend 45 min/quote in spreadsheets; 3 revision rounds kill profitability |
| **Regional OTA / Aggregator** | *Priya, Product Manager (Indian OTA)* | Increase multi-item basket conversion (stay + transfer + activity) | Users search hotels, leave to plan routes elsewhere, and never return to book |

---

## 5. Bottom-Up Market Sizing (TAM / SAM / SOM)

Rather than citing global travel GDP, we estimate the **Travel Planning & AI Concierge Software / B2B Copilot Market** bottom-up (`Illustrative Model`):

| Tier | Definition & Bottom-Up Formula | Illustrative Annual Estimate |
|---|---|---|
| **TAM (Global Travel Planning & AI Concierge Software)** | ~150,000 global travel agencies, DMCs, tour operators & mid/large OTAs × \$6,000/yr avg software/API spend + consumer affiliate/pro planning software | **~US\$1.2B – \$1.8B / yr** *(software & AI orchestration layer only)* |
| **SAM (India & APAC Multi-Stop Leisure Agencies, DMCs & Regional OTAs)** | ~25,000 digitally active Indian & APAC leisure agencies, DMCs, boutique resorts & regional OTAs × ₹2,50,000/yr (~US\$3,000/yr) avg platform/API value | **~₹625 Cr / yr (~US\$75M / yr)** |
| **SOM (3-Year Obtainable Market — Year 3 Target)** | 2.0% penetration of SAM = **500 active B2B accounts** (400 agencies/DMCs + 80 boutique chains/tourism partners + 20 mid-tier OTAs/TMCs) at blended ₹1.8L–₹2.5L/yr ACV | **~₹9.0 Cr – ₹12.5 Cr ARR (~US\$1.1M – \$1.5M ARR)** |

### Market Timing ("Why Now?")
1. **M&A Validation (`CMP-01`):** Expedia Group's acquisition of **Layla** on **July 31, 2026** proves Tier-1 OTAs view conversational AI trip planners as strategic acquisition targets rather than optional widgets.
2. **Protocol Standardization (MCP):** Model Context Protocol enables clean separation between LLM reasoning and deterministic supplier/pricing/weather tools—allowing travel businesses to plug in private inventory without rewriting agent orchestration.
3. **India Domestic Boom (`EXT-03`, `EXT-04`):** +17.5% national domestic growth and +12.6% Kerala growth create urgent demand for scalable, budget-accurate vernacular/English planning tools.
