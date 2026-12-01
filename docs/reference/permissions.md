---
title: "Reference: Roles and Permissions Matrix"
description: "Role definitions, endpoint access control policies, and authentication enforcement across the platform."
quadrant: reference
audience: [security, developer, operator]
owner: "@jagadeshwar"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["backend/node-api/src/routes/auth.ts", "Approch-1/src/database.py"]
---

# Reference: Roles and Permissions Matrix

This document defines the Role-Based Access Control (RBAC) model governing user interactions across the API Gateway, web dashboard, and underlying microservices.

---

## 1. System Roles

1. **`admin` (System Administrator):** Full administrative privileges. Capable of creating new reviewer accounts, inspecting raw audit tables, modifying pipeline hyperparameters, and triggering model retraining.
2. **`claims_adjuster` (Claims Examiner / SIU Auditor):** Standard operational persona. Authorized to submit claims for evaluation, review multi-paradigm predictions, inspect XAI waterfall explanations, add review notes, and save adjudication decisions.
3. **`demo_user` (Viva Evaluator / Guest):** Ephemeral role enabled when `ENABLE_DEMO_LOGIN=true`. Allows academic examiners to run evaluations and test the 9 frontend views without creating persistent credentials.

---

## 2. Role by Action Permission Matrix

| Endpoint / Operation | HTTP Method | `admin` | `claims_adjuster` | `demo_user` | Unauthenticated |
|---|---|---|---|---|---|
| **Health Check (`/api/health`)** | `GET` | Allowed | Allowed | Allowed | Allowed |
| **User Sign In (`/api/auth/login`)** | `POST` | Allowed | Allowed | Allowed | Allowed |
| **Demo Login (`/api/auth/demo`)** | `POST` | Allowed | Allowed | Allowed | Allowed |
| **Current User Profile (`/api/auth/me`)** | `GET` | Allowed | Allowed | Allowed | Denied (401) |
| **User Logout (`/api/auth/logout`)** | `POST` | Allowed | Allowed | Allowed | Denied (401) |
| **ML Inference (`/api/ml/predict`)** | `POST` | Allowed | Allowed | Allowed | Denied (401)* |
| **DL Inference (`/api/dl/predict`)** | `POST` | Allowed | Allowed | Allowed | Denied (401)* |
| **Cross-Paradigm Benchmark (`/api/results/*`)** | `GET` | Allowed | Allowed | Allowed | Allowed |
| **Agentic Investigation (`/agentic/predict`)** | `POST` | Allowed | Allowed | Allowed | Denied (401)* |
| **Save Evaluation Record (`/api/auth/evaluations`)** | `POST` | Allowed | Allowed | Read-Only | Denied (401) |
| **View Audit History (`/api/auth/evaluations`)** | `GET` | Full Access | Own Records | Demo Records | Denied (401) |
| **User Management (`/api/auth/users`)** | `GET/POST` | Allowed | Denied (403) | Denied (403) | Denied (401) |

*\*Note: When `ENABLE_DEMO_LOGIN=true`, development middleware automatically attaches a default demo session context to bypass 401 blocks during interactive evaluation.*

---

## 3. Enforcement Mechanisms

- **Cookie Validation:** Protected endpoints inspect the incoming HTTP request for the signed `hf_session` cookie.
- **Node Gateway Middleware:** Implemented in `backend/node-api/src/routes/auth.ts`. Requests lacking valid session headers receive an HTTP 401 Unauthorized response with `{ "error": "Authentication required" }`.
- **Administrative Guard:** Admin-only routes check `req.user.role === 'admin'`. Unauthorized callers receive an HTTP 403 Forbidden response.

**Evidence:** `backend/node-api/src/routes/auth.ts`, `Approch-1/src/database.py`, `docs/explanation/security/trust-boundaries.md`
