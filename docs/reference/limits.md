---
title: "System Limits, Capacities & Quotas"
description: Complete specification of input payload constraints, model latency envelopes, timeout bounds, and throughput limits.
quadrant: reference
audience: [architect, developer, operator]
owner: "@jagadeshwar"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["backend/node-api/src/server.ts", "ml-service/app/schemas/claims.py"]
---

# System Limits, Capacities & Quotas

This document details the architectural boundaries, input validation bounds, and latency targets enforced across the platform.

---

## 1. Network and Payload Limits

| Parameter | Boundary | Enforcing Layer | Rationale / Failure Mode |
|---|---|---|---|
| Gateway JSON Body Size | `1 MB` max | `backend/node-api/src/server.ts` (`express.json({ limit: '1mb' })`) | Rejects oversized payloads with HTTP 413 |
| Single Claim Inference Timeout | `20 seconds` | `backend/node-api/src/routes/ml.ts` (`AbortSignal.timeout(20000)`) | Prevents blocked socket connections on hung model calls |
| LLM Decision Adjudication Timeout | `45 seconds` | `backend/node-api/src/routes/ml.ts` (`AbortSignal.timeout(45000)`) | Allows complex reasoning models to stream or complete reasoning |
| In-Memory Audit Buffer | `500 entries` | `Approach-3-Agentic-AI/run_agentic.py` | Bounded deque avoids memory exhaustion |

---

## 2. Input Field Validation Boundaries (`ClaimInput`)

| Field | Type | Range / Constraints | Enforcing Schema |
|---|---|---|---|
| `ClaimAmount` | Float | $\ge 0.0$, finite (no NaN/Inf) | `ml-service/app/schemas/claims.py` |
| `PatientAge` | Integer | $0 \le \text{Age} \le 120$ | `ml-service/app/schemas/claims.py` |
| `PatientIncome` | Float | $\ge 0.0$, finite | `ml-service/app/schemas/claims.py` |
| `ProviderSpecialty` | Literal | `Cardiology`, `General Practice`, `Neurology`, `Orthopedics`, `Pediatrics` | Strict Enum |
| `ClaimType` | Literal | `Emergency`, `Inpatient`, `Outpatient`, `Routine` | Strict Enum |
| `ClaimSubmissionMethod` | Literal | `Online`, `Paper`, `Phone` | Strict Enum |
| `Cluster` | Integer | $0 \le \text{Cluster} \le 3$ | Discrete Cohort Metadata |

---

## 3. Model Latency Envelopes (Measured)

| Paradigm / Model | Latency Envelope (p50) | Latency Envelope (p95) | Throughput Capacity |
|---|---|---|---|
| Classical ML (XGBoost) | 1.2 ms | 2.5 ms | ~800 claims / sec |
| Deep Learning (TabTransformer) | 8.5 ms | 15.0 ms | ~120 claims / sec |
| Deep Learning (PyTorch MLP) | 4.3 ms | 8.0 ms | ~230 claims / sec |
| Agentic AI (6-Agent Chain) | 0.2 ms | 0.5 ms | ~2,000 claims / sec |
| Deterministic Heuristics | 0.4 ms | 0.8 ms | ~1,200 claims / sec |
| OpenRouter LLM Reasoning | 1,850 ms | 4,200 ms | Governed by external rate limits |

**Evidence:** `ml-service/app/schemas/claims.py`, `backend/node-api/src/server.ts`, `SUBMISSION_VERIFICATION_REPORT.md`
