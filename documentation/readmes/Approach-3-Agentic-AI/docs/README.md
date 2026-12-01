# Approach 3: Autonomous Agentic AI Forensic Adjudication

## 1. Executive Summary
Approach 3 is an autonomous multi-agent adjudication engine engineered by B. Varshith (Roll No. 23BDS011) under the academic supervision of Prof. Ramesh Athe at IIIT Dharwad. It decomposes healthcare claim risk scoring into four specialized stages that yield an immutable, step-by-step forensic audit trail.

---

## 2. Agent Stage Breakdown

```mermaid
graph TD
    A["1. Ingestion Agent<br/>(Validates types, assigns UUID)"] --> B["2. Validation Agent<br/>(Enforces demographic & clinical constraints)"]
    B --> C["3. Risk-Scorer Agent<br/>(Evaluates multi-factor risk score)"]
    C --> D["4. XAI-Explainer Agent<br/>(Extracts feature attributions & narratives)"]
```

1. **Ingestion Agent (`ingestion`):**
   - Validates schema structure against `ClaimInput`.
   - Normalizes currency and date inputs.
   - Generates persistent transaction token `agent_id`.
2. **Validation Agent (`validation`):**
   - Validates patient demographic ranges ($0 \le \text{age} \le 120$).
   - Verifies accredited provider specialties and clinical codes.
   - Seals validation record with timestamp.
> [!NOTE]
> **Current Implementation Note (`Approach-3-Agentic-AI/app/api/predict.py`):** In the current FastAPI microservice (`_evaluate_clinical_rules`), the **Risk-Scorer / Rule Evaluator** applies 6 deterministic clinical rules (`INCOME_RATIO_EXTREME` at `ratio_pct >= 20%` or `INCOME_RATIO_ELEVATED` at `12.5%–20%`, `SPECIALTY_AGE_MISMATCH` for Pediatrics age `>= 19`, `ROUTINE_BILLING_SPIKE` for Routine `>= $6,500`, `EMERGENCY_UNDER_BILLING` for Emergency `< $200`, `HIGH_VALUE_LOW_INCOME` for income `<= $53,000` paired with claim `>= $6,000`, and `MANUAL_PAPER_HIGH_VALUE` for Paper `>= $8,000`) to compute `score = min(0.05 + high_hits * 0.28 + med_hits * 0.14, 0.96)`, classifying `"Fraud"` at `score >= 0.50` (`"Legitimate"` otherwise). Payloads (`ConfigDict(extra="allow", populate_by_name=True)`) accept both PascalCase and `snake_case` fields with optional `cluster` and `claim_date`. Cohort benchmark metrics are saved in `Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json`. For the full 7-tool clinical orchestrator with blended ML + KNN + SQLite history + LLM synthesis, see `Approch-1/src/agentic_engine.py`. The historical formula note below is preserved for context.

3. **Risk-Scorer Agent (`risk-scorer`):**
   - Synthesizes financial magnitude, patient age, income, and cluster risk parameters.
   - Computes continuous risk probability:
     $$S_{\text{fraud}} = \min\left(\max\left(0.01 \cdot \text{ClaimAmount} + 0.005 \cdot \text{PatientAge} - 2.0, \, 0.0\right), \, 1.0\right)$$
   - Classifies claim as `"Fraud"` if $S_{\text{fraud}} > 0.50$ else `"Legitimate"`.
4. **XAI-Explainer Agent (`xai-explainer`):**
   - Computes local feature attribution weights.
   - Emits structured natural-language rationale explaining the primary risk drivers.
   - Finalizes the chain-of-custody audit log.
5. **`Decision-Policy Agent` (`decision-policy`)**
   - Routes claims via `review_route` (`ESCALATE_TO_SIU` when `fraud_score >= 0.75`, `MANUAL_REVIEW` when `findings` exist, else `ROUTINE_REVIEW`).
6. **`Audit Agent` (`audit`)**
   - Persists the final bounded ledger record (`deque(maxlen=500)`) with `requires_human_review: True`.

---

## 3. Pydantic Data Contracts

### Request Payload (`ClaimInput`)
- `claim_amount`: float ($\ge 0$)
- `patient_age`: int ($0 - 120$)
- `patient_income`: float ($\ge 0$)
- `claim_type`: string (`"Emergency" | "Inpatient" | "Outpatient" | "Routine"`)
- `provider_specialty`: string (`"Cardiology" | "General Practice" | "Neurology" | "Orthopedics" | "Pediatrics"`)
- `cluster`: int ($0 - 3$)
- `submission_method`: string (`"Online" | "Paper" | "Phone"`)
- `diagnosis_codes`: optional list of ICD-10 strings
- `procedure_codes`: optional list of CPT/HCPCS strings

