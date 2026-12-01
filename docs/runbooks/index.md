---
title: "Runbooks Index: Operational Alert Procedures"
description: Central directory of severity-tiered operational runbooks for resolving platform incidents and service alerts.
quadrant: runbook
audience: [operator, on-call-engineer]
owner: "@jagadeshwar"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["documentation/guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md"]
---

# Runbooks Index: Operational Alert Procedures

This directory contains actionable incident response procedures designed for operators to diagnose and mitigate issues within 5 minutes.

---

## Alert-to-Runbook Directory

| Alert Identifier | Severity | Trigger Condition | Runbook Guide |
|---|---|---|---|
| `MicroserviceUnreachable` | **SEV1** | Gateway receives HTTP 502/504 when calling ML or Agentic services | [Service Down Runbook](service-down.md) |
| `InferenceLatencyHigh` | **SEV2** | Model inference exceeds 500 ms or LLM adjudication exceeds 10,000 ms | [High Latency Runbook](high-latency.md) |
| `AuthenticationFailure` | **SEV2** | User login fails or session cookie cannot be validated | [Auth Failure Runbook](auth-failure.md) |
| `CloudLLMQuotaExhausted` | **SEV3** | OpenRouter / Gemini returns HTTP 429 Too Many Requests | [Rate Limit 429 Runbook](rate-limit-429.md) |

---

## General Incident Escalation

| Elapsed Time | Escalation Target | Channel |
|---|---|---|
| Immediate (0-5 min) | Follow linked runbook triage steps | Local terminal session |
| > 15 min (SEV1) | Escalate to Full-Stack Lead (M. Jagadeshwar) | Mobile / Project Slack |
| > 30 min (SEV1) | Escalate to Faculty Adviser (Prof. Ramesh Athe) | `ramesh@iiitdwd.ac.in` |

**Evidence:** `documentation/guides/11_DEPLOYMENT_OPERATIONS_AND_RUNBOOK.md`
