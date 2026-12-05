# Roamora — Business Model, Commercialization & ROI Analysis

**Document Status:** Phase 11 Commercial Strategy Deliverable  
**Disclaimer:** Pricing tiers, unit economics, and agency ROI figures below are **illustrative financial models** designed for commercialization planning, not audited commercial revenue.

---

## 1. Recommended Commercialization Strategy: B2B-First

While Roamora's consumer UX is showcase-ready, **pure B2C consumer acquisition** faces high CAC against entrenched OTAs (`MakeMyTrip Myra`, `Expedia + Layla`). Therefore, Roamora should pursue a **B2B2C / B2B-First GTM**:

1. **Primary Beachhead (Months 1–9):** **Agent Copilot SaaS + Printable Proposal Suite** for Indian regional travel agencies and DMCs (starting with Kerala & South India corridors).
2. **Secondary Expansion (Months 9–18):** **White-Label Concierge & Planning API** for mid-tier OTAs, boutique hotel chains, and state tourism boards, with optional **MCP Supplier Adapter** integration fees.
3. **Consumer Showcase Funnel:** Publicly hosted Roamora demo (`/`) acts as a product-led growth (PLG) showcase and lead-generation channel for B2B buyers and affiliate partners.

---

## 2. Revenue Streams & Illustrative Pricing Tiers

| Tier / Stream | Target Customer | Illustrative Pricing | Included Capabilities |
|---|---|---|---|
| **Copilot Pro (B2B SaaS)** | Travel Agencies & Boutique DMCs | **₹12,000 – ₹18,000 / mo** per agency workspace (up to 5 advisors) | Conversational planner, `Budget/Balanced/Comfort` variants, `ChangeSummary` diffs, A4 `/print` white-label PDF export |
| **Enterprise API & MCP Adapter** | Regional OTAs, Hotel Groups, DMOs | **₹45,000+ / mo** + usage-based session tier + **₹1,20,000–₹3,00,000** one-time setup | Custom MCP supplier connectors (PMS/inventory/rates), branded white-label embed, dedicated PostgreSQL/Redis cluster, SLA |
| **Affiliate / Booking Referral** *(Future)* | Consumer Showcase & Partner Links | **2%–6% hotel/activity commission** | Deep-linked booking handoff to partner OTAs/DMCs once live checkout adapters are enabled |

---

## 3. Business Model Canvas (9-Block Summary)

| Block | Roamora Strategy |
|---|---|
| **Customer Segments** | Mid-size Indian leisure travel agencies, regional DMCs (Kerala/South India first), boutique hotel chains, regional OTAs, tourism boards |
| **Value Propositions** | Deterministic budget & route-feasibility guarantees; 3 instant itinerary variants; scoped conversational edits (`v1→v2→v3`); open MCP supplier isolation |
| **Channels** | Direct B2B founder/sales outreach to Kerala & Bengaluru/Mumbai DMCs, travel-tech trade associations, live PLG web demo |
| **Customer Relationships** | High-touch pilot onboarding (`MCP` catalog mapping), dedicated Slack/WhatsApp support, self-serve workspace dashboard |
| **Revenue Streams** | Monthly SaaS seats, API usage tiers, one-time MCP integration fees, future partner booking commissions |
| **Key Resources** | LangGraph + deterministic Python solver IP, FastMCP tool architecture, curated destination schemas, PostgreSQL/SSE runtime |
| **Key Activities** | Regional catalog curation, live supplier MCP adapter engineering, LLM cost/latency optimization, B2B pilot onboarding |
| **Key Partnerships** | Regional DMCs, boutique hotel groups, map/weather/LLM API providers (Groq, Google Gemini, Open-Meteo, Geoapify), payment/OTA partners |
| **Cost Structure** | LLM inference tokens (Groq/Gemini), cloud compute/PostgreSQL/Redis hosting, destination data maintenance, engineering & GTM |

---

## 4. Illustrative Agency ROI & Sensitivity Model

Consider a mid-size Indian leisure travel agency processing **500 custom trip quote requests/month**, where manual itinerary research, costing, and revision take **45 minutes/request** and Roamora Copilot reduces advisor effort to **15 minutes/request** (**30 minutes saved/request**).

| Metric | Conservative | **Base Case** | Optimistic |
|---|---|---|---|
| **Monthly Quote Requests** | 300 | **500** | 800 |
| **Time Saved per Request** | 20 min (`0.333 hr`) | **30 min (`0.50 hr`)** | 35 min (`0.583 hr`) |
| **Advisor Hours Saved / Month** | 100.0 hrs | **250.0 hrs** | 466.7 hrs |
| **Fully Loaded Advisor Cost / Hr** | ₹250 | **₹300** | ₹350 |
| **Gross Monthly Productivity Value** | ₹25,000 | **₹75,000** | ₹1,63,333 |
| **Roamora SaaS + API Operating Cost** | ₹15,000 | **₹15,000** | ₹15,000 |
| **Amortized Integration Cost** *(₹1,20,000 / 12 mo)* | ₹10,000 | **₹10,000** | ₹10,000 |
| **Total Monthly Cost** | ₹25,000 | **₹25,000** | ₹25,000 |
| **Net Monthly Benefit** | **₹0 (Breakeven)** | **₹50,000 / mo** | **₹1,38,333 / mo** |
| **Annualized Net Benefit** | ₹0 | **₹6,00,000 / yr** | **₹16,60,000 / yr** |
| **Benefit-to-Cost Ratio** | 1.0x | **3.0x** | 6.5x |

![Agency ROI Sensitivity Chart](./assets/roi-sensitivity-chart.png)

> **Key Takeaway:** Even after accounting for ₹15,000/mo SaaS/API costs and ₹1,20,000/yr amortized onboarding, an agency handling ~300 quotes/month breaks even purely on advisor time savings—before counting higher quote win rates from faster turnaround and `Balanced → Comfort` upsell.

---

## 5. Proposed Future B2B Integration Architecture

The diagram below illustrates how Roamora's **existing** `FastAPI + LangGraph + FastMCP` core extends to B2B white-label widgets, Planning APIs, and private supplier PMS/OTA inventory (*Proposed Future Integration*):

![Proposed B2B Integration Architecture](./assets/b2b-integration-architecture.svg)
