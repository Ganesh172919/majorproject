---
title: "Technical prompt: India-native product and 1000-user capacity"
description: "Work order for an AI coding agent: INR boundary conversion, seven-language UI, DPDP features, single-host capacity for 50-100 concurrent users, and an offline India feature-contract research track."
quadrant: record
owner: "@ganesh"
status: draft
last_reviewed: 2026-12-01
review_every_days: 90
---

# Technical prompt: India-native product and 1000-user capacity

**How to use this file:** give everything under "Prompt" to a coding agent (Kiro, Claude Code, Cursor, Gemini CLI), or point the agent at this file. Each phase can run as its own session. Phase 8 (research) can run in parallel with a different owner.

**Facts were verified against the repository on 1 December 2026.** Line numbers are approximate (±5).

---

## Prompt

### 0. Role and mission

You are a senior full-stack engineer working in `c:\Users\RAVIPRAKASH\mini-project` on Windows with PowerShell. Read `AGENTS.md` first and follow it.

Your mission:

1. Make the Health Insurance Fraud Intelligence Platform India-native: rupee amounts, Indian number and date formats, IST, seven Indian UI languages, Indian health-insurance terminology, and DPDP Act 2023 privacy features.
2. Make it serve 1000 registered users with 50–100 active at the same time, on this one Windows machine.
3. Set up an offline research track that tests an India-specific feature contract, without touching the served models.

### 1. Decisions already made (do not reopen)

| Topic | Decision |
|---|---|
| Currency | Users enter and see ₹. The Node gateway converts INR to model units with one configured rate, `INR_PER_MODEL_UNIT` (default `83`), before scoring, and converts money in responses back to INR. Models, `preprocessor.joblib` and the frozen 29-feature contract stay unchanged. |
| Retraining with Indian fields | Research only (Phase 8). Nothing from it is served at runtime. |
| Languages | `en-IN` (default), `hi-IN`, `kn-IN`, `ta-IN`, `te-IN`, `mr-IN`, `bn-IN`. |
| Capacity | 1000 registered accounts, 50–100 concurrently active users, this Windows machine, no Docker, no Redis. SQLite in WAL mode, multiple Python worker processes, caching and rate limits. |
| Time | Store UTC. Display Asia/Kolkata with an "IST" label. |

### 2. Hard constraints

**From AGENTS.md, applied to this work:**

1. Do not delete or rewrite anything in `documentation/` (145 files) or `SUBMISSION_VERIFICATION_REPORT.md`. Corrections go into new documents.
2. `ClaimStatus` never enters any training pipeline or preprocessor, including the research track.
3. Identifiers never enter feature vectors. Treat the new Indian identifiers the same way: ABHA number, Aadhaar, policy number, TPA claim number, hospital ROHINI ID. PIN code is high-cardinality; the research track may use it only after mapping it to a state or zone.
4. The three `.env` files hold live API keys. Never print, copy or commit them. New variables go into the `.env.example` files with placeholder values (create `backend/node-api/.env.example` and a root `.env.example` if missing).
5. Do not edit `.joblib` or `.pt` files. Do not write into `Approch-1/models/`, `Approch-2-DL/models/` or `Approch-1/data/processed/`.
6. Keep the approaches decoupled. Approach 1, 2 and 3 code stays in its own folder.

**Project-specific constraints:**

- The wire contract to ml-service (:8000) does not change. Its `ClaimInput` uses `extra="forbid"` and expects exactly 11 fields in model units.
- The 9-tab browser suite (`Approch-1/scripts/browser_verify_complete_suite.py`) must keep passing without edits to its selectors. English stays the default locale. These texts and selectors must still exist in `en-IN`, character for character:
  - Buttons and text: `High-Value Inpatient Surgery`, `Compare All 6 Models Concurrently`, `Simultaneous 6-Model Verification Matrix`, `TabTransformer`, `Compare All 5 DL Architectures`, `Simultaneous 5-Architecture Deep Learning Matrix`, `Adult Under Pediatrics`, `High-Risk Inpatient`, `Pipeline Logs`, `Run Step-by-Step Trace`, `Viva-Voce Defense`, `Q1:`, `Live Batch Portfolio Triage`, `Evaluate Portfolio`, `Hospital Invoicing & Audit`, `Analyze BENCH-1002`, `Healthcare AI System`, `Sign Out`.
  - Selectors: `#login-id`, `#login-pwd`, `button[type='submit']`, `.result-panel`, `.verdict-value`, a `%` inside batch result cells.
  - You may change one of these labels only in the same change that moves the suite to `data-testid` selectors, and you must re-run the suite.
- `submission/START_DEMO.ps1` keeps its current behaviour. Add a new launcher instead (Phase 1E).
- Dev mode (`npm --prefix frontend run dev` on :5173 with the Vite proxy) must keep working.
- Before any schema change or the WAL switch, copy `Approch-1/database/claims_decision.db` (and any `-wal`/`-shm` files) to `.build/db-backups/<UTC timestamp>/`.
- No new cloud calls. No fonts, scripts or styles from CDNs; the demo must work offline.
- New `docs/**/*.md` files need front matter (`title`, `description`, `quadrant`, `owner`, `status`, `last_reviewed`) and LF line endings. Every new environment variable must appear in backticks in `docs/reference/configuration.md`, or `check-config-coverage.py` fails.
- Ask the user before you: add a dependency not listed in section 8, download any dataset, delete files, change authentication behaviour beyond this prompt, or commit or push.

### 3. Current state (verified)

**Machine:** 8 logical CPUs (Intel), 7.7 GB RAM, Windows. Python 3.15.0, Node 24.16.0, uvicorn 0.54.0, FastAPI 0.162.2. `httpx` is installed. Redis, Docker, k6, nginx and Caddy are not installed.

**Services:**

| Port | Service | Process model today |
|---|---|---|
| 5173 | React 19 SPA (`frontend/`), Vite dev server | dev server only; `dist/` is never served |
| 3000 | Node/Express 5 gateway (`backend/node-api/`) | 1 process, `tsx`, bound to 127.0.0.1 |
| 8000 | ml-service (FastAPI): 6 classical + 5 DL models | 1 process, lazy model loading |
| 8001 | Approach-1 portal (FastAPI + Jinja + SQLite), owns accounts, Agent K, decisions, chat, batch, bills | 1 process, `WEBAPP_DEBUG` defaults to True |
| 8020 | Approach-3 agentic rule chain | 1 process |

