# Agentic AI Explainability & Audit Services (`Approach-3-Agentic-AI/app/services/`)

## 1. File Inventory

- [`xai_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approach-3-Agentic-AI/app/services/xai_service.py):
  - `XAIExplainer`: Computes local feature attribution weights (`claim_amount`, `cluster`, `patient_age`, `patient_income`) using `"shap-approximation"`.
  - `log_audit()`: Appends immutable audit events stamped with ISO-8601 timestamps and cryptographic 12-character SHA-256 digests.
  - `get_audit_trail()`: Retrieves the global ledger of agent actions.

> [!NOTE]
> **v0.2.0 Service Upgrade (`xai_service.py`, 80 lines):** `XAIExplainer.explain_prediction(input_data, findings=None)` supersedes the earlier `"shap-approximation"` heuristic with `BASE_SCORE = 0.05`, `SEVERITY_WEIGHT = {"HIGH": 0.28, "MEDIUM": 0.14}`, `SCORE_CAP = 0.96`, and `RULE_FEATURES`, computing proportional cap `scale` and returning `{"feature_importances", "rule_contributions", "base_score", "score", "method": "exact additive rule attribution"}`. The in-memory ledger uses `audit_log: Deque[Dict[str, Any]] = deque(maxlen=500)` and `time.time_ns()` to generate 12-character SHA-256 `id` digests.
