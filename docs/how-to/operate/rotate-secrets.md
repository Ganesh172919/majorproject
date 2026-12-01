---
title: "How to Rotate LLM and Gateway Secrets"
description: Operational steps to rotate OpenRouter, Gemini, Groq API keys, and session secrets with zero adjudication downtime.
quadrant: how-to
audience: [operator, security]
owner: "@varshith"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: [".env", "backend/node-api/src/server.ts", "Approch-1/webapp/app.py"]
---

# How to Rotate LLM and Gateway Secrets

Use this guide when an API key has expired, reached its rate limit, or when rotating credentials on a periodic security schedule.

---

## 1. Zero-Downtime LLM Key Rotation Architecture

The platform supports key rotation pools via comma-separated environment variables (`OPENROUTER_KEY_POOL`, `GEMINI_KEY_POOL`, `GROQ_KEY_POOL`). If any key receives an HTTP 429 (Too Many Requests) or HTTP 401 (Unauthorized), the engine automatically cycles to the next key without failing the active transaction.

---

## 2. Steps to Rotate OpenRouter Primary Key

1. Generate a new API key in the OpenRouter dashboard (`https://openrouter.ai/keys`).
2. Open `.env` at the project root.
3. Update `OPENROUTER_FALLBACK_KEY` with the current primary key.
4. Update `OPENROUTER_API_KEY` with the newly generated key:
   ```bash
   OPENROUTER_API_KEY="sk-or-v1-NEW-KEY-HERE"
   OPENROUTER_FALLBACK_KEY="sk-or-v1-PREVIOUS-KEY-HERE"
   ```
5. Append the new key to `OPENROUTER_KEY_POOL`:
   ```bash
   OPENROUTER_KEY_POOL="sk-or-v1-NEW-KEY-HERE,sk-or-v1-PREVIOUS-KEY-HERE"
   ```
6. Gracefully reload the Approach 1 service or Node gateway:
   ```powershell
   # Node gateway automatically re-reads env on restart
   npm --prefix backend/node-api run dev
   ```

---

## 3. Rotating Session Secrets

To rotate `SESSION_SECRET` (used for scrypt cookie signatures):
1. In `.env`, set:
   ```bash
   SESSION_SECRET="your-new-high-entropy-random-secret-here"
   ```
2. Existing active sessions will expire gracefully, requiring users to log in again.

**Evidence:** `.env`, `backend/node-api/src/routes/auth.ts`, `Approch-1/webapp/app.py`
