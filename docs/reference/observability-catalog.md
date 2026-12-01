---
title: "Observability Catalog: Metrics, Logs, Spans & Alerts"
description: Complete catalog of operational metrics, structured log schemas, trace spans, and alerting rules across microservices.
quadrant: reference
audience: [operator, site-reliability-engineer, developer]
owner: "@jagadeshwar"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["backend/node-api/src/server.ts", "Approach-3-Agentic-AI/app/api/predict.py", "ml-service/app/main.py"]
---

# Observability Catalog: Metrics, Logs, Spans & Alerts

This catalog defines the telemetry, logging schemas, and alerting rules governing the microservice mesh.

---

## 1. Structured Logging Schema

All microservices emit structured logs to stdout/stderr and file appenders.

### Log Format (JSON / Standard Text)
```json
{
  "timestamp": "2026-11-11T12:00:00.123Z",
  "level": "INFO",
  "service": "node-api-gateway",
  "trace_id": "tr-89b4f2c0-1123",
  "path": "/api/dl/predict",
  "method": "POST",
  "model": "TabTransformer",
  "latency_ms": 8.42,
  "status_code": 200,
  "verdict": "Fraud"
}
```

### Log File Locations
- Approach 1 Hub: `Approch-1/logs/webapp.log`
- Claims Adjudication Ledger: `Approch-1/logs/claims_adjudication.log`
- Pipeline Execution: `Approch-1/logs/pipeline.log`

---

## 2. Trace Spans & Agent Execution Telemetry

The Approach 3 Agentic Microservice measures per-agent execution times directly within the response payload (`audit_trail`):

| Span / Agent Name | Type | Typical Duration | Metrics Captured |
|---|---|---|---|
| `ingestion` | Internal Step | 0.04 - 0.08 ms | Fields used, submission method |
| `validation` | Internal Step | 0.03 - 0.06 ms | Out-of-vocabulary warnings |
| `risk-scorer` | Algorithm Step | 0.05 - 0.12 ms | Additive heuristic score, rules triggered |
| `xai-explainer` | Math Attribution | 0.03 - 0.07 ms | Feature importances, rule contributions |
| `decision-policy` | Triage Policy | 0.02 - 0.04 ms | Final verdict, review route (`ESCALATE_TO_SIU`) |
| `audit` | Persistence | 0.01 - 0.03 ms | Audit record ID, human review requirement |

---

## 3. Operational Alert Matrix

| Alert Name | Condition / Symptom | Severity | Linked Runbook |
|---|---|---|---|
| `MicroserviceUnreachable` | Gateway receives HTTP 502/504 when proxying to `:8000` or `:8020` | SEV1 | [Service Down Runbook](../../runbooks/service-down.md) |
| `InferenceLatencyHigh` | ML inference latency exceeds 500 ms or LLM adjudication exceeds 10,000 ms | SEV2 | [High Latency Runbook](../../runbooks/high-latency.md) |
| `CloudLLMQuotaExhausted` | OpenRouter or Gemini returns HTTP 429 Too Many Requests | SEV3 | [Rate Limit 429 Runbook](../../runbooks/rate-limit-429.md) |
| `AuthenticationFailure` | Session cookie validation or scrypt fallback store failure | SEV2 | [Auth Failure Runbook](../../runbooks/auth-failure.md) |

**Evidence:** `backend/node-api/src/server.ts`, `Approach-3-Agentic-AI/app/api/predict.py`, `Approch-1/logs/`
