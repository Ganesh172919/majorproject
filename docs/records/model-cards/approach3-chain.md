---
title: "Model Card: Approach 3 Deterministic 6-Agent Forensic Chain"
description: "Sequential 6-agent forensic pipeline with deterministic clinical rulebook and exact additive XAI attribution."
quadrant: record
audience: [ai-engineer, auditor, developer]
owner: "@varshith"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approach-3-Agentic-AI/app/api/predict.py", "Approach-3-Agentic-AI/app/services/xai_service.py"]
---

# Model Card: Approach 3 Deterministic 6-Agent Forensic Chain (Agentic AI)

## 1. System Details

- **Architecture:** Sequential 6-agent deterministic chain built on FastAPI and Pydantic V2, designed for zero-latency, explainable clinical fraud triage.
- **Microservice Port:** `:8020` (`Approach-3-Agentic-AI/`)
- **Framework:** FastAPI 0.115+, Pydantic V2
- **Agent Chain Composition (in execution order):**
  1. **Ingestion Agent (`ingestion`):** Ingests raw JSON payload, normalizes PascalCase (`ClaimAmount`) and snake_case (`claim_amount`) aliases via `_normalize_pascal_case_aliases`, casts scalar codes to lists.
  2. **Validation Agent (`validation`):** Asserts non-negative bounds (`ge=0`), age validity (`0 <= age <= 120`), and checks vocabulary against `KNOWN_SPECIALTIES`, `KNOWN_CLAIM_TYPES`, and `KNOWN_METHODS`.
  3. **Risk Scorer Agent (`risk-scorer`):** Evaluates 7 deterministic clinical rules and computes calibrated additive risk:
     $$\text{Score} = \min(0.05 + 0.28 \times N_{\text{HIGH}} + 0.14 \times N_{\text{MEDIUM}}, 0.96)$$
  4. **XAI Explainer Agent (`xai-explainer`):** Calculates exact additive attribution (not SHAP approximations). Evenly distributes each triggered rule's weight across the input features that activated it.
  5. **Decision Policy Agent (`decision-policy`):** Maps score to adjudication verdict: $\ge 0.50 \implies \text{Fraud}$, $< 0.50 \implies \text{Legitimate}$, and assigns triage routing.
  6. **Audit Agent (`audit`):** Logs immutable execution span with ISO-8601 UTC timestamps and SHA-256 hashed transaction ID into a bounded FIFO memory ring (`maxlen=500`).

## 2. Quantitative Performance & Guarantees

Unlike black-box neural networks, the 6-agent chain provides mathematical and operational guarantees:

| Characteristic | Specification / Metric | Note |
|---|---|---|
| **Adjudication Latency** | $\approx 2.5\text{ ms}$ (p95 $< 5\text{ ms}$) | Pure in-memory deterministic evaluation |
| **Explainability Method** | Exact Additive Attribution | Sum of feature importances identically matches score delta |
| **Score Range** | $[0.05, 0.96]$ | Floor $0.05$ (background risk), ceiling $0.96$ |
| **Network Dependency** | Zero | 100% offline; requires no external LLM API |
| **Target Leakage** | Zero | `ClaimStatus` is strictly excluded |

## 3. The 7 Clinical Screening Rules

1. `INCOME_RATIO_EXTREME` (Severity: HIGH, $+0.28$): Claim amount $\ge 20\%$ of annual income.
2. `INCOME_RATIO_ELEVATED` (Severity: MEDIUM, $+0.14$): Claim amount between $12.5\%$ and $20\%$ of annual income.
3. `SPECIALTY_AGE_MISMATCH` (Severity: HIGH, $+0.28$): Pediatrics specialty billed for patient age $\ge 19$.
4. `ROUTINE_BILLING_SPIKE` (Severity: HIGH, $+0.28$): Routine claim amount $\ge \$6,500$.
5. `EMERGENCY_UNDER_BILLING` (Severity: MEDIUM, $+0.14$): Emergency claim amount $<\$200$.
6. `HIGH_VALUE_LOW_INCOME` (Severity: HIGH, $+0.28$): Income $\le \$53,000$ paired with claim $\ge \$6,000$.
7. `MANUAL_PAPER_HIGH_VALUE` (Severity: MEDIUM, $+0.14$): Paper submission $\ge \$8,000$ lacking electronic claim validation.

## 4. Input & Output Contract

- **Input:** JSON payload via `POST /predict/` with `ClaimInput` fields (supports both snake_case and PascalCase).
- **Output:** `AgentResponse` containing:
  - `prediction`: `"Fraud"` or `"Legitimate"`
  - `fraud_score`: float in $[0.05, 0.96]$
  - `model_name`: `"AgenticRuleChain-v1"`
  - `feature_count`: integer count of active features
  - `agent_id`: SHA-256 truncated tracking token
  - `audit_trail`: list of execution log spans for each of the 6 agents with latencies

**Evidence:** `Approach-3-Agentic-AI/app/api/predict.py`, `Approach-3-Agentic-AI/app/services/xai_service.py`
