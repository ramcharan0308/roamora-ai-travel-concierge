# Dependency & Security Hardening Report

**Date:** 2026-12-04  
**Project:** Roamora — Intelligent AI Travel Concierge

---

## 1. Runtime Base Images

| Service | Previous Base Image | Hardened Base Image | Rationale |
|---|---|---|---|
| **Frontend** | `node:20-alpine` (EOL) | `node:24-alpine` (Active LTS) | Eliminates Node.js 20 EOL risk. |
| **Backend** | `python:3.11-slim` | `python:3.11-slim` | Supported Python 3.11 runtime with non-root `appuser`. |

---

## 2. Frontend Dependencies (`frontend/package.json` & `package-lock.json`)

- **Upgraded:**
  - `next`: `16.0.3` -> `^16.4.6` (resolved `16.4.6`)
  - `eslint-config-next`: `16.0.3` -> `^16.4.6` (resolved `16.4.6`)
- **Security Advisories Addressed (Next.js 16.4.5 / 16.4.6):**
  - `GHSA-673q-mjm6-r5xr` (Critical RCE via Cache Components)
  - `GHSA-2464-fhr4-w9xw` (Critical RCE in Image Optimization API)
  - `CVE-2026-94482` (High CPU DoS via Server Actions)
  - `GHSA-mfr8-8qww-v76h` (High cross-tenant cache disclosure)
  - November 2026 medium advisories (`GHSA-vc7v-qv4w-wrv8`, `GHSA-h694-7cp9-m8p3`, `GHSA-7qx7-33qx-rqx2`, `GHSA-vvgp-ww4w-46vf`, `GHSA-f3mh-rxg3-f5g2`, `GHSA-rhh4-g77r-r9qj`, `GHSA-pc58-hwjq-p385`).
- **`npm audit --omit=dev` Result:**
  - `next` has **0** remaining vulnerabilities.
  - 1 transitive high-severity advisory remains in `source-map-js` (`1.0.0 - 1.2.1`, `GHSA-68fv-2mgg-jv7q`, pulled in by Tailwind/PostCSS toolchain).
- **Other Core Frontend Packages:**
  - `react@19.2.0`, `react-dom@19.2.0`, `leaflet@1.9.4`, `react-leaflet@5.0.0`, `framer-motion@12.23.24`, `lucide-react@0.554.0`.

---

## 3. Backend Dependencies (`backend/requirements.txt`)

All direct backend dependencies are now **pinned** for reproducible Docker builds:

| Package | Pinned Version | Notes |
|---|---|---|
| `fastmcp` | `4.2.6` | MCP server (`FastMCP("Roamora")`) |
| `langgraph` | `1.2.25` | Agent workflow orchestration |
| `langchain-core` | `1.9.0` | Message & runnable primitives |
| `langchain-google-genai` | `4.5.4` | Gemini LangChain adapter |
| `google-genai` | `3.7.0` | Official Google GenAI SDK |
| `fastapi` | `0.165.1` | HTTP API framework |
| `uvicorn` | `0.55.0` | ASGI server |
| `pydantic` | `2.14.4` | Request/response validation |
| `httpx` | `0.29.0` | Async HTTP client |
| `python-dotenv` | `1.2.4` | `.env` loader |
| `opentelemetry-api` | `1.45.3` | **Pinned** to prevent `1.46.0` `get_logger()` `TypeError` in `fastapi==0.165.1` |

- **`pip check` Result:** `No broken requirements found.`
