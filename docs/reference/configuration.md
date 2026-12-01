---
title: "Configuration Reference: Environment Variables"
description: Supported environment variables, secrets, defaults, and optional research configuration keys.
quadrant: reference
audience: [developer, operator, security]
owner: "@varshith"
status: stable
last_reviewed: 2026-12-01
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: [".env", ".env.example", "Approch-1/webapp/app.py", "backend/node-api/src/server.ts"]
---

# Configuration Reference: Environment Variables

This document catalogs every environment variable recognized across the platform.

---

## 1. Cloud LLM and AI Reasoning Keys

| Variable Name | Type | Default | Required | Secret | Where Read | Effect / Description | Example |
|---|---|---|---|---|---|---|---|
| `OPENROUTER_API_KEY` | string | None | Yes (for cloud LLM) | Yes | `Approch-1/webapp/app.py`, `backend/node-api/src/routes/chat.ts` | Primary API key for OpenRouter inference | `sk-or-v1-REDACTED` |
| `OPENROUTER_FALLBACK_KEY` | string | None | No | Yes | `Approch-1/webapp/app.py` | Secondary API key for HTTP 429/401 rotation failover | `sk-or-v1-BACKUP-REDACTED` |
| `OPENROUTER_KEY_POOL` | string | None | No | Yes | `Approch-1/webapp/app.py` | Comma-separated rotation pool of OpenRouter API keys | `sk-or-1,sk-or-2` |
| `OPENROUTER_MODEL` | string | `openrouter/free` | No | No | `Approch-1/webapp/app.py` | Primary LLM model identifier | `openrouter/free` |
| `OPENROUTER_FALLBACK_MODEL` | string | `nvidia/nemotron-3.5-lightning:free` | No | No | `Approch-1/webapp/app.py` | Fallback model identifier | `nvidia/nemotron-3.5-lightning:free` |
| `OPENROUTER_BASE_URL` | string | `https://openrouter.ai/api/v1` | No | No | `Approch-1/webapp/app.py` | OpenAI-compatible base URL for OpenRouter | `https://openrouter.ai/api/v1` |
| `GEMINI_API_KEY` | string | None | No | Yes | `Approch-1/webapp/app.py`, `backend/node-api/src/server.ts` | Google Gemini API key for clinical adjudication | `AIzaSy-REDACTED` |
| `GEMINI_KEY_POOL` | string | None | No | Yes | `Approch-1/webapp/app.py` | Rotation pool for Gemini keys | `key1,key2` |
| `GEMINI_OAUTH_TOKEN` | string | None | No | Yes | `Approch-1/webapp/app.py` | Optional OAuth bearer token for enterprise GCP access | `ya29.REDACTED` |
| `GEMINI_MODEL` | string | `gemini-2.0-flash` | No | No | `Approch-1/webapp/app.py` | Gemini model slug | `gemini-2.0-flash` |
| `GROQ_API_KEY` | string | None | No | Yes | `Approch-1/webapp/app.py` | Groq LPU inference API key | `gsk-REDACTED` |
| `GROQ_KEY_POOL` | string | None | No | Yes | `Approch-1/webapp/app.py` | Rotation pool for Groq keys | `gsk-1,gsk-2` |
| `GROQ_MODEL` | string | `qwen/qwen3.8-27b` | No | No | `Approch-1/webapp/app.py` | Primary Groq model slug | `qwen/qwen3.8-27b` |
| `GROQ_FALLBACK_MODEL` | string | `openai/gpt-oss-120b` | No | No | `Approch-1/webapp/app.py` | Fallback Groq model slug | `openai/gpt-oss-120b` |
| `GROQ_BASE_URL` | string | `https://api.groq.com/openai/v1` | No | No | `Approch-1/webapp/app.py` | Base URL for Groq API | `https://api.groq.com/openai/v1` |
| `FIREWORKS_API_KEY` | string | None | No | Yes | `Approch-1/webapp/app.py` | Fireworks AI key | `fw-REDACTED` |
| `FIREWORKS_KEY_POOL` | string | None | No | Yes | `Approch-1/webapp/app.py` | Key rotation pool for Fireworks AI | `fw1,fw2` |
| `FIREWORKS_MODEL` | string | None | No | No | `Approch-1/webapp/app.py` | Fireworks model slug | `accounts/fireworks/models/llama-v3` |
| `FIREWORKS_BASE_URL` | string | `https://api.fireworks.ai/inference/v1` | No | No | `Approch-1/webapp/app.py` | Base URL for Fireworks | `https://api.fireworks.ai/inference/v1` |
| `XAI_API_KEY` | string | None | No | Yes | `Approch-1/webapp/app.py` | Reserved key slot for xAI Grok | `xai-REDACTED` |
| `TOGETHER_API_KEY` | string | None | No | Yes | `Approch-1/webapp/app.py` | Reserved key slot for Together AI | `tog-REDACTED` |

---

## 2. Infrastructure, Ports, and Microservice Routing