**India-native gaps:**

- About 30 hard-coded `$` or `(USD)` strings in the SPA: `ClassicalMLPage.tsx` (~287, 301, 325), `DLPage.tsx` (~290, 304, 351), `AgenticPage.tsx` (~220, 257, 273, 497–513), `DecisionPage.tsx` (~162, 169, 247, 287), `ResearchPage.tsx` (~518–520, 556–571, 614, 635–649), `AuthPage.tsx` (~286), `HowToUsePage.tsx` (~25, 61, 67, 97, 140, 147, 452, 553–555).
- Rule thresholds are in model units and their messages print `$`:
  - `Approach-3-Agentic-AI/app/api/predict.py` `_evaluate_clinical_rules` (~85–130): Routine ≥ 6,500; Emergency < 200; income ≤ 53,000 with amount ≥ 6,000; Paper ≥ 8,000. Fields are described "in USD" (~14, 16).
  - Node mirror: `backend/node-api/src/agentic/predict.ts` `evaluateClinicalRulesFallback`.
  - `backend/node-api/src/routes/chat.ts` (~56) offline text "≥$6,500".
  - `Approch-1/src/agentic_engine.py` (~461–465) $15,000 thresholds.
  - `Approch-1/src/billing_pdf_generator.py`: "Billing Currency: USD ($)" (~224), NPIs (~37–65, 121, 163), "CPT Code" column (~244).
- Training ranges (from the workbook): ClaimAmount 100.12–9,997.20; PatientIncome 20,006.87–149,957.52; ClaimDate 2022-07-09 to 2024-07-08; PatientAge 0–99.
- US terminology: CMS-1500/UB-04, CPT, NPI, HIPAA, SIU, US spellings (Orthopedics, Pediatrics) in all four claim forms and `src/types.ts`.
- Existing India pieces to reuse: the 50-case synthetic Indian cohort (`Approch-1/src/indian_agentic_seeder.py`, `claims.is_mock_sample = 2`, `GET /api/benchmark/indian`, `claims.city`), and IST formatting in `frontend/src/components/ExecutionLog.tsx` (~76, 267) and `Approch-1/webapp/static/research.js`.
- No i18n library. Roughly 700–900 user-facing strings across 14 `.tsx` files. `<html lang="en">` is static. `Inter` and `JetBrains Mono` are named in CSS but never loaded. Many labels use `text-transform: uppercase` with letter-spacing and font sizes of 0.65–0.72 rem, which break Indic shaping and readability.
- ICU formatting in Node 24 is inconsistent across Indian locales: `en-IN` gives `₹1,50,000.00` and compact `₹1.5L` / `₹2.5Cr`. `kn-IN` and `te-IN` give `₹150,000.00`. `mr-IN` and `bn-IN` switch to native digits (`₹१५०,०००.००`, `₹১,৫০,০০০.০০`). Phase 3.4 handles this.

**Capacity gaps:**

- Every service runs one process bound to 127.0.0.1. No rate limiting, compression, helmet, JSON 404, readiness check, metrics or graceful shutdown in the gateway.
- `requireAuth` (`backend/node-api/src/routes/auth.ts` ~213) calls :8001 `/api/auth/me` on every protected request with a 2.5 s timeout and no cache.
- The gateway fallback store (`os.tmpdir()/iiitdwd_fraud_node_auth.json`) uses `readFileSync`/`writeFileSync` and `scryptSync` on the event loop. Writes are not atomic. History caps are global across all users (200 evaluations, 100 chats). When :8001 is slow, logins and registrations silently land in this file instead of SQLite. `SESSION_SECRET` falls back to a constant.
- `backend/node-api/src/routes/ml.ts` re-reads metric JSON files with `readFileSync` on every request; `cross_paradigm_validation.json` is several MB.
- SQLite (`Approch-1/src/database.py`): `journal_mode=delete`, a new connection per call.
- Sessions: one `users.session_token` column per user (`database.py` ~634). Each login replaces the previous session, so 100 students sharing `ganesh` sign each other out.
- Per-process state in :8001 that breaks with more than one worker:
  - `_login_failures` (`Approch-1/src/auth_and_chat.py` ~51), keyed on `request.client.host`. Behind the gateway every request comes from 127.0.0.1.
  - `REQUEST_LOG` deque (`Approch-1/webapp/app.py` ~147).
  - Provider cooldowns `_decisions_cooldown`, `_groq_cooldown_until`, `_gemini_cooldown_until` (`Approch-1/src/decision_model.py` ~76).
  - `PDF_LOCK` thread lock (`Approch-1/webapp/library.py` ~37).
- `demo_login_available` (`auth_and_chat.py` ~150) checks for a loopback client. Because the gateway proxies from 127.0.0.1, any LAN user reaching the gateway counts as local today. Also, `resolve_current_user` (~133) rejects demo and student accounts when demo login is unavailable.
- Session expiry uses naive local `datetime.now()` (`database.py` ~98).
- Passwords use PBKDF2-SHA256 with 600k iterations. That is correct but CPU-heavy, so a burst of logins at the start of a class will queue.
- ml-service loads models lazily (`lru_cache`), has no warm-up, no torch thread cap, and "Compare All" sends 6 (or 5) separate HTTP requests that each repeat preprocessing.
- :8020 keeps its audit log in an in-process `deque(maxlen=500)`. Its per-request work is under a millisecond.
- Cloud LLMs are free tiers (OpenRouter free models, Groq, Gemini) with a 25 s request and 45 s total budget. They will rate-limit well before 100 users.
- The only concurrency test (`Approch-1/scripts/stress_test_concurrency.py`) runs 25 concurrent requests against :8001.
- `AGENTS.md` says `START_DEMO.ps1` starts :5173, :3000, :8000 and :8001. It starts only :8001 (`Approch-1/scripts/run_webapp.py`).

If any fact above turns out wrong, stop, tell the user, and adjust the plan.

### 4. Target architecture (single host)

```
Browsers (this PC or LAN, 50–100 active users)
        │  http(s)://<host>:3000
        ▼
Node gateway :3000 — 1 process
  serves frontend/dist · /api/* · /agentic/*
  rate limits · auth cache · in-flight caps · INR ↔ model-unit conversion
        ├── ml-service :8000      uvicorn, 2 workers, 127.0.0.1
        ├── portal     :8001      uvicorn, 2 workers, 127.0.0.1 ── SQLite (WAL)
        │                         └── cloud LLMs: consent-gated, capped, cached
        └── agentic    :8020      1 process, 127.0.0.1
```

