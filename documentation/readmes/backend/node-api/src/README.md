# Node API Gateway Source (`backend/node-api/src/`)

## 1. Directory Overview

TypeScript source tree for the Express API Gateway (`http://localhost:3000`). Compiled JavaScript build outputs are emitted to `backend/node-api/dist/` via `npm run build` (`tsc`).

---

## 2. File & Subfolder Map

- [`env.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/env.ts) (29 lines): Pre-import environment loader imported first by `server.ts` so route modules see `process.env` before module-level constants evaluate; calls `process.loadEnvFile()` across `node-api/.env`, `../../Approch-1/.env`, and `../../.env`, exporting `loadedEnvFiles`.
- [`server.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/server.ts) (27 lines): Express application entrypoint. Loads `.env` via `process.loadEnvFile()`, configures permissive `cors()` and `express.json()` middleware, mounts `/api/health`, `/api` (`mlRouter`), `/api/chat`, and `/agentic`, and listens on `process.env.PORT ?? 3000`.
- [`routes/`](routes/README.md): Gateway REST routers (`health.ts`, `ml.ts`, `chat.ts`).
- [`agentic/`](agentic/README.md): Express router (`predict.ts`) executing the `AgenticEnsemble-v1` 4-stage pipeline at `POST /agentic/predict`.
- [`shared/`](shared/README.md): TypeScript wire contracts (`schemas.ts`: `ClaimInput`, `AgentResponse`).
- **Scaffold Placeholder Directories (`controllers/`, `middleware/`, `schemas/`, `services/`):** Reserved `.gitkeep` folders maintained for future layer extraction; active handlers currently live cleanly in `routes/` and `agentic/`.

> [!NOTE]
> **Current Gateway Source Sync (Verified 2026-11-11):**
> - [`server.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/server.ts) is **35 lines**: imports `{ loadedEnvFiles } from './env.js'` first ([`env.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/env.ts) probes `node-api/.env`, `../../Approch-1/.env`, `../../.env`), configures credentialed CORS allowlist (`allowedOrigins` for `127.0.0.1`/`localhost` ports `5173` and `4173`), registers `express.json({ limit: '1mb' })` and structured `requestError` JSON handlers (`400`/`413`/`500`), mounts `/api/health`, `/api` (`authRouter` + `mlRouter`), `/api/chat`, and `/agentic`, logs loaded `.env` paths, and binds explicitly to `127.0.0.1` on `PORT` (`3000`).
> - [`routes/`](routes/README.md) now also includes [`auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/auth.ts) (`423` lines) for cookie/bearer auth (`/api/auth/*`) and user evaluation history (`/api/claims/my-history`), alongside updated [`ml.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/ml.ts) (`133` lines) and [`chat.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/routes/chat.ts) (`173` lines).
> - [`agentic/predict.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/agentic/predict.ts) (`167` lines) proxies live requests to standalone `http://127.0.0.1:8020/agentic/predict` with a 6-rule deterministic fallback (`evaluateClinicalRulesFallback`).
