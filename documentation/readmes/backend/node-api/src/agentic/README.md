# Gateway Agentic Router (`backend/node-api/src/agentic/`)

## 1. Directory Overview

This directory contains the Express router handling multi-agent chain-of-custody requests.

---

## 2. File Inventory

- [`predict.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/agentic/predict.ts): Exposes `POST /agentic/predict`. Validates claim input against `ClaimInput`, evaluates bounded fraud risk score, builds the 4-stage sequential audit trail (`ingestion`, `validation`, `risk-scorer`, `xai-explainer`), and returns `AgentResponse`.

> [!NOTE]
> **Upstream Proxy, Auth Guard & 6-Rule Fallback Sync (Verified 2026-11-11):** [`predict.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/agentic/predict.ts) (`181` lines) enforces `requireAuth` on `POST /agentic/predict`, validates `claim_amount` (`400`), `patient_age` (`0..120` integer, `422`), and `patient_income` (`422`), forwards valid payloads to the standalone Python Agentic service (`AGENTIC_SERVICE_URL` defaulting to `http://127.0.0.1:8020`, `POST /agentic/predict`, 5-second timeout, returning upstream `4xx` verbatim and setting `served_by: "approach3-service-8020"`), and falls back (`served_by: "node-fallback-rules"`) to `evaluateClinicalRulesFallback` (6 clinical billing rules, 6-stage `audit_trail`: `ingestion` $\rightarrow$ `validation` $\rightarrow$ `risk-scorer` $\rightarrow$ `xai-explainer` $\rightarrow$ `decision-policy` $\rightarrow$ `audit`, `model_name: "Approach-3-ClinicalRules-Fallback"`, `feature_count: 29`, `agent_id: "agent-node-parity"`) when offline.