- **One Node process is deliberate.** Gateway work is I/O-bound, one event loop handles 100 users, and in-memory rate limits and caches stay exact without Redis.
- **Memory budget:** measure working sets with `Get-Process`. Target a total of 4.5 GB or less across all services so the OS and a browser fit in 7.7 GB. If 2 workers each for ml-service and the portal exceed that, drop the portal to 1 worker and record why.
- **uvicorn workers on Windows:** uvicorn 0.54 `--workers` uses the spawn start method, and Windows users have reported Ctrl+C and startup deadlock problems. Verify start, serve and stop with a smoke test. If it is unreliable, run two single-process instances on adjacent ports (8000/8002, 8001/8003) and have the gateway round-robin across `ML_SERVICE_URLS` and `UNIFIED_WEBAPP_URLS` (comma-separated). Sessions live in SQLite, so either portal instance can serve any user.
- **Sizing workload** (per active user per minute at peak): 2 single predictions, 0.3 compare-all, 0.5 `/agentic/predict`, 0.2 Agent K investigations, 0.1 decision runs, 0.3 chat messages, 2 static GETs. At 100 users that is about 40 LLM-backed requests per minute, which is more than the free tiers allow. Hence per-user LLM limits, a global LLM concurrency cap, an LLM response cache and a labelled heuristic fallback.

### 5. Work plan

Work phase by phase. After each phase, run its exit checks and give the user a short summary before continuing.

#### Phase 0 — Baseline and safety net

1. Run `git status`. Record the branch and any uncommitted changes. Do not touch changes you did not make.
2. Back up the SQLite database as described in section 2.
3. Run these and save output to `.build/india-capacity/baseline/`:
   - `python scripts/docs/check-no-deletions.py`
   - `python scripts/docs/doc-freshness.py`
   - `python scripts/docs/check-config-coverage.py`
   - `python tests/e2e/run_all_e2e.py`
   - `python -m pytest tests/adversarial/test_model_contracts_adversarial.py`
   - `python Approch-1/scripts/test_target_leakage_firewall.py` and `python Approch-1/scripts/test_adversarial_leakage_firewall.py`
   - `npm --prefix frontend run build` and `npm --prefix backend/node-api run build`
   - `python Approch-1/scripts/browser_verify_complete_suite.py` (needs :8000, :8020, :8001, the gateway and Vite running)
4. Write the load-test harness (Phase 7.1) first and record a baseline at 25 and 100 virtual users against the current stack.

**Exit:** a baseline report listing every check as pass or fail. Failures that exist before your changes are marked pre-existing.

#### Phase 1 — Capacity foundations

**1A. Portal :8001 and SQLite (`Approch-1/`)**

1. In `init_db`, set `PRAGMA journal_mode=WAL` (it persists in the file). In `get_connection`, set `synchronous=NORMAL`, `foreign_keys=ON` and keep `busy_timeout=30000`. Start write transactions with `BEGIN IMMEDIATE`. Keep transactions short and never make network calls inside one.
2. Add `user_sessions(id, user_id, token_hash UNIQUE, created_at_utc, expires_at_utc, last_seen_at_utc, user_agent_hash)` with indexes on `token_hash` and `user_id`.
   - Migrate existing `users.session_token` values into it.
   - `get_user_by_token` reads the new table. Logout deletes only the current session. Add "sign out other sessions".
   - Leave the old columns in place but stop writing them.
   - Use timezone-aware UTC for all expiry times.
3. Move the login throttle to a `login_failures(key, failed_at_utc)` table. Key it on the real client IP plus the lowercase identifier. Read the client IP from `X-Forwarded-For` only when the direct peer is 127.0.0.1 (run uvicorn with `--proxy-headers --forwarded-allow-ips 127.0.0.1`). This also makes `demo_login_available` see LAN users as non-local.
4. Keep PBKDF2 at 600k iterations. Make sure login and register hash passwords off the event loop (a sync `def` route or `run_in_threadpool`). Measure a burst of 50 simultaneous logins.
5. Replace `REQUEST_LOG` with a `request_telemetry` table (user_id, request_id, ts_utc, method, route pattern, status, latency_ms). Keep the newest 200 rows per user for the UI.
6. Move provider cooldowns into a `provider_state(provider_model, cooldown_until_utc, reason)` table that `ClaimDecisionModel` reads and writes, so a 429 seen by one worker pauses all workers.
7. LLM controls:
   - A per-worker semaphore, `LLM_MAX_CONCURRENCY_PER_WORKER` (default 2).
   - A cache table `llm_cache(key_sha256, model, language, response_json, created_at_utc)`. The key is the SHA-256 of the exact provider request packet plus model and language. TTL is `LLM_CACHE_TTL_SECONDS` (default 86400).
   - When the cap is full or the budget runs out, use the existing local heuristic and say why in `decision_source` / `provider_fallback_reason`.
8. Replace `PDF_LOCK` with atomic writes (temp file plus `os.replace`) so two workers cannot corrupt a generated file.
9. `Approch-1/scripts/run_webapp.py`: read `WEBAPP_WORKERS` (default `1`, so `START_DEMO.ps1` behaves as before). When it is above 1, pass `workers=` with the import string, inside `if __name__ == "__main__":`.
10. Paginate `GET /api/claims/my-history` with `limit` (default 50, max 200) and `before_id`. Add the indexes its queries need; check with `EXPLAIN QUERY PLAN`.
11. Add `Approch-1/scripts/seed_load_test_users.py --db <path> --count 1000`. It must refuse to run against the default database path.

**1B. ml-service :8000**

1. Add a lifespan warm-up that loads the preprocessor, 6 classical and 5 DL models at startup. Add `GET /health/ready`, which returns 503 until loading finishes. Keep `GET /health`.
2. Call `torch.set_num_threads(TORCH_NUM_THREADS)` (default 1). The launcher sets `OMP_NUM_THREADS`, `MKL_NUM_THREADS` and `OPENBLAS_NUM_THREADS` to 1.
3. Add `POST /predict/ml/compare` and `POST /predict/dl/compare`. Each takes one `ClaimInput`, preprocesses once, scores every model and returns `{results: PredictionResponse[], total_latency_ms}`. Keep all existing endpoints unchanged.
4. Run with `--workers 2` (`ML_WORKERS`).

