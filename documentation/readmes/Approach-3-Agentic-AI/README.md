# Approach 3: Autonomous Agentic AI Adjudication & Forensic Audit Trail

> **Service Type:** Autonomous Multi-Agent Forensic Adjudication Service  
> **Framework:** FastAPI · Pydantic v2 · Uvicorn  
> **Default Port:** `8020` when running standalone via `run_agentic.py` (primary gateway route `/agentic/predict` is served in-process by `backend/node-api` on `:3000`)  
> **Lead Developer:** B. Varshith (23BDS011) · IIIT Dharwad · Adviser: Prof. Ramesh Athe

---

## 1. Paradigm Overview & Forensic Purpose

Approach 3 addresses the fundamental need for **forensic chain-of-custody** and **explainable auditability** in automated healthcare claim adjudication. Rather than returning an opaque scalar probability, Approach 3 executes a 4-stage pipeline of specialized autonomous agents (expanded in v0.2.0 to a **6-agent chain**: `ingestion -> validation -> risk-scorer -> xai-explainer -> decision-policy -> audit`):

> [!IMPORTANT]
> **Service Upgrade (v0.2.0):** [`app/main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/main.py) (`35` lines, `version="0.2.0"`), [`run_agentic.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/run_agentic.py) (`11` lines), [`app/api/predict.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/api/predict.py) (`188` lines), and [`app/services/xai_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/services/xai_service.py) (`80` lines) now implement:
> - **6-agent orchestration chain** (`ingestion -> validation -> risk-scorer -> xai-explainer -> decision-policy -> audit`) with per-step `latency_ms` (`time.perf_counter()`), `completed_with_warnings` validation checks (`KNOWN_SPECIALTIES`, `KNOWN_CLAIM_TYPES`, `KNOWN_METHODS`, `patient_income <= 0`), `decision-policy` routing (`review_route`: `ESCALATE_TO_SIU` at `>= 0.75`, `MANUAL_REVIEW` if `findings`, else `ROUTINE_REVIEW`), `audit` step setting `requires_human_review: True`, and response fields `model_name="Approach3-RuleAgentChain"`, `feature_count=len(features)` (`6`), and `agent_id=f"agent-chain-{audit_id}"`.
> - **Loopback defaults & CORS hardening:** `AGENTIC_HOST` (default `"127.0.0.1"`) and `AGENTIC_PORT` (default `"8020"`), restricted CORS (`allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:3000", "http://localhost:3000"]`, `allow_credentials=False`, `allow_methods=["GET", "POST"]`, `allow_headers=["Content-Type"]`), non-echoing `validation_error` handler returning HTTP `422` (`{"detail": [{"loc", "msg", "type"}]}`), and `GET /health` returning `{"status": "healthy", "service": "agentic-ai-fraud-detection", "agents": 6}`.
> - **Exact additive rule XAI & bounded ledger:** [`XAIExplainer.explain_prediction(input_data, findings=None)`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/services/xai_service.py) uses `BASE_SCORE = 0.05`, `SEVERITY_WEIGHT = {"HIGH": 0.28, "MEDIUM": 0.14}`, `SCORE_CAP = 0.96`, `RULE_FEATURES`, and proportional cap `scale` returning `{"feature_importances", "rule_contributions", "base_score", "score", "method": "exact additive rule attribution"}`; `audit_log: Deque[Dict[str, Any]] = deque(maxlen=500)` hashes `time.time_ns()` for 12-character SHA-256 `id` values.

```mermaid
sequenceDiagram
    autonumber
    actor Submitter as Hospital Billing Department
    participant Ingest as 1. Ingestion Agent
    participant Valid as 2. Validation Agent
    participant Scorer as 3. Risk-Scorer Agent
    participant Explainer as 4. XAI-Explainer Agent
    participant Policy as 5. Decision-Policy Agent
    participant Audit as 6. Audit Agent
    actor Auditor as Fraud Auditor / SIU

    Submitter->>Ingest: Submits Claim JSON
    Note over Ingest: Normalizes datatypes, measures latency_ms
    Ingest->>Valid: Hands off normalized record
    Note over Valid: Checks KNOWN_SPECIALTIES, KNOWN_CLAIM_TYPES, KNOWN_METHODS, patient_income <= 0
    Valid->>Scorer: Hands off record (completed or completed_with_warnings)
    Note over Scorer: Evaluates 6 deterministic clinical rules (_evaluate_clinical_rules)
    Scorer->>Explainer: Passes risk score & rule findings
    Note over Explainer: Computes exact additive rule attribution & feature_importances
    Explainer->>Policy: Passes attribution & score
    Note over Policy: Sets review_route (ESCALATE_TO_SIU / MANUAL_REVIEW / ROUTINE_REVIEW)
    Policy->>Audit: Passes routing decision
    Note over Audit: Appends deque(maxlen=500) SHA-256 entry with requires_human_review: True
    Audit->>Auditor: Returns AgentResponse (model_name="Approach3-RuleAgentChain", feature_count=6)
```

