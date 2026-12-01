# Gateway Route Controllers (`backend/node-api/src/routes/`)

## 1. Directory Overview

This directory houses the Express router controllers managing health checks, reverse proxy routing, and conversational AI.

---

## 2. File Inventory

- [`health.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/health.ts): Exposes `GET /api/health` returning JSON `{ status: "ok" }`.
- [`ml.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/ml.ts): Proxies `POST /api/ml/predict` and `POST /api/dl/predict` to the Python FastAPI microservice (`http://127.0.0.1:8000`); aggregates static benchmark metric files (`/api/results/dl/all` and `/api/results/ml`).
- [`chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts): Connects to Google Gemini 2.0 Flash (`@google/generative-ai`), providing conversational auditor assistance on claims risk and clinical billing codes.
- [`auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/auth.ts) (`467` lines; earlier `423`): Handles `/api/auth/{demo,register,login,logout,me,save-evaluation}` and `/api/claims/my-history`, exports `requireAuth` (`res.locals.user` via `:8001` `hf_session` or 12h HMAC-SHA256 `node_hf_session` with `crypto.timingSafeEqual`) and `recordNodeChatExchange`, proxying to `:8001` with local temporary persistence (`os.tmpdir()/iiitdwd_fraud_node_auth.json`) when `:8001` is offline.

> [!NOTE]
> **Updated Route Behavior (Verified 2026-11-11):**
> - [`ml.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/ml.ts) (`134` lines) guards `POST /api/dl/predict` and `POST /api/ml/predict` with `requireAuth`, includes **`DenseMLP`** in `:8000` forwarding, and exposes **`GET /api/results/cross-paradigm`** returning stripped cohort summaries from `Approch-1/evaluation/cross_paradigm_validation.json` (`execution_status: "not run"` on `ENOENT`, `503` on parse error).
> - [`chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) (`221` lines) uses a 3-tier copilot cascade: Tier 1 forwards sanitized `{ role, content }` history (`.slice(-10)`) to Approach 1 (`:8001/api/chat`, `60s` timeout, propagating `401`/`403`/`404`/`422` verbatim), Tier 2 calls OpenRouter (`OPENROUTER_MODEL` defaulting to `"openrouter/free"`, grounded by `measuredSummaries()`) or Gemini (`GEMINI_MODEL` defaulting to `"gemini-3.5-flash-lite"`), and Tier 3 returns deterministic `buildOfflineConsensus(...)`.
> - Both [`auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/auth.ts) and [`chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) read `UNIFIED_WEBAPP_URL` (default `"http://127.0.0.1:8001"`), while [`auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/auth.ts) reads `SESSION_SECRET` (dev fallback `"iiitdwd-miniproject2-dev-secret"`) for its fallback token signing.

**Evidence:** `backend/node-api/src/routes/auth.ts`, `backend/node-api/src/routes/chat.ts`, `backend/node-api/src/routes/ml.ts`.