**1C. Agentic :8020**

1. Keep one process: the work is sub-millisecond and the in-process audit log stays complete.
2. Read CORS origins from `AGENTIC_CORS_ORIGINS` (default: the current four).

**1D. Node gateway :3000**

1. Serve `frontend/dist` (`FRONTEND_DIST_DIR`, default resolved to `frontend/dist`):
   - `/assets/*` with `Cache-Control: public, max-age=31536000, immutable`.
   - `index.html` with `Cache-Control: no-cache`.
   - SPA fallback for GET requests outside `/api` and `/agentic`.
   - A JSON 404 for unknown `/api/*` paths.
2. Bind to `GATEWAY_HOST` (default `127.0.0.1`). Read CORS origins from `CORS_ALLOWED_ORIGINS` (default: the current four).
3. Add `helmet` (CSP: self only, fonts self, images self and `data:`, connect self), `compression`, and `express-rate-limit` with its memory store, which is exact with one process. Defaults, all overridable by env:

   | Scope | Limit | Key |
   |---|---|---|
   | All routes | 300 per minute | client IP |
   | `/api/ml/*`, `/api/dl/*`, `/agentic/*`, `/api/agentic/*` | 60 per minute | signed-in user, else IP |
   | `/api/decision/custom`, `/api/chat` | 6 per minute | signed-in user, else IP |
   | `/api/batch/evaluate` | 4 per minute | signed-in user |
   | `/api/auth/login` | 10 per minute | client IP |
   | `/api/auth/register` | 5 per hour | client IP |

   A limited request gets HTTP 429, a `Retry-After` header and `{error_code: "RATE_LIMITED", retry_after_s}`.
4. Cap in-flight requests per upstream: `UPSTREAM_MAX_INFLIGHT_ML` (32), `UPSTREAM_MAX_INFLIGHT_PORTAL` (32), `UPSTREAM_MAX_INFLIGHT_LLM` (8). Queue briefly (at most 5 s), then return 503 `{error_code: "BUSY"}`. Write this as a small in-repo module; do not add a package for it.
5. Auth cache: key is the SHA-256 of the session cookie value, value is the user. TTL `AUTH_CACHE_TTL_SECONDS` (default 30), at most 5000 entries (LRU). Evict on logout through the gateway. Never cache a failed lookup.
6. Forward `X-Forwarded-For` (the client socket address) and `X-Request-ID` to every upstream. Accept an inbound `x-request-id` only if it is at most 64 characters of `[A-Za-z0-9-]`; otherwise generate one.
7. Load result files at startup and re-read one only when its mtime changes (async `stat`, at most every 10 s). Strip `records` from the cross-paradigm report once, at load time.
8. Fallback JSON store: add `AUTH_FALLBACK_MODE` = `off` | `on`.
   - `on` stays the default outside production, for the legacy offline demo. The platform launcher sets `off`.
   - When `off` and :8001 is unreachable, auth routes return 503 `{error_code: "ACCOUNT_SERVICE_UNAVAILABLE"}` and no account is written to the temp file.
   - When `on`, use async file I/O, atomic temp-file-plus-rename writes, async `crypto.scrypt`, per-user history caps instead of global ones, and allow the demo fallback only for loopback clients.
9. When `NODE_ENV=production`, refuse to start if `SESSION_SECRET` is unset or equals the old default.
10. Health: add `/api/health/live` and `/api/health/ready`. Ready checks the three upstream health endpoints, with the result cached for 5 s. Keep `/api/health`.
11. Metrics: `GET /api/metrics`, loopback only. Report per-route counts by status, p50/p95/p99 latency from a fixed-size reservoir, in-flight per upstream, rate-limit and BUSY counts, and auth-cache hit rate.
12. Graceful shutdown on `SIGINT`, `SIGBREAK` and `SIGTERM`: stop accepting new connections and wait up to 10 s.
13. Add a `start:prod` script (`node dist/server.js`). Replace every `"latest"` version in `backend/node-api/package.json` and `frontend/package.json` with the exact version currently in the lockfile. Do not upgrade anything.
14. Use the JSON logger everywhere (replace `console.error` in `ml.ts` and `chat.ts`). Log route patterns, not raw paths, so claim IDs stay out of info logs.
15. Restrict the PDF `Content-Disposition` filename to `[A-Za-z0-9_-]`.

**1E. Launcher**

1. Add `submission/START_PLATFORM.ps1` with switches `-Lan`, `-Demo` and `-SkipBuild`:
   - Sets the thread variables, `NODE_ENV=production`, `WEBAPP_DEBUG=false`, `AUTH_FALLBACK_MODE=off`, worker counts, and `ENABLE_DEMO_LOGIN=false` unless `-Demo` is given.
   - Builds the frontend and gateway when needed.
   - Starts all four services, writing logs to `.build/platform-logs/`.
   - Waits up to 120 s for every readiness endpoint, then prints the URL (the LAN address with `-Lan`, which binds the gateway to `0.0.0.0`).
   - Ctrl+C stops every child process.
   - With `-Lan`, prints (does not run) the firewall command, which needs an admin shell: `New-NetFirewallRule -DisplayName "Fraud Platform 3000" -Direction Inbound -LocalPort 3000 -Protocol TCP -Action Allow -Profile Private`.
2. With demo login off, the seeded demo and student accounts cannot sign in (`resolve_current_user` ~133). The browser suite signs in as `ganesh`, so run it in dev mode or with `-Demo`.
3. Update `AGENTS.md` section 2 additively: add the new launcher and state what `START_DEMO.ps1` actually starts.

**Phase 1 exit:**

- All Phase 0 checks still pass, or fail only where they failed before.
- With two portal workers: a session created by one worker is valid on the other (50 repeated `/api/auth/me` calls all succeed); the login throttle is shared; a provider cooldown set by one worker is seen by the other.
- At 100 virtual users, non-LLM routes meet the targets in 7.2.

#### Phase 2 — INR at the boundary