---

## 2. File-by-File Technical Directory Reference

### Service Core & Runners
- [`run_agentic.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/run_agentic.py):
  - Uvicorn server launcher initiating the FastAPI application instance (`11` lines).
  - Binds to `AGENTIC_HOST` (default `"127.0.0.1"`, previously `0.0.0.0`) and `AGENTIC_PORT` (default `"8020"`), printing `"A bounded audit log (last 500 entries) is kept for agent actions"`.
- [`requirements.txt`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/requirements.txt):
  - Lightweight dependency manifest: `fastapi`, `uvicorn`, `pydantic`, `numpy`.
- [`docs/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/docs/README.md):
  - Architecture overview detailing agent responsibilities, Pydantic data models, and integration instructions.

### Application Logic (`app/`)
- [`app/__init__.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/__init__.py):
  - Package initialization exposing module metadata.
- [`app/main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/main.py):
  - Main FastAPI application entry point (`35` lines, `version="0.2.0"`, standalone service port `8020` when paired with the Node gateway).
  - Configures restricted CORS middleware (`allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:3000", "http://localhost:3000"]`, `allow_credentials=False`, `allow_methods=["GET", "POST"]`, `allow_headers=["Content-Type"]`) and a non-echoing `validation_error` handler returning HTTP `422` `{"detail": [{"loc", "msg", "type"}]}`.
  - Mounts the `predict_router` at prefix `/agentic` (yielding `POST /agentic/predict`) plus `GET /health` returning `{"status": "healthy", "service": "agentic-ai-fraud-detection", "agents": 6}`.
- [`app/api/predict.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/api/predict.py):
  - **`ClaimInput` Model:** Pydantic schema (`extra="allow"`, `populate_by_name=True`) normalizing both `snake_case` and `PascalCase` aliases, requiring `claim_amount`, `patient_age`, `patient_income`, `claim_type`, `provider_specialty`, `submission_method`, and accepting optional `cluster`, `diagnosis_codes`, `procedure_codes`, `claim_date`.
  - **`AgentResponse` Model (`188` lines):** Pydantic response contract: `prediction`, `fraud_score`, `model_name` (`"Approach3-RuleAgentChain"`), `feature_count` (`len(features)`, i.e. `6`), `agent_id` (`f"agent-chain-{audit_id}"`), and `audit_trail` (scored deterministically by 6 clinical rules via `_evaluate_clinical_rules` using `min(0.05 + high_hits*0.28 + med_hits*0.14, 0.96)`, plus XAI/audit helpers and benchmark summary in `evaluation/agentic_cohort_metrics.json`).
  - **Orchestration Loop:** Executes the 6-agent pipeline (`ingestion -> validation -> risk-scorer -> xai-explainer -> decision-policy -> audit`), tracking per-step `latency_ms` via `time.perf_counter()`, emitting `completed_with_warnings` on unknown categories or `patient_income <= 0`, routing via `decision-policy` (`ESCALATE_TO_SIU`, `MANUAL_REVIEW`, `ROUTINE_REVIEW`), and recording `requires_human_review: True` in `audit`.
- [`app/services/xai_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/services/xai_service.py):
  - (`80` lines) Computes exact additive rule attributions (`BASE_SCORE = 0.05`, `SEVERITY_WEIGHT = {"HIGH": 0.28, "MEDIUM": 0.14}`, `SCORE_CAP = 0.96`, `RULE_FEATURES`, proportional cap `scale`, `method="exact additive rule attribution"`).
  - Maintains a bounded ring buffer `audit_log: Deque[Dict[str, Any]] = deque(maxlen=500)` generating 12-char SHA-256 `id` values using `time.time_ns()`.

---

## 3. How to Run the Service

```powershell
# Navigate to project root
cd c:\Users\RAVIPRAKASH\mini-project

# Launch the standalone Agentic service
python Approach-3-Agentic-AI\run_agentic.py
```
Interactive Swagger documentation is available at `http://127.0.0.1:8020/docs`.

---

**Evidence (Verified 2026-11-11):** Inspected [`run_agentic.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/run_agentic.py), [`app/__init__.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/__init__.py), [`app/main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/main.py), [`app/api/predict.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/api/predict.py), [`Approch-1/src/agentic_engine.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/agentic_engine.py), and [`evaluation/agentic_cohort_metrics.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json).