| Variable Name | Type | Default | Required | Secret | Where Read | Effect / Description | Example |
|---|---|---|---|---|---|---|---|
| `PORT` | int | `3000` | No | No | `backend/node-api/src/server.ts` | Listen port for the Node.js Express Gateway | `3000` |
| `ML_SERVICE_URL` | string | `http://127.0.0.1:8000` | No | No | `backend/node-api/src/routes/ml.ts` | Upstream address for Python ML Microservice | `http://127.0.0.1:8000` |
| `UNIFIED_WEBAPP_URL` | string | `http://127.0.0.1:8001` | No | No | `backend/node-api/src/routes/auth.ts`, `ml.ts` | Upstream address for Approach 1 Research Hub | `http://127.0.0.1:8001` |
| `AGENTIC_SERVICE_URL` | string | `http://127.0.0.1:8020` | No | No | `backend/node-api/src/agentic/predict.ts` | Upstream address for Approach 3 Agentic service | `http://127.0.0.1:8020` |
| `AGENTIC_HOST` | string | `127.0.0.1` | No | No | `Approach-3-Agentic-AI/run_agentic.py` | Bind interface for Approach 3 microservice | `127.0.0.1` |
| `AGENTIC_PORT` | int | `8020` | No | No | `Approach-3-Agentic-AI/run_agentic.py` | Bind port for Approach 3 microservice | `8020` |
| `DATABASE_PATH` | string | `database/claims_decision.db` | No | No | `Approch-1/webapp/app.py` | Path to persistent SQLite audit database | `database/claims_decision.db` |
| `WEBAPP_HOST` | string | `127.0.0.1` | No | No | `Approch-1/webapp/app.py`, `START_DEMO.ps1` | Bind interface for Approach 1 Research Hub | `127.0.0.1` |
| `WEBAPP_PORT` | int | `8001` | No | No | `Approch-1/webapp/app.py` | Bind port for Approach 1 Research Hub | `8001` |
| `WEBAPP_DEBUG` | bool | `False` | No | No | `Approch-1/webapp/app.py` | Enable debug logs and hot-reloading | `True` / `False` |
| `ENABLE_DEMO_LOGIN` | bool | `true` | No | No | `Approch-1/webapp/app.py`, `START_DEMO.ps1` | Toggles student demo one-click authentication | `true` / `false` |
| `SESSION_SECRET` | string | `iiitdwd-miniproject2-dev-secret` | No | Yes | `backend/node-api/src/routes/auth.ts` | Secret key used to sign and verify scrypt session cookies | `high-entropy-secret` |
| `OMP_NUM_THREADS` | integer | `2` | No | No | `tests/e2e/run_all_e2e.py`, `PROJECT.md` | CPU inference OpenMP thread bound (enforces PROJECT.md Feature 8 portability invariant) | `2` |

---

## 3. Decision Model Tuning, Authentication & Presentation Settings

| Variable Name | Type | Default | Required | Secret | Where Read | Effect / Description | Example |
|---|---|---|---|---|---|---|---|
| `OPENROUTER_ALLOW_PAID` | bool | `False` | No | No | `Approch-1/src/config.py` | Toggles whether paid OpenRouter slugs are permitted | `true` / `false` |
| `DECISION_MAX_KEYS_PER_PROVIDER` | int | `3` | No | No | `Approch-1/src/config.py` | Max keys attempted from pool on HTTP 401/403/429 | `3` |
| `DECISION_REQUEST_TIMEOUT_SECONDS` | float | `25.0` | No | No | `Approch-1/src/config.py` | Socket inactivity timeout per provider request | `25.0` |
| `DECISION_TOTAL_BUDGET_SECONDS` | float | `45.0` | No | No | `Approch-1/src/config.py` | Total time budget for multi-provider waterfall adjudication | `45.0` |
| `GEMINI_BASE_URL` | string | `https://generativelanguage.googleapis.com/v1beta/openai` | No | No | `Approch-1/src/config.py` | OpenAI-compatible endpoint for Gemini API | URL string |
| `SESSION_TTL_HOURS` | float | `12.0` | No | No | `Approch-1/src/config.py` | Server-side and cookie session lifetime in hours | `12.0` |
| `DEMO_LOGIN_USERNAME` | string | `dev_auditor` | No | No | `Approch-1/src/config.py` | Default username populated when demo login is enabled | `dev_auditor` |
| `EVIDENCE_DIR` | string | None | No | No | `Approch-1/scripts/browser_verify_*.py` | Output directory for Playwright test screenshots | Path string |
| `PRESENTATION_OUTPUT` | string | None | No | No | `submission/scripts/build_presentation.mjs` | Output directory for compiled slide deck | Path string |
| `PRESENTATION_SKILL_DIR` | string | None | No | No | `submission/scripts/build_presentation.mjs` | Path to presentation skill assets | Path string |
| `RUNTIME_NODE_MODULES` | string | None | No | No | `submission/scripts/build_presentation.mjs` | Node modules path for packaging | Path string |
| `RUNTIME_PYTHON` | string | None | No | No | `submission/scripts/build_presentation.mjs` | Python binary path for packaging | Path string |
| `TABM_PACKAGE_DIR` | string | `<repo>/.build/modern-deps` | No | No | `Approch-2-DL/scripts/modern_tabm.py` | Optional local directory containing the hash-pinned TabM dependencies; standard installed packages are used when it is absent | Absolute path to an isolated dependency directory |
| `DOCUMENT_VLM_MODEL` | string | `GEMINI_MODEL` | No | No | `Approch-1/src/document_forensics.py` | Optional model override for the configured document vision provider; only used when that provider path is enabled | Provider model identifier |
| `INVESTIGATION_COST_UNITS` | float | `150` | No | No | `Approch-1/src/claim_intelligence.py` | Assumed investigation cost in the workbook's unspecified units for illustrative decision calculations; not an observed monetary cost | `150` |

**Evidence:** `.env`, `.env.example`, `backend/node-api/src/server.ts`, `Approch-1/webapp/app.py`