1. **Shared rate.** `INR_PER_MODEL_UNIT` (float above 0, default 83) is read by the gateway, :8001 and :8020 from the existing `.env` loading. The gateway exposes `GET /api/config`:
   ```json
   {
     "currency": "INR",
     "inr_per_model_unit": 83,
     "training_ranges": {
       "ClaimAmount": {"min_inr": 8309.96, "max_inr": 829767.6},
       "PatientIncome": {"min_inr": 1660570.21, "max_inr": 12446474.16},
       "ClaimDate": {"min": "2022-07-09", "max": "2024-07-08"},
       "PatientAge": {"min": 0, "max": 99}
     },
     "default_locale": "en-IN",
     "supported_locales": ["en-IN", "hi-IN", "kn-IN", "ta-IN", "te-IN", "mr-IN", "bn-IN"],
     "timezone": "Asia/Kolkata",
     "portal_url": "http://127.0.0.1:8001",
     "demo_login_available": false
   }
   ```
   Compute the ranges from the rate; don't hard-code them. `portal_url` comes from `PUBLIC_PORTAL_URL`.
2. **Conversion module.** `backend/node-api/src/shared/currency.ts` with `inrToUnits`, `unitsToInr` (INR rounded to 2 decimals) and explicit allowlists:
   - Request money fields: `ClaimAmount`, `PatientIncome`, `claim_amount`, `patient_income`, and the same fields inside `claims[]` for batch requests.
   - Response money fields: every money value the UI renders. This includes batch portfolio `ClaimAmount`/`PatientIncome`, Agent K counterfactual and nearest-neighbour amounts, bill `unit_price`/`total`/`total_billed`, history `claim_amount`, and money values in rule `params`.
   - Build the response list by recording real responses from every route the frontend calls. Save sanitised fixtures (no personal data) under `backend/node-api/test/fixtures/` and test the mapper against them.
3. **Contract.** The frontend always sends INR. The gateway converts before every upstream call (:8000, :8001, :8020 and the Node fallback rules) and converts money in responses back to INR. Responses gain `amount_currency: "INR"` and `inr_per_model_unit`. The gateway strips India metadata fields (Phase 3.6) before calling :8000 and :8020.
4. **Out-of-range warnings.** When converted `ClaimAmount` or `PatientIncome`, the `ClaimDate` year, or `PatientAge` above 99 fall outside the training range, the gateway adds `input_warnings: [{field, code: "OUTSIDE_TRAINING_RANGE", value_inr, min_inr, max_inr}]`. Do not clamp or reject. The UI shows the warning beside the verdict in all four paradigms. At 83 the claim range is ₹8,310–₹8,29,768 and the income range is ₹16,60,570–₹1,24,46,474 per year, so most Indian incomes and many OPD claims will trigger the warning, as will any 2025 or 2026 claim date. That is expected and must be visible.
5. **Rule messages.** Thresholds stay in model units, so rule behaviour does not change.
   - Approach 3 `_evaluate_clinical_rules` and the Node `evaluateClinicalRulesFallback` add `params` to each finding (for example `{amount_units, threshold_units}`) and render `detail` in INR with Indian grouping.
   - Do the same for the `chat.ts` offline text, the `agentic_engine.py` messages (~461) and the decision-model heuristic narratives.
   - Keep every `rule` code unchanged.
6. **LLM prompts in :8001.** Present money to the model in INR and say the amounts are Indian rupees. Pass `response_language` (Phase 3.8). Never send names, IDs, PIN code or state to a cloud provider. Add a test asserting the provider packet keys match a fixed allowlist.
7. **Bills.** Render bill JSON and newly generated PDFs in INR: "Billing currency: INR (₹)", "ROHINI ID" instead of NPI for hospitals, "Doctor registration no." for physicians, and "Procedure / package code" instead of "CPT Code". Do not regenerate or overwrite the 150 existing PDFs in `Approch-1/database/benchmark_bills/`; their SHA-256 hashes are evidence. Generate INR variants into a new folder, on demand only.
8. **Equivalence tests.**
   - For each of the 11 models, the score for an INR request through the gateway equals the score for the matching direct model-unit request to :8000, within 1e-9, for 100 random in-range claims.
   - INR → units → INR round trips stay within ₹0.01.

**Phase 2 exit:** no `$` or `USD` is visible anywhere in the SPA. Text that describes the original dataset says "dataset units". The equivalence and leakage tests pass.

#### Phase 3 — i18n framework, Indian formatting and terminology (frontend)

1. **Framework.** Add `i18next`, `react-i18next` and `i18next-browser-languagedetector`.
   - Catalogs live at `frontend/src/i18n/locales/<locale>/<namespace>.json`. Use one namespace per page plus `common`, `enums`, `errors`, `rules` and `privacy`. Load catalogs with dynamic `import()` so only the active locale is fetched.
   - Put a language picker in the header. Store the choice in `localStorage`, and in a new `users.preferred_locale` column when signed in. Update `<html lang>` on change.
   - Missing keys call `console.error` in dev and test builds (so the browser suites catch them) and fall back to English in production.
2. **Extraction.** Move every user-facing string in the 14 `.tsx` files into `en-IN`. This includes `TABS`, `PRESETS`, `AGENTS`, `QUICK_PROMPTS`, `SUGGESTIONS`, `VIVA_QUESTIONS`, logbook prose, placeholders, `aria-label`, `title` and alert text. Use ICU interpolation and plurals; never concatenate translated fragments.
3. **Wire values are never translated.** Display enums through keys such as `enums.ClaimType.Inpatient`. Map server enums (`Fraud`, `Legitimate`, `ESCALATED_TO_SIU`, `MANUAL_REVIEW`, `ROUTINE_REVIEW`, rule codes) to keys, and show unknown values raw.
4. **Formatting.** `frontend/src/lib/format.ts` is the only place that formats money, numbers, percentages and dates.
   - Money and numbers always use `Intl.NumberFormat('en-IN', …)` whatever the UI language. That gives Latin digits and lakh/crore grouping everywhere, avoiding the ICU inconsistencies in section 3.
   - Compact amounts use your own helper with translated unit words (`common.units.lakh`, `common.units.crore`), for example "₹1.5 lakh".
   - Percentages use `Intl.NumberFormat('en-IN', {style: 'percent'})`.
   - Dates and times use `Intl.DateTimeFormat(`${uiLocale}-u-nu-latn`, {timeZone: 'Asia/Kolkata'})`. In `en-IN`, date-only values show as DD/MM/YYYY. Times carry an "IST" label.
   - Replace every bare `toLocaleString()`, `toLocaleTimeString()` and `toFixed(n) + '%'`.
   - ₹ inputs accept digits with optional Indian or Western commas and decimals. Show a live formatted preview under the field (for example "₹1,50,000 (₹1.5 lakh)").
