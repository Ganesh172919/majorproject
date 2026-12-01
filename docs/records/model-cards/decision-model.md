---
title: "Model Card: LLM Clinical Decision Model and Fallback Heuristic"
description: "Multi-provider LLM adjudication engine with schema validation and deterministic local heuristic failover."
quadrant: record
audience: [ai-engineer, auditor, developer]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/src/decision_model.py", "Approch-1/src/config.py"]
---

# Model Card: LLM Clinical Decision Model and Fallback Heuristic

## 1. System Identity & Overview

- **Name:** Dual-Mode Clinical Decision Adjudication Model (`ClaimDecisionModel`)
- **Implementation:** Python / Requests / Pydantic / Embedded Rulebook
- **Location:** `Approch-1/src/decision_model.py`
- **Primary Function:** Ingests the 6 Classical ML model probabilities, 7 clinical rule findings, and top XAI risk factors to generate a structured adjudication verdict with medical rationale.
- **Failover Hierarchy:**
  1. Primary Cloud Route: OpenRouter (`openrouter/free` or `nvidia/nemotron-3.5-lightning:free`)
  2. Secondary Cloud Route: Groq LPU (`qwen/qwen3.8-27b` or `openai/gpt-oss-120b`)
  3. Tertiary Cloud Route: Google Gemini (`gemini-3.5-flash-lite`)
  4. Quaternary Cloud Route: Fireworks AI (`accounts/fireworks/models/gpt-oss-120b`)
  5. Guaranteed Local Route: Deterministic Clinical Heuristic Engine (`_clinical_heuristic_adjudication`)

## 2. Structured Adjudication Schema

Every LLM response must strictly deserialize and validate against this exact schema before acceptance:

```json
{
  "verdict": "APPROVED | FLAGGED_FOR_INVESTIGATION | ESCALATED_TO_SIU | DENIED",
  "confidence": 0.85,
  "rationale": "Clinical rationale explaining the verdict based on ML scores and features",
  "recommended_actions": ["Request detailed operative notes", "Cross-verify patient billing history"],
  "risk_factors": ["High claim-to-income ratio (28.4%)", "Unusual routine billing spike"],
  "provider": "openrouter",
  "model_used": "nvidia/nemotron-3.5-lightning:free"
}
```

If the response fails JSON syntax, violates key ranges, or exceeds timeout budgets (`DECISION_REQUEST_TIMEOUT_SECONDS = 25s`), the system seamlessly falls back to the deterministic local engine.

## 3. Cooldown & Circuit-Breaker Architecture

- **HTTP 429 (Rate Limit):** Extracts `Retry-After` header or enforces `DEFAULT_COOLDOWN_SECONDS = 180`. Automatically advances to next provider in cascade.
- **HTTP 401/403 (Invalid Key):** Rotates through key pool (up to 3 keys per provider) before cascading.
- **Total Budget:** Bounded by `DECISION_TOTAL_BUDGET_SECONDS = 45s` across all remote provider attempts.

## 4. Quantitative Characteristics

| Dimension | Cloud LLM Route | Local Heuristic Route |
|---|---|---|
| **Latency** | 800 ms – 3,500 ms | $< 1.0\text{ ms}$ |
| **Availability** | Network & API quota dependent | 100% Guaranteed |
| **Cost** | Free-tier locked (`OPENROUTER_ALLOW_PAID=false`) | $0.00 |
| **Verdict Precision** | Multi-signal contextual reasoning | Strict rule-bounded thresholds |
| **Target Leakage** | Zero: `ClaimStatus` and IDs stripped | Zero |

## 5. Governance & Human-in-the-Loop Mandate

The LLM decision model is an advisory triage instrument. It lacks execution credentials to disburse funds or unilaterally deny legal liability. In accordance with CMS and GDPR Article 22 mandates, all escalated verdicts route to a human Special Investigation Unit (SIU) investigator.

**Evidence:** `Approch-1/src/decision_model.py`, `Approch-1/src/config.py`, `SUBMISSION_VERIFICATION_REPORT.md`
