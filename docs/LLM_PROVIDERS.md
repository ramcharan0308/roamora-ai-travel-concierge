# Roamora LLM Providers (`backend/llm_factory.py`)

**Status:** Implemented & Verified (Phase 5)  
**Primary Provider:** Groq (`openai/gpt-oss-120b` via `langchain-groq==1.2.1`)  
**Secondary Provider:** Google Gemini (`gemini-3.5-flash-lite` via `langchain-google-genai==4.5.4`)  
**Fallback:** Deterministic non-LLM planner (`backend/planner/`)

---

## 1. Configuration (`backend/.env.example`)

| Variable | Default | Purpose |
|---|---|---|
| `LLM_PROVIDER` | `groq` | Primary provider (`groq \| gemini \| deterministic`) |
| `LLM_FALLBACK_PROVIDER` | `gemini` | Secondary provider (`gemini \| deterministic`) |
| `GROQ_API_KEY` | — | Groq API key (Backend only; isolated from MCP) |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Primary Groq model |
| `GOOGLE_API_KEY` | — | Gemini API key (Backend only; isolated from MCP) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Secondary Gemini model |
| `LLM_TIMEOUT_SECONDS` | `20` | Per-request timeout |
| `LLM_MAX_RETRIES` | `1` | SDK retries |
| `LLM_MAX_TOKENS` | `2048` | Max output tokens |
| `PLANNING_TIMEOUT_SECONDS` | `45` | Overall `process_travel_message` timeout |
| `MAX_REPAIR_ATTEMPTS` | `2` | Bounded graph repair attempts |

---

## 2. Structured Output, Normalization & Fallback

- **`ProviderController.invoke_structured(schema, messages)`:** Calls `.with_structured_output(schema)` with at most 1 controlled retry on the primary provider, then falls back to the secondary provider, and finally degrades cleanly to `provider_used="deterministic"` if both are unavailable.
- **`extract_text_content()`:** Normalizes `str` and multimodal `list[{'type': 'text', ...}]` blocks and strips `<think>...</think>` reasoning blocks so internal reasoning is never exposed.
- **Live Verification (2026-12-04):**
  - Groq `openai/gpt-oss-120b` (`groq==1.7.0`, `langchain-groq==1.2.1`): **PASS** (`.with_structured_output()` and 6-turn demo verified).
  - Gemini `gemini-3.5-flash-lite` (`google-genai==3.7.0`, `langchain-google-genai==4.5.4`): **PASS** (`.with_structured_output()` and `/api/plan_trip` verified).