5. **Indian terminology.** These are `en-IN` display labels; wire values stay as they are.

   | Current | en-IN label |
   |---|---|
   | Claim Amount (USD) | Claim amount (₹) |
   | Patient Income (USD), Patient Annual Income (USD) | Patient annual income (₹) |
   | Orthopedics, Pediatrics (option labels) | Orthopaedics, Paediatrics |
   | General Practice | General medicine (GP) |
   | Inpatient / Outpatient | Inpatient (IPD) / Outpatient (OPD) |
   | Routine | Routine check-up |
   | Online / Paper / Phone | Online (insurer or TPA portal) / Paper claim form / Phone (call centre) |
   | SIU, ESCALATED_TO_SIU | Fraud investigation unit (SIU) / Escalate to fraud investigation |
   | CMS-1500 / UB-04 | Hospital bill and claim form |
   | CPT code | Procedure / package code |
   | NPI | ROHINI ID (hospital), Doctor registration no. |
   | HIPAA (viva and docs text) | DPDP Act, 2023 |
   | Cluster | Patient cohort (K-means cluster 0–3) |

   - The exception list in section 2 wins over this table until the suite moves to `data-testid`.
   - Background text may cite the IRDAI (Insurance Fraud Monitoring Framework) Guidelines, 2025, in effect from 1 April 2026. Do not claim the tool complies with them. Verdicts remain recommendations for a human reviewer.
6. **India claim metadata (not model inputs).** Add a collapsible section, "Policy and hospital details (not used by the models)", to all four claim forms:
   - Claim mode: Cashless / Reimbursement.
   - Policy type: Individual / Family floater / Group / Government scheme (for example PM-JAY).
   - TPA name: free text, at most 80 characters.
   - Hospital network status: Network / Non-network.
   - State or UT: 36 options with ISO 3166-2:IN codes.
   - PIN code: 6 digits, first digit 1–9.
   - Do **not** collect ABHA numbers, Aadhaar or policy numbers. Nothing uses them, and data minimisation applies.
   - The gateway strips these fields before calling :8000 and :8020. :8001 accepts them in an optional `india_metadata` object on its `ClaimInput` (everything else stays `extra="forbid"`) and stores them in new nullable `claims` columns.
   - Add these fields to the excluded-field lists and to the leakage tests: scores must not change when they vary.
7. **Fonts and typography.**
   - Self-host Noto Sans plus Noto Sans Devanagari (hi, mr), Kannada, Tamil, Telugu and Bengali through `@fontsource/*` packages (woff2, `font-display: swap`). Load only the active script's font.
   - Fix the Latin font: either self-host Inter or switch Latin text to Noto Sans.
   - For `:lang(hi)`, `:lang(mr)`, `:lang(kn)`, `:lang(ta)`, `:lang(te)` and `:lang(bn)`: `letter-spacing: normal`, `text-transform: none`, minimum font size 0.8 rem, line height at least 1.5. Move inline uppercase and letter-spacing styles into classes so these rules apply.
8. **Server text in the user's language.**
   - The frontend sends the picker's locale in `Accept-Language`, and the gateway forwards it to :8001.
   - LLM prompts ask for that language.
   - Heuristic narratives in :8001 and rule findings gain `reason_codes` with params, so the UI renders them from catalogs.
   - Any server text that is still English-only is shown with a small "English" tag.

#### Phase 4 — Translations

1. Write the glossary first: `docs/reference/localization.md` with about 60 domain terms in all seven languages (claim, policy, insured person, cashless, reimbursement, TPA, pre-authorisation, hospitalisation, fraud, risk score, reviewer, and so on). Translate the catalogs against it.
2. Create `hi-IN`, `kn-IN`, `ta-IN`, `te-IN`, `mr-IN` and `bn-IN` catalogs for every key. Keep model names, metric names (PR-AUC, F1), code identifiers and file names in English.
3. Each catalog has `"_meta": {"reviewed": false, "reviewer": null}`. For unreviewed locales the UI shows "Translation not yet reviewed by a native speaker". Machine-drafted translations must never be marked reviewed.
4. Add `npm --prefix frontend run i18n:check`. It exits 1 on missing keys, unused keys, mismatched placeholders or empty values in any locale.
5. Translate the privacy notice and consent text (Phase 5) into all seven languages.

#### Phase 5 — DPDP Act 2023 and DPDP Rules 2025

Context: the DPDP Rules were notified on 13 November 2025. Consent Manager provisions apply from 13 November 2026, and most Data Fiduciary duties from 13 May 2027. Build these as product features now. This is engineering work, not legal advice; the faculty owner must review the notice text before use.

1. **Privacy notice** at `/?tab=privacy`, linked from the footer and the registration form. It is itemised:
   - Data collected: account (name, username, email, role), claim inputs the user types, chat messages.
   - Purposes, and how long each kind of data is kept.
   - Cross-border processing by cloud LLM providers.
   - Rights, and the grievance contact (`GRIEVANCE_CONTACT_EMAIL`).
   - Notice version (`PRIVACY_NOTICE_VERSION`).

   Provide it in all seven languages. The Act allows notices in English or any Eighth Schedule language, and all six Indic choices are Eighth Schedule languages.
2. **Consent at registration.** Show unticked checkboxes:
   - Required: account and saved evaluation history.
   - Optional: send de-identified evidence summaries to cloud LLM providers outside India.
   - "I am 18 or older." The demo does not process children's data; verifiable parental consent is out of scope.

   Store choices in `consent_records(id, user_id, purpose, granted, notice_version, language, created_at_utc, withdrawn_at_utc)`. Without the optional consent, decision and chat routes use the local heuristic and say so.
3. **Rights in the profile.**
   - Withdraw or grant the optional consent at any time, as easily as it was given.
   - Download my data: `GET /api/me/export` returns JSON.
   - Correct name and email.
   - Delete account: `DELETE /api/me` after re-entering the password. It removes the user, sessions, consents, chats, and the evaluations and claims the user owns, and keeps a minimal erasure receipt with no personal data. Benchmark rows (`is_mock_sample` 1 or 2) are untouched.