### Response Contract (`AgentResponse`)
- `prediction`: `"Fraud" | "Legitimate"`
- `fraud_score`: float in $[0.0, 1.0]$
- `model_name`: `"Approach3-RuleAgentChain"` *(v0.2.0; historically documented as `"AgenticEnsemble-v1"`)*
- `feature_count`: `6` (`len(features)`) *(historically `9`)*
- `agent_id`: `f"agent-chain-{audit_id}"` *(12-character SHA-256 suffix generated from `time.time_ns()`; historically string UUID)*
- `audit_trail`: list of 6 stage entries (`ingestion`, `validation`, `risk-scorer`, `xai-explainer`, `decision-policy`, `audit`) containing `agent`, `status` (including `"completed_with_warnings"` when `validation` flags unknown `KNOWN_SPECIALTIES`/`KNOWN_CLAIM_TYPES`/`KNOWN_METHODS` or `patient_income <= 0`), `timestamp`, per-step `latency_ms` (`time.perf_counter()`), and stage metadata.

---

> [!NOTE]
> **Updated Service Contract v0.2.0 (`run_agentic.py` / `app/main.py` / `app/services/xai_service.py`):**
> - **Host/Port & Logging:** [`run_agentic.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/run_agentic.py) (`11` lines) reads `AGENTIC_HOST` (default `"127.0.0.1"`) and `AGENTIC_PORT` (default `"8020"`), logging `"A bounded audit log (last 500 entries) is kept for agent actions"`.
> - **FastAPI Core (`app/main.py`, `35` lines, `version="0.2.0"`):** Exposes **`POST http://127.0.0.1:8020/agentic/predict/`** (and alias `/agentic/predict` with `include_in_schema=False`) plus **`GET http://127.0.0.1:8020/health`** returning `{"status": "healthy", "service": "agentic-ai-fraud-detection", "agents": 6}`. Enforces restricted CORS (`allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:3000", "http://localhost:3000"]`, `allow_credentials=False`, `allow_methods=["GET", "POST"]`, `allow_headers=["Content-Type"]`) and a non-echoing `validation_error` handler returning HTTP `422` (`{"detail": [{"loc", "msg", "type"}]}`). Port `8001` is used by the unified Clinical Portal (`Approch-1/webapp/app.py`).
> - **XAI & Audit Ledger (`app/services/xai_service.py`, `80` lines):** [`XAIExplainer.explain_prediction(input_data, findings=None)`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/services/xai_service.py) uses `BASE_SCORE = 0.05`, `SEVERITY_WEIGHT = {"HIGH": 0.28, "MEDIUM": 0.14}`, `SCORE_CAP = 0.96`, and `RULE_FEATURES` with proportional cap `scale` to return `{"feature_importances", "rule_contributions", "base_score", "score", "method": "exact additive rule attribution"}`; `audit_log: Deque[Dict[str, Any]] = deque(maxlen=500)`.
>
> **Evidence:** `Approach-3-Agentic-AI/run_agentic.py`, `Approach-3-Agentic-AI/app/main.py`, `Approach-3-Agentic-AI/app/api/predict.py`, `Approach-3-Agentic-AI/app/services/xai_service.py`.

## 4. Integration Endpoints
- Direct FastAPI endpoint (legacy sample URL kept for compatibility; live standalone v0.2.0 binds `http://127.0.0.1:8020/agentic/predict/`): `POST http://127.0.0.1:8001/predict/`
- Node.js Gateway proxy: `POST http://127.0.0.1:3000/agentic/predict`
- React Frontend interface: Available under the **Agentic AI** navigation tab (`http://localhost:5173`).

---

## 5. Original Approach 3 Docs Baseline (Preserved Intact)

> **Superseded / Expanded (verified 2026-11-11):** The original concise Approach 3 specification is preserved verbatim below; current service details (6-agent chain + `6`-rule scoring in `predict.py`, `exact additive rule attribution` in `xai_service.py`, port `8020` with loopback `AGENTIC_HOST`, `7`-tool orchestrator in `Approch-1/src/agentic_engine.py`, and cohort evaluations in `evaluation/agentic_cohort_metrics.json`) are documented above.

# Approach 3: Agentic AI Fraud Detection

## Overview
Six-agent claim verification chain with XAI (eXplainable AI) audit trail.

## Agents
1. **Ingestion Agent** - Validates and normalizes input claims
2. **Validation Agent** - Checks for data quality and completeness
3. **Risk Scorer Agent** - Computes fraud probability using ensemble model
4. **XAI Explainer Agent** - Generates explainable insights for each prediction
5. **Decision Agent** - Makes final fraud/legitimate determination
6. **Audit Agent** - Maintains immutable audit trail of all actions

## API Endpoints
- `GET /agentic/health` - Service health check
- `POST /agentic/predict` - Predict fraud likelihood with full audit trail

## Configuration
- Service runs on port 8020
- 29-feature contract frozen from Approach 1
- Class weighting for 6% fraud rate

## Development
- See `PROJECT_PROGRESS.md` for status
- Owned by Varshith (Agentic AI team)
