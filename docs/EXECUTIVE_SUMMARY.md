# Roamora — Executive Summary

**Product:** Roamora — Intelligent AI Travel Concierge (*Less planning. More exploring.*)  
**Phase 11 Deliverable:** Market Research, Competitor Analysis, UVP & Commercial Strategy  
**Verified Engineering Baseline:** **75/75** backend `pytest` passing · **7/7** frontend unit tests passing · **11** MCP tools · **93** curated Kerala candidates · **3** healthy Docker services (`roamora-frontend`, `roamora-backend`, `roamora-mcp`)

---

## 1. The Opportunity
Travel has entered sustained structural growth: global Travel & Tourism contributed **US\$11.6 trillion** (**9.8%** of global GDP, **+4.1%** YoY) in 2025, while international arrivals reached **1.52–1.54 billion** (`UN Tourism`, `WTTC`). In **India**, domestic tourism reached **2,948.19 million (2.95B)** visits in 2024 (**+17.51%** YoY), and **Kerala**—Roamora's pilot corridor (`Kochi → Munnar → Alleppey`)—grew to **25.06 million** domestic visits in 2025 (**+12.46%–12.64%** YoY, led by Idukki/Munnar and Ernakulam/Kochi).

Yet planning a multi-stop family trip under a strict budget remains broken: travelers juggle 8–15 browser tabs, while general-purpose AI chatbots hallucinate availability, underestimate hill-road drive times, and blow past budget caps during follow-up edits. Meanwhile, **Expedia Group's July 31, 2026 acquisition of Layla** confirms that Tier-1 OTAs view conversational AI trip planners as strategic infrastructure—leaving independent travel agencies, DMCs, boutique hotels, and regional OTAs in urgent need of a vendor-neutral alternative.

---

## 2. Roamora's Unique Value Proposition
Roamora separates **LLM intent understanding** (`LangGraph` + `Groq / Gemini`) from a **pure-Python deterministic budget and route-feasibility solver** (`pricing.py`, `budget.py`, `feasibility.py`, `solver.py`) across a **credential-isolated `FastMCP` tool boundary**:
- **Verified Kerala Prototype Performance:** On *"Plan a 5-day family trip to Kerala under ₹50,000"*, Roamora solves `v1` Balanced at **₹48,921** (deterministic run; **₹49,473** live Groq SSE run), supports scoped edits (`"Swap to a cheaper hotel"` → **₹47,196** / **₹47,748**, `"Make day 3 more relaxed"` → **₹46,506** / **₹47,748**) without losing accepted choices, executes 18 parallel MCP calls in **1,427.4 ms**, and streams SSE first-status events in **~27–37 ms**.

---

## 3. Commercialization & Illustrative ROI
Roamora recommends a **B2B-first GTM** starting with **Agent Copilot SaaS (₹12,000–₹18,000/mo)** for Indian travel agencies and DMCs, expanding to **White-Label Concierge & Planning APIs (₹45,000+/mo + MCP adapter integration)** for regional OTAs, boutique hotels, and tourism boards:
- **Illustrative Base-Case Agency ROI:** An agency handling **500 quotes/month** and cutting advisor effort from **45 min → 15 min** saves **250 hours/month** (**₹75,000/mo** gross value at ₹300/hr), yielding **₹50,000/mo (₹6,00,000/yr) net benefit** (**3.0x** benefit-to-cost ratio after ₹25,000/mo SaaS + amortized onboarding).
- **Bottom-Up Market Sizing (`Illustrative`):** Global planning software **TAM ~US\$1.2B–\$1.8B/yr**; India/APAC **SAM ~₹625 Cr/yr (~US\$75M)**; Year-3 **SOM ~₹9.0–12.5 Cr ARR** across 500 B2B accounts.