4. **Retention.**
   - `DATA_RETENTION_DAYS` (default 365) applies to chats, evaluations and user-entered claims. Inactive accounts are deleted after the same period.
   - Cleanup runs at startup and daily.
   - Security logs (logins, failed logins, erasures; no claim content) are kept for 365 days, matching the one-year log floor in Rule 6.
5. **Banner** on every claim form: "Research demo on synthetic data. Do not enter real patient information."
6. **Security.**
   - Cookies get `secure` when served over HTTPS.
   - Optional HTTPS on the gateway through `TLS_CERT_PATH` and `TLS_KEY_PATH`. Document how to create a local certificate; do not create certificates silently.
   - No request bodies in logs. The Node fallback store is off in platform mode.
7. **Runbook** `docs/runbooks/personal-data-breach.md`: contain, assess, inform the Data Protection Board and affected users without delay (Rule 7 asks for a detailed report within 72 hours), and keep evidence.
8. **Policy doc** `docs/explanation/security/dpdp-privacy.md` (`quadrant: policy`) describing all of the above and the data-residency position: everything is stored on this machine in India; only de-identified summaries leave, and only with consent.

#### Phase 6 — Frontend performance and UX

1. Load each page with `React.lazy` and `Suspense`. Keep `?tab=` deep links working and update the URL on tab change with `pushState`, handling `popstate` so the back button works.
2. Use one `apiFetch` in `frontend/src/lib/api.ts` for all calls:
   - Timeouts: 20 s by default, 50 s for LLM routes.
   - Map JSON error codes to translated messages, and show a countdown on 429.
   - Use `credentials: 'same-origin'`.
   - The `ExecutionLog` wrapper around `window.fetch` must keep working.
3. Cache `/api/config`, `/api/results/*` and `/api/decision/models` in memory for 5 minutes.
4. "Compare All" uses the new compare endpoints (one request) and falls back to the parallel calls if they are unavailable. Keep the matrix headings.
5. ChatBox sends only the last 6 turns, and renders `**bold**` and line breaks with a safe renderer (no `dangerouslySetInnerHTML`).
6. Paginate the AuthPage history, 50 per page.
7. Replace the hard-coded `http://127.0.0.1:8001` links (`HomePage.tsx` ~16, `ResearchPage.tsx` ~268–621) with `portal_url` from `/api/config`. Show the demo credentials text (`AuthPage.tsx` ~397) only when `demo_login_available` is true. Make the password hint say 8 characters, matching the server rule.
8. Mobile at 360 px:
   - Make the nav a horizontally scrollable `role="tablist"`.
   - Fix the fixed grids in `ChatPage.tsx` (`320px 1fr`, ~218) and `HowToUsePage.tsx` (`1fr 1fr`).
   - Turn the viva cards into buttons.
9. Budgets: initial JS at most 150 KB gzip, including the i18n runtime and the `en-IN` common catalog. Measure the font download per locale and report it; target at most 300 KB.

#### Phase 7 — Load test, tuning and documentation

1. **Harness.** `scripts/load/run_load_test.py`, using asyncio and the installed `httpx`:
   - Virtual users with 3–10 s think time, following the workload mix in section 4.
   - Ramp from 0 to 100 users over 2 minutes, then hold for 10 minutes.
   - Run against a temporary copy of the database seeded with 1000 accounts (`DATABASE_PATH` override), never the real database.
   - LLM routes use `decision_provider=heuristic` by default. A small separate `--llm` scenario checks the caps and fallback without using up provider quotas.
   - Write `.build/load/<timestamp>/report.json` plus a Markdown summary: per-route p50/p95/p99, errors by code, 429 and BUSY counts, and CPU and working set per process sampled every 5 s with `Get-Process`.
2. **Targets at 100 virtual users.** Mark them [Proposed], as in `docs/reference/slo.md`.

   | Measure | Target |
   |---|---|
   | 5xx responses (excluding 503 BUSY) | below 0.5% |
   | 503 BUSY | below 1% |
   | SPA shell and static GETs, p95 | below 300 ms |
   | Single ML or DL prediction, p95 | below 800 ms |
   | Compare endpoints, p95 | below 1.5 s |
   | `/agentic/predict`, p95 | below 500 ms |
   | Agent K investigation, p95 | below 3 s |
   | Decision with heuristic provider, p95 | below 2 s |
   | LLM-backed routes | 100% answer within the 45 s budget, live or as a labelled fallback |
   | `/api/auth/me` with 1000 accounts, p95 | below 100 ms |
   | 50 simultaneous logins | all succeed, p95 below 5 s |
   | Total working set of all services | at most 4.5 GB, no process restarts |

3. **Tuning.** Adjust worker counts and caps from the measurements. Record final numbers in a new section of `docs/reference/limits.md` and in `docs/explanation/architecture/single-host-capacity.md`.
4. **Documentation:**
   - ADR `docs/records/decisions/0011-india-native-localisation-and-inr-boundary.md`.
   - ADR `docs/records/decisions/0012-single-host-capacity.md` (WAL, workers, one gateway process, no Redis).
   - `docs/reference/configuration.md`: every new variable.
   - `docs/how-to/develop/add-translation.md` and `docs/how-to/operate/run-load-test.md`.
   - An additive update to `docs/runbooks/rate-limit-429.md` covering gateway limits and LLM caps.
   - A `CHANGELOG.md` entry.
   - Model card and datasheet addenda noting the INR conversion and out-of-range warnings.

#### Phase 8 — Research track: India feature contract (offline)

**Purpose:** find out how Indian inputs and currency handling affect model behaviour, and state the limits honestly. Nothing here is served at runtime or replaces the frozen 29-feature baseline.

**Location:** `Approch-1/research/india_v1/` for classical models (owner Ganesh) and `Approch-2-DL/research/india_v1/` for the optional DL replication (owner Jagadeshwar). Write outputs only inside those folders and `docs/records/`.

