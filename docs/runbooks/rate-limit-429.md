---
title: "Runbook: Cloud LLM Rate Limit & Quota Exhaustion (HTTP 429)"
description: Operational resolution when OpenRouter, Gemini, or Groq returns HTTP 429 Too Many Requests.
quadrant: runbook
audience: [operator]
owner: "@varshith"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
last_drill: 2026-11-11
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/webapp/app.py", ".env"]
---

# Runbook: Cloud LLM Rate Limit & Quota Exhaustion (HTTP 429)

**Severity:** SEV3 | **Alert Source:** HTTP 429 Too Many Requests from Cloud Provider

---

## 1. Summary and Impact
The free-tier quota on OpenRouter or Google Gemini is exhausted during a live presentation or batch run. Unmitigated, this would cause failed adjudications.

---

## 2. Automated Recovery Verification
The platform features an automated key rotation and provider cascade:
1. When `OPENROUTER_API_KEY` receives HTTP 429, it automatically rotates to `OPENROUTER_FALLBACK_KEY`.
2. If all OpenRouter keys are exhausted, the engine cascades to `GEMINI_API_KEY`.
3. If Gemini is rate-limited, it cascades to `GROQ_API_KEY`.
4. If all cloud providers fail, it falls back to the embedded **Deterministic Clinical Heuristic Decision Engine**.

---

## 3. Manual Operator Action (Rotate Keys)

To immediately restore cloud LLM connectivity:
1. Open `.env` at the root.
2. Replace `OPENROUTER_API_KEY` with a fresh key.
3. If no fresh key is available, switch the primary model to local heuristics in `Approch-1/webapp/app.py` or restart the webapp.

**Evidence:** `Approch-1/webapp/app.py`, `.env`, `docs/how-to/operate/rotate-secrets.md`
