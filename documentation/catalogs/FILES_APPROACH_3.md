# Approach 3 Detailed File-by-File Technical Specification (`Approach-3-Agentic-AI/`)

> **Lead Developer:** B. Varshith (Roll No. 23BDS011) · IIIT Dharwad · Adviser: Prof. Ramesh Athe  
> **Collaborators:** J. Ganesh (23BDS024), M. Jagadeshwar (23BDS033)  
> **Directory Scope:** `Approach-3-Agentic-AI/` (all `6` implementation, dependency, and integration-doc files)  
> **Clarification on Related Implementations:** `Approach-3-Agentic-AI/` is Varshith's standalone FastAPI microservice on port `8020`; mirrored/extended 4-stage evaluators also run inside the Node gateway (`backend/node-api/src/agentic/predict.ts`), the Approach 1 webapp (`evaluate_agentic_pipeline()`), and the Indian real-data cohort evaluator (`Approch-1/src/indian_agentic_seeder.py`).

---

## 1. Root & Runner Files (`Approach-3-Agentic-AI/`)

> [!NOTE]
> **Upgraded to v0.2.0 (6-agent chain & loopback hardening):** [`Approach-3-Agentic-AI/run_agentic.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/run_agentic.py) (`11` lines) now reads `AGENTIC_HOST` (default `"127.0.0.1"`) and `AGENTIC_PORT` (default `"8020"`) and logs `"A bounded audit log (last 500 entries) is kept for agent actions"`. [`app/main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/main.py) (`35` lines) bumps `version="0.2.0"`, restricts CORS (`allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:3000", "http://localhost:3000"]`, `allow_credentials=False`, `allow_methods=["GET", "POST"]`, `allow_headers=["Content-Type"]`), adds a non-echoing `validation_error` handler returning HTTP `422` (`{"detail": [{"loc", "msg", "type"}]}`), and reports `{"status": "healthy", "service": "agentic-ai-fraud-detection", "agents": 6}` on `GET /health`. Historical metrics below are preserved untouched.

### [`Approach-3-Agentic-AI/run_agentic.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/run_agentic.py) (`272` B, `7` lines)
- **Production Role:** Standalone ASGI Uvicorn launcher executing `uvicorn.run("app.main:app", host="0.0.0.0", port=8020, reload=False)` for independent microservice verification without needing the Node.js gateway.

### [`Approach-3-Agentic-AI/requirements.txt`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/requirements.txt) (`33` B)
- **Production Role:** Minimal Python dependency specification (`fastapi`, `uvicorn`, `pydantic`, `numpy`).

---

## 2. FastAPI Core (`Approach-3-Agentic-AI/app/`)

### [`app/__init__.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/__init__.py) (`75` B, `1` line)
- **Production Role:** Marks `app/` as an importable Python package and records Approach 3 module metadata.

### [`app/main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/main.py) (`661` B, `24` lines)
- **Exports:** `app`, `health_check()`.
- **Production Role:** Initializes `FastAPI(title="Agentic AI Fraud Detection", description="Six-agent claim verification chain with XAI audit trail", version="0.1.0")`, attaches permissive `CORSMiddleware` (`allow_origins=["*"]`), mounts `predict_router` at prefix `"/agentic"`, and exposes `GET /health` returning `{"status": "healthy", "service": "agentic-ai-fraud-detection"}`.

---

## 3. Multi-Agent Pipeline Router (`Approach-3-Agentic-AI/app/api/`)

> [!NOTE]
> **Superseded / Expanded (v0.2.0):** [`app/api/predict.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/api/predict.py) (`188` lines) now executes the full **6-agent chain** (`ingestion -> validation -> risk-scorer -> xai-explainer -> decision-policy -> audit`) with per-step `latency_ms` (`time.perf_counter()`). `validation` checks `KNOWN_SPECIALTIES`, `KNOWN_CLAIM_TYPES`, `KNOWN_METHODS`, and `patient_income <= 0` (`status="completed_with_warnings"` when warned); `decision-policy` sets `review_route` (`ESCALATE_TO_SIU` at `>= 0.75`, `MANUAL_REVIEW` if `findings`, else `ROUTINE_REVIEW`); `audit` records `requires_human_review: True`; and `AgentResponse` returns `model_name="Approach3-RuleAgentChain"`, `feature_count=len(features)` (`6`), and `agent_id=f"agent-chain-{audit_id}"`. (Previously `6,714` B / `135` lines in the 4-stage `ingestion`, `validation`, `risk-scorer`, `xai-explainer` revision, and `2,197` B / `47` lines initially.) Historical line/byte counts below are preserved untouched.

### [`app/api/predict.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/api/predict.py) (`2,197` B, `47` lines)
- **Exports:** `ClaimInput`, `AgentResponse`, `_evaluate_clinical_rules()`, `predict_fraud()`.
- **Wire Contracts:**
  - `ClaimInput`: Normalizes PascalCase & snake_case aliases (`_normalize_pascal_case_aliases`), validates `claim_amount`, `patient_age`, `patient_income`, `claim_type`, `provider_specialty`, `submission_method`, plus optional `cluster`, `diagnosis_codes`, `procedure_codes`, and `claim_date`.
  - `AgentResponse`: Returns `prediction` (`"Fraud" | "Legitimate"`), bounded `fraud_score` $\in [0, 1]$, `model_name: "AgenticEnsemble-v1"`, `feature_count: 9`, `agent_id`, and chronological `audit_trail`.