1. **ADR 0013** (status: proposed): research questions, data sources and the leakage firewall for new fields.
2. **RQ1, scale invariance.** Retrain each classical model with `ClaimAmount` and `PatientIncome` multiplied by 83, using identical seeds and splits, and compare test-set scores with the baseline. Scores should be identical up to floating-point error: `StandardScaler` makes z-scores scale-invariant and tree splits depend only on order. Report the maximum absolute score difference and PR-AUC for each model. This is the empirical check behind the Phase 2 design.
3. **RQ2, distribution shift.** Build unlabelled Indian-realistic input profiles (claim amounts and incomes drawn from cited public aggregates; cite every source). Convert them at (a) the market rate of 83 and (b) a purchasing-power-parity rate (take the World Bank ICP value; it is roughly ₹20–22 per international dollar, so verify it). Report the share of inputs outside the training ranges, score distributions, the flag rate per model and the trigger rate per rule. No labels are needed, so make no fraud-accuracy claims.
4. **RQ3, Indian cohort agreement.** Score the 50 synthetic Indian cases (`is_mock_sample = 2`) at both rates with all 11 models and Approach 3. Report pairwise agreement and Fleiss' kappa, and state that the cases are synthetic.
5. **RQ4, india-v1 contract prototype.**
   - Extend a copy of the preprocessor with claim mode, policy type, hospital network status and state mapped to six zones, all one-hot.
   - Generate a clearly labelled synthetic augmentation of the 4,500 rows and train with the same split. Compare the baseline against india-v1 (ablation).
   - Say in every output that any lift reflects the generator's assumptions, not real fraud patterns.
   - Leakage firewall: `ClaimStatus` excluded; no identifiers (ABHA, policy number, TPA claim number, ROHINI ID); PIN only as a zone. Add these checks to the research pipeline's tests.
6. **Real data.** List candidate public sources with licence and access notes, for example IRDAI annual reports and handbooks (aggregates only) and NHA/PM-JAY public dashboards (aggregates). Do not download or ingest any dataset without the user's approval.
7. **Deliverables:** `results/*.json`, figures, a research note at `docs/records/evaluations/india-v1-research.md` (`quadrant: record`), and a model-card addendum.

#### Phase 9 (optional, ask first) — Research portal :8001

Switch the Jinja portal (`Approch-1/webapp/templates/index.html`, 283 KB of inline markup and script) to ₹ and IST formatting. Full translation of the portal is out of scope unless the user asks for it.

### 6. Final verification (run all and report)

1. `python scripts/docs/check-no-deletions.py`
2. `python scripts/docs/doc-freshness.py`
3. `python scripts/docs/check-config-coverage.py`
4. `python tests/e2e/run_all_e2e.py`
5. `python -m pytest tests/adversarial/test_model_contracts_adversarial.py`
6. `python Approch-1/scripts/test_target_leakage_firewall.py` and `python Approch-1/scripts/test_adversarial_leakage_firewall.py`, extended with the India metadata fields
7. `npm --prefix backend/node-api run build` and `npm --prefix backend/node-api test` (`node --test` with `tsx`: currency conversion, money-field mapping against fixtures, rate limits, auth cache, in-flight caps)
8. `npm --prefix frontend run build`, `npm --prefix frontend run i18n:check` and `npm --prefix frontend test` (Vitest: `format.ts`, enum mapping)
9. `python Approch-1/scripts/browser_verify_complete_suite.py` on the dev stack (:5173). It must pass with its selectors unchanged.
10. New `python Approch-1/scripts/browser_verify_locales.py`: for each of the 7 locales and 9 tabs, check zero console errors, `html[lang]` matches, no visible `$` or `USD`, ₹ visible on the four claim tabs, no raw i18n keys, the Indic font applied (computed `font-family`), and save a 360 px screenshot of each tab.
11. `python scripts/load/run_load_test.py --vus 100 --duration 10m` against `submission/START_PLATFORM.ps1`, judged against the targets in 7.2.
12. The two-worker consistency checks from the Phase 1 exit.
13. The equivalence and round-trip tests from Phase 2.8.

Report a table with each check, pass or fail, and the path to its evidence. List anything you could not run and why.

### 7. Deliverables

- **Code:** the changes in Phases 1–6, the new launcher, the load-test harness, the seed script and the new tests.
- **Docs:** ADRs 0011–0013, `localization.md`, `single-host-capacity.md`, `dpdp-privacy.md`, the breach runbook, two how-tos, additive updates to `limits.md`, `slo.md`, `configuration.md` and `rate-limit-429.md`, and a `CHANGELOG.md` entry.
- **Research:** the `india_v1` folders and the research note.
- **Evidence:** `.build/india-capacity/`, `.build/load/` and screenshots.

### 8. Working rules

- Approved new dependencies: `helmet`, `compression`, `express-rate-limit` (gateway); `i18next`, `react-i18next`, `i18next-browser-languagedetector`, `@fontsource/noto-sans` and the five script-specific `@fontsource/noto-sans-*` packages, and `vitest` (frontend). Ask before adding anything else. Pin exact versions.
- New environment variables to document: `INR_PER_MODEL_UNIT`, `PUBLIC_PORTAL_URL`, `GATEWAY_HOST`, `CORS_ALLOWED_ORIGINS`, `AGENTIC_CORS_ORIGINS`, `FRONTEND_DIST_DIR`, `AUTH_FALLBACK_MODE`, `AUTH_CACHE_TTL_SECONDS`, the rate-limit variables, `UPSTREAM_MAX_INFLIGHT_ML`, `UPSTREAM_MAX_INFLIGHT_PORTAL`, `UPSTREAM_MAX_INFLIGHT_LLM`, `ML_SERVICE_URLS`, `UNIFIED_WEBAPP_URLS`, `ML_WORKERS`, `WEBAPP_WORKERS`, `TORCH_NUM_THREADS`, `LLM_MAX_CONCURRENCY_PER_WORKER`, `LLM_CACHE_TTL_SECONDS`, `DATA_RETENTION_DAYS`, `GRIEVANCE_CONTACT_EMAIL`, `PRIVACY_NOTICE_VERSION`, `TLS_CERT_PATH`, `TLS_KEY_PATH`.
- Don't reformat files you are not otherwise changing.
- Commit only when the user asks.

### 9. Questions to ask the user (before the phase noted)

1. Before Phase 1E: will users reach the platform from other devices on the LAN (`-Lan`), or only from this PC?
2. Before Phase 5: which grievance contact email to publish, and who signs off the privacy notice (the faculty adviser)?
3. Before Phase 5.6: is installing a local HTTPS certificate on this machine acceptable?
4. Before Phase 4.3: who are the native-speaker reviewers for each language?
5. Before Phase 2: keep 83 as the rate, or use the current market rate? The research track also reports a purchasing-power rate as an alternative.
