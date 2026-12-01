# Agentic AI Application Source Code (`Approach-3-Agentic-AI/app/`)

## 1. Directory Overview

This package contains the core FastAPI routers, multi-agent orchestration pipelines, Pydantic validation schemas, and XAI attribution services for Approach 3.

---

## 2. File-by-File Technical Reference

- [`__init__.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/__init__.py): Package initialization.
- [`main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/main.py):
  - Initializes FastAPI application.
  - Configures CORS middleware allowing requests from local gateways and React frontend.
  - Mounts `/predict` router.
- [`api/predict.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/api/predict.py):
  - **`ClaimInput` Schema:** Validates `claim_amount`, `patient_age`, `patient_income`, `claim_type`, `provider_specialty`, `cluster`, `submission_method`, and optional diagnostic/procedure code lists.
  - **`AgentResponse` Schema:** Returns `prediction`, `fraud_score`, `model_name`, `feature_count`, `agent_id`, and `audit_trail`.
  - **4-Stage Pipeline:** Executes `ingestion` $\rightarrow$ `validation` $\rightarrow$ `risk-scorer` $\rightarrow$ `xai-explainer`, appending sequential ISO timestamps and status logs.
- [`services/xai_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/services/xai_service.py):
  - Evaluates local feature contributions and generates natural-language explanations detailing clinical and financial fraud drivers.

> [!NOTE]
> **Schema, Export & v0.2.0 6-Agent Upgrade (Verified 2026-11-11):**
> - [`__init__.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/__init__.py) exports `log_audit` and `get_audit_trail` from `.services.xai_service` alongside package version metadata.
> - [`main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/main.py) (`35` lines, `version="0.2.0"`) restricts CORS (`allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:3000", "http://localhost:3000"]`, `allow_credentials=False`, `allow_methods=["GET", "POST"]`, `allow_headers=["Content-Type"]`), installs a non-echoing `validation_error` handler returning HTTP `422` (`{"detail": [{"loc", "msg", "type"}]}`), mounts `predict_router` under prefix `/agentic` (`POST /agentic/predict` and `/agentic/predict/`), and exposes `GET /health` returning `{"status": "healthy", "service": "agentic-ai-fraud-detection", "agents": 6}`.
> - [`api/predict.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/api/predict.py) (`188` lines) defines `ClaimInput` with `extra="allow"` and `populate_by_name=True` (normalizing `PascalCase` and `snake_case` aliases, with optional `cluster`, `diagnosis_codes`, `procedure_codes`, `claim_date`), executes the **6-agent chain** (`ingestion -> validation -> risk-scorer -> xai-explainer -> decision-policy -> audit`) with per-step `latency_ms` (`time.perf_counter()`), flags `status="completed_with_warnings"` when `validation` detects unknown `KNOWN_SPECIALTIES`/`KNOWN_CLAIM_TYPES`/`KNOWN_METHODS` or `patient_income <= 0`, sets `review_route` (`ESCALATE_TO_SIU` at `>= 0.75`, `MANUAL_REVIEW` if `findings`, else `ROUTINE_REVIEW`) in `decision-policy`, records `requires_human_review: True` in `audit`, scores 6 clinical rules capped at `0.96`, and returns `model_name="Approach3-RuleAgentChain"`, `feature_count=len(features)` (`6`), and `agent_id=f"agent-chain-{audit_id}"`.
> - [`services/xai_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/services/xai_service.py) (`80` lines) uses `BASE_SCORE = 0.05`, `SEVERITY_WEIGHT = {"HIGH": 0.28, "MEDIUM": 0.14}`, `SCORE_CAP = 0.96`, `RULE_FEATURES`, and proportional cap `scale` inside `XAIExplainer.explain_prediction(input_data, findings=None)` (`method="exact additive rule attribution"`) plus a bounded `audit_log: Deque[Dict[str, Any]] = deque(maxlen=500)` using `time.time_ns()` for 12-char SHA-256 `id` values.
