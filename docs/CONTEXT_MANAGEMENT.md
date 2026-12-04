# Context Management & Summarization

## Design (`backend/services/context_manager.py`)
Roamora keeps **all raw messages** in SQLite (`chat_messages`) for UI reload and auditability, while bounding the prompt context sent to the LLM via `prepare_context_and_summarize`.

## Token Thresholds (`backend/db/config.py`)
- `CONTEXT_SOFT_LIMIT_TOKENS`: `2500` (triggers summarization of older turns)
- `CONTEXT_HARD_LIMIT_TOKENS`: `4000` (enforces hard truncation of oldest non-recent turns if summary + recent turns still exceed budget)
- `CONTEXT_RECENT_MESSAGES`: `4` (number of most recent messages always kept verbatim)
- `CONTEXT_SUMMARY_MAX_TOKENS`: `500`

## Hard-Constraint Preservation
- Summarization **never replaces** structured `ConversationMemory` (`trip_request`, `locked_constraints`, `rejected_candidates`, `selected_items`, `preferences`, `last_intent`, `itinerary_version`).
- Both deterministic and LLM-backed summarizers explicitly append/preserve active constraints (`budget_inr`, `destination`, `duration_days`, `travelers`, `rejected_candidates`, `dietary`, `mobility`) in `context_summary` and return the unchanged structured `ConversationMemory`.
- If an LLM summarizer call fails or raises an exception, `prepare_context_and_summarize` falls back safely to deterministic summarization and enforces `CONTEXT_HARD_LIMIT_TOKENS` without dropping `ConversationMemory`.

## Verified Behaviour (`docs/demo_persistence_trace.json`, `backend/tests/test_context_summarization.py`)
- In `persistence_demo`, exceeding `CONTEXT_SOFT_LIMIT_TOKENS` reduced prompt context from `2810` tokens to `1980` tokens (`summarized_count: 8`, `recent_retained: 4`, `summary_version: 2`) while preserving `preserved_budget_inr: 50000` and `preserved_rejected: ["houseboat"]`.