- **Pipeline Execution (`POST /agentic/predict`, mounted via prefix `/agentic` + `/predict`):**
  1. Evaluates 6 deterministic clinical policy rules (`_evaluate_clinical_rules`):
     $$\text{fraud\_score} = \min\big(0.05 + \text{high\_hits} \cdot 0.28 + \text{med\_hits} \cdot 0.14,\, 0.96\big)$$
  2. Assigns binary classification `"Fraud"` when `fraud_score >= 0.5` else `"Legitimate"` (cohort metrics stored in `evaluation/agentic_cohort_metrics.json`).
  3. Invokes `XAIExplainer` and `log_audit()` across the execution chain (`ingestion` $\rightarrow$ `validation` $\rightarrow$ `risk-scorer` $\rightarrow$ `xai-explainer`) to emit a tamper-evident audit record.

---

## 4. XAI Attribution & Audit Ledger Service (`Approach-3-Agentic-AI/app/services/`)

> [!NOTE]
> **Superseded / Upgraded (v0.2.0):** [`app/services/xai_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/services/xai_service.py) (`80` lines) now uses `BASE_SCORE = 0.05`, `SEVERITY_WEIGHT = {"HIGH": 0.28, "MEDIUM": 0.14}`, `SCORE_CAP = 0.96`, and `RULE_FEATURES` inside `XAIExplainer.explain_prediction(input_data, findings=None)`, computing proportional cap `scale` and returning `{"feature_importances", "rule_contributions", "base_score", "score", "method": "exact additive rule attribution"}`. Its in-memory ledger is now bounded via `audit_log: Deque[Dict[str, Any]] = deque(maxlen=500)` using `time.time_ns()` to derive each 12-character SHA-256 `id`. Historical summary below is preserved untouched.

### [`app/services/xai_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/services/xai_service.py) (`1,290` B, `43` lines)
- **Exports:** `XAIExplainer` (`explain_prediction`, `_calculate_impact`), `log_audit()`, `get_audit_trail()`.
- **Production & Research Role:**
  - `XAIExplainer.explain_prediction(input_data)` maps clinical features to static normalized attribution weights (`claim_amount: 0.30`, `cluster: 0.25`, `patient_age: 0.15`, `patient_income: 0.10`, fallback `0.05`) tagged with `"shap-approximation"` for lightweight UI explanation panels.
  - `log_audit(agent, status, details)` constructs a timestamped event record stamped with a 12-character SHA-256 cryptographic digest (`entry["id"]`) in the in-memory `audit_log` store, retrievable via `get_audit_trail()`.

---

## 5. Module Integration Documentation (`Approach-3-Agentic-AI/docs/`)

### [`Approach-3-Agentic-AI/docs/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/docs/README.md) (`2,941` B)
- **Production Role:** Documents Approach 3's team ownership boundary, REST wire schemas matching `backend/node-api/src/shared/schemas.ts`, and integration steps into the Enterprise Dashboard.

---

### [`Approach-3-Agentic-AI/documentation/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/documentation/README.md) (`3,839` B, `44` lines)
- **Production Role:** Companion architecture guide documenting both the standalone FastAPI service (`:8020`, `4`-stage sequential pipeline) and the integrated 7-tool orchestrator in [`Approch-1/src/agentic_engine.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/agentic_engine.py), 6 clinical deterministic rules, and cohort benchmark artifacts.

---

### [`Approach-3-Agentic-AI/evaluation/`](file:///C:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/evaluation/README.md) Artifacts (`3` Files)
- [`evaluation/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/evaluation/README.md) (`2,186` B): Cohort evaluation summary across the `n=50` Indian clinical cohort (`25` Legit / `25` Fraud, stored F1 `1.0`, `0.107 ms`, Tier-2 verdicts `21` APPROVED / `6` FLAGGED / `23` SIU), `n=100` Mock cohort (`50`/`50`, 7-tool F1 `1.0`, Tier-2 `37`/`14`/`49`), and standalone TestClient snake/Pascal verification (`0.05` Legit / `0.96` Fraud).
- [`evaluation/agentic_cohort_metrics.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json) (`1,760` B, `54` lines): Machine-readable cohort evaluation payload consumed by reporting and presentation generators.
- [`evaluation/approach3_cohort_summary.png`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/evaluation/approach3_cohort_summary.png) (`180,474` B): Cohort risk distribution and Tier-2 triage summary chart.

**Evidence:** `Approach-3-Agentic-AI/app/api/predict.py`, `Approach-3-Agentic-AI/documentation/README.md`, `Approach-3-Agentic-AI/evaluation/README.md`, `Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json`.
