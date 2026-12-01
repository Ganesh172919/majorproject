# Agentic UI Components (`frontend/src/agentic/components/`)

## 1. Directory Overview

Contains specialized React visualization and interaction widgets for the Approach 3 Agentic AI workflow inside `frontend/`.

---

## 2. File-by-File Technical Reference

- [`AgentCard.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/AgentCard.tsx) (41 lines): Renders individual specialist agent cards (`Ingestion`, `Validation`, `Risk Scorer`, `XAI Explainer`, `Decision`, `Audit`) with staggered CSS entrance delays (`index * 70ms`), active status dot indicators, and chain connectors.
- [`AuditTrail.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/AuditTrail.tsx) (157 lines): Renders the chronological execution timeline for returned `AuditTrailEntry[]` records, formatting agent labels (`humanizeAgent`), semantic tone badges (`success`, `warning`, `danger`, `neutral`), step timestamps, and risk score percentages.
- [`ScoreGauge.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/ScoreGauge.tsx) (97 lines): Animated radial SVG fraud score meter (`RADIUS = 62`) using cubic ease-out `requestAnimationFrame` interpolation (`1,100 ms`), respecting `prefers-reduced-motion`, with dynamic color gradients for safe (`#7ad9a8`) vs. flagged (`#f4b26b`) verdicts.
- [`ChatBox.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/ChatBox.tsx) (309 lines): Floating drawer AI Fraud Analyst copilot powered by Node `/api/chat` (Google Gemini 2.0 Flash), offering quick-suggestion prompts, auto-scroll, error diagnostics when `GEMINI_API_KEY` is missing, and message retry handling.

> [!NOTE]
> **Backend Chat Cascade Clarification (Verified 2026-11-11):** On the backend ([`backend/node-api/src/routes/chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts), `221` lines), `POST /api/chat` routes through a 3-tier cascade (`Approch-1` `:8001/api/chat` with `4xx` pass-through $\rightarrow$ OpenRouter `OPENROUTER_MODEL` defaulting to `"openrouter/free"` / Gemini `GEMINI_MODEL` defaulting to `"gemini-3.5-flash-lite"` $\rightarrow$ deterministic `buildOfflineConsensus`). `ChatBox.tsx` displays the fallback `GEMINI_API_KEY` diagnostic message only if the HTTP request itself returns a non-OK failure.
