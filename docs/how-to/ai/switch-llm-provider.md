---
title: "How to Switch LLM Providers and Configure Offline Fallbacks"
description: Configure and toggle between OpenRouter, Google Gemini, Groq LPU, and deterministic offline clinical heuristics.
quadrant: how-to
audience: [developer, ai-engineer]
owner: "@varshith"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: [".env", "Approch-1/webapp/app.py"]
---

# How to Switch LLM Providers and Configure Offline Fallbacks

Use this guide when changing the primary cloud reasoning provider or forcing offline clinical heuristic adjudication.

---

## 1. Provider Priority Cascade

When an adjudication request is submitted to `/api/decision/custom`, the engine executes the following priority waterfall:

```mermaid
flowchart TD
    Req[Claim Adjudication Request] --> C1{OpenRouter Available?}
    C1 -->|Yes| P1[OpenRouter: Nemotron / Free]
    C1 -->|No / 429| C2{Gemini Available?}
    C2 -->|Yes| P2[Google Gemini: Flash]
    C2 -->|No / 429| C3{Groq Available?}
    C3 -->|Yes| P3[Groq LPU: Qwen]
    C3 -->|No / Offline| F[Deterministic Clinical Heuristic Engine]
```

---

## 2. Switching Primary Provider via `.env`

To set **Google Gemini** as the primary provider:
1. Open `.env` at the root.
2. Ensure `GEMINI_API_KEY` is populated.
3. In `Approch-1/webapp/app.py` or `.env`, set:
   ```bash
   GEMINI_MODEL="gemini-2.0-flash"
   ```

To set **Groq LPU** for ultra-low latency:
1. Populate `GROQ_API_KEY`.
2. Set:
   ```bash
   GROQ_MODEL="qwen/qwen3.8-27b"
   ```

---

## 3. Forcing Zero-Cost Offline Clinical Fallback

If running a viva demonstration without internet access or when third-party cloud APIs are unavailable:
1. Simply leave cloud API keys blank or unset them in your environment session:
   ```powershell
   $env:OPENROUTER_API_KEY=""
   $env:GEMINI_API_KEY=""
   $env:GROQ_API_KEY=""
   ```
2. The platform automatically detects the absence of external keys and engages the **Deterministic Clinical Heuristic Decision Engine**.
3. Adjudications complete in **0.4 ms** with structured audit findings and transparent reasoning!

**Evidence:** `.env`, `Approch-1/webapp/app.py`, `SUBMISSION_VERIFICATION_REPORT.md`
