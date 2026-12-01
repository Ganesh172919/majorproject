# Agentic AI API Endpoints (`Approach-3-Agentic-AI/app/api/`)

## 1. File Inventory

- [`predict.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/api/predict.py):
  - Pydantic contracts `ClaimInput` and `AgentResponse`.
  - Exposes `POST /agentic/predict/`, executing the 4-stage pipeline (`ingestion`, `validation`, `risk-scorer`, `xai-explainer`) and returning bounded fraud scores and chronological audit trails.

> [!NOTE]
> **Schema, 6-Agent Chain & Rule Engine Sync (v0.2.0, Verified 2026-11-11):** [`predict.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/api/predict.py) (`188` lines) registers `APIRouter(prefix="/predict")` mounted under `/agentic` in [`main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/main.py) (serving both `POST /agentic/predict` and `POST /agentic/predict/`), configures `ClaimInput` with `extra="allow"` and `populate_by_name=True` (mapping both `snake_case` and `PascalCase` aliases, with optional `cluster`, `diagnosis_codes`, `procedure_codes`, and `claim_date`), and executes the **6-agent chain** (`ingestion -> validation -> risk-scorer -> xai-explainer -> decision-policy -> audit`) with per-step `latency_ms` (`time.perf_counter()`). `validation` checks `KNOWN_SPECIALTIES`, `KNOWN_CLAIM_TYPES`, `KNOWN_METHODS`, and `patient_income <= 0` (`status="completed_with_warnings"` when warned); `_evaluate_clinical_rules` scores 6 clinical rules (`min(0.05 + high_hits*0.28 + med_hits*0.14, 0.96)`, flagging `"Fraud"` at `>= 0.5`); `decision-policy` sets `review_route` (`ESCALATE_TO_SIU` at `>= 0.75`, `MANUAL_REVIEW` if `findings`, else `ROUTINE_REVIEW`); `audit` records `requires_human_review: True`; and `AgentResponse` returns `model_name="Approach3-RuleAgentChain"`, `feature_count=len(features)` (`6`), and `agent_id=f"agent-chain-{audit_id}"`.
