---
title: "Reference: Service Level Objectives and Error Budgets"
description: "Proposed Service Level Indicators (SLIs), Service Level Objectives (SLOs), error budget policies, and burn rate alerts."
quadrant: reference
audience: [operator, developer, architect]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["docs/_meta/open-questions.md", "SUBMISSION_VERIFICATION_REPORT.md", "docs/reference/observability-catalog.md"]
---

# Reference: Service Level Objectives and Error Budgets

> [!NOTE] Needs owner confirmation: Proposed Values
> In accordance with platform governance rules (Rule R3), all targets below are marked **[Proposed]** pending production sign-off by the operations lead (see `docs/_meta/open-questions.md`, Item OQ-03).

This document formalizes the Service Level Indicators (SLIs) and Service Level Objectives (SLOs) governing the Health Insurance Fraud Intelligence Platform.

---

## 1. Core Service Level Indicators (SLIs)

| SLI Name | Measurement Specification | Good Event Definition | Valid Window |
|---|---|---|---|
| **API Availability (`sli_api_avail`)** | HTTP response status codes on Node Gateway (`:3000`) and FastAPI microservices (`:8000`, `:8020`). | Any response with status code $< 500$ (successful predictions, validation rejections $422$, or auth checks $401$). | Rolling 30 days |
| **ML Inference Latency (`sli_ml_latency`)** | Time elapsed inside Python FastAPI `ml-service` from request receipt to response emission. | Single-claim inference completed in $\le 50\text{ ms}$ on CPU. | Rolling 30 days |
| **Agentic Consensus Latency (`sli_agentic_latency`)** | Execution time of Agent K 7-tool consensus graph or Approach 3 6-agent chain. | Full forensic adjudication completed in $\le 200\text{ ms}$ (measured baseline: $45.0\text{ ms}$). | Rolling 30 days |
| **LLM Adjudication Uptime (`sli_llm_uptime`)** | Fraction of decision requests successfully returned (either via Cloud LLM or deterministic heuristic fallback). | Response returned with valid structured verdict schema within timeout budget ($45\text{ s}$). | Rolling 30 days |

---

## 2. Proposed Service Level Objectives (SLOs)

| Service / Endpoint | Proposed Target | Time Window | Unplanned Downtime Budget |
|---|---|---|---|
| **API Gateway (`:3000`)** | **99.5% [Proposed]** | Rolling 30 days | $\approx 3.65\text{ hours / month}$ |
| **ML Service (`:8000`)** | **99.9% [Proposed]** | Rolling 30 days | $\approx 43.2\text{ minutes / month}$ |
| **ML Inference Latency** | **95.0% $\le 50\text{ ms}$ [Proposed]** | Rolling 30 days | $5\%$ tail budget |
| **Agentic Service (`:8020`)** | **99.0% [Proposed]** | Rolling 30 days | $\approx 7.30\text{ hours / month}$ |
| **Decision Model Fallback** | **100.0% Availability [Architectural Guarantee]** | Immediate | Zero downtime (guaranteed by local heuristic fallback) |

---

## 3. Error Budget Policy

When error budgets are depleted, the following automated release and operational policies apply:

| Error Budget Remaining | State | release Policy | Operational Action |
|---|---|---|---|
| **$> 50\%$ Remaining** | Green (Healthy) | Normal continuous deployment of models and features. | Routine monitoring. |
| **$20\% - 50\%$ Remaining** | Yellow (Degraded) | Feature deployments require peer review; model retraining allowed. | Investigate high-latency endpoints and cache hit rates. |
| **$< 20\%$ Remaining** | Orange (Critical) | Code freeze on non-critical features; only bug fixes and optimizations permitted. | Audit external LLM rate limits and verify provider rotation cooldowns. |
| **$0\%$ (Exhausted)** | Red (Budget Burned) | Complete release freeze until next rolling window. | Convene blameless postmortem; review runbook procedures. |

---

## 4. Alert Thresholds and Runbook Cross-References

| Condition | Severity | Alert Trigger | Linked Runbook |
|---|---|---|---|
| Gateway Error Spike | SEV1 | $5xx$ errors $> 2.0\%$ over 5 minutes | [`docs/runbooks/service-down.md`](../runbooks/service-down.md) |
| High ML Latency | SEV2 | p95 latency $> 100\text{ ms}$ over 10 minutes | [`docs/runbooks/high-latency.md`](../runbooks/high-latency.md) |
| Cloud LLM Exhaustion | SEV3 | HTTP 429 received from OpenRouter/Groq/Gemini | [`docs/runbooks/rate-limit-429.md`](../runbooks/rate-limit-429.md) |
| Authentication Failure Surge | SEV2 | Failed logins $> 10$ per minute | [`docs/runbooks/auth-failure.md`](../runbooks/auth-failure.md) |

**Evidence:** `docs/_meta/open-questions.md`, `SUBMISSION_VERIFICATION_REPORT.md`, `docs/reference/observability-catalog.md`
