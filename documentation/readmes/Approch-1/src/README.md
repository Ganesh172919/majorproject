# Approach 1 Core Library (`Approch-1/src/`)

## 1. Directory Overview

The `Approch-1/src/` package contains the core modular Python codebase powering data ingestion, preprocessing, cost-sensitive model training, permutation & baseline-deviation XAI, SQLite persistence, user authentication & multi-approach chat, Indian cohort seeding, optical document verification, forensic dossier compilation, and multi-provider LLM adjudication.

---

## 2. File-by-File Technical Reference

### Configuration & Data Infrastructure
- [`__init__.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/__init__.py): Python package marker exposing Approach 1 modules under `src.*`.
- [`config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py): Central configuration module defining absolute/relative paths (`RAW_DATA_PATH`, `PROCESSED_DATA_DIR`, `MODELS_DIR`, `EVALUATION_DIR`, `WEBAPP_HOST`, `WEBAPP_PORT`), API key rotation pools (`OPENROUTER_KEY_POOL`, `GROQ_KEY_POOL`, `GEMINI_KEY_POOL`, `FIREWORKS_KEY_POOL`, `DECISION_REQUEST_TIMEOUT_SECONDS=25.0`, `DECISION_TOTAL_BUDGET_SECONDS=45.0`), and clinical risk cost constants ($C_{FN}=\$10,000, C_{FP}=\$150$).
- [`logger.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/logger.py): Structured logging factory instantiating rotating file handlers and console formatters (`get_logger`, `get_decision_logger`).
- [`data_loader.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/data_loader.py): Loads the raw dataset from `Health Insurance Fraud Claims.xlsx`, validates required columns, parses `ClaimDate`, and maps `ClaimLegitimacy` strings to binary integers `{0, 1}`.
- [`preprocessor.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/preprocessor.py): Constructs scikit-learn `ColumnTransformer` applying `StandardScaler` to numerical fields and `OneHotEncoder(sparse_output=False)` to categorical attributes. Extracts `ClaimYear`, `ClaimMonth`, and `ClaimDayOfWeek`, yielding the frozen 29-feature contract. Exposes `transform_single_claim()` and `transform_batch_claims()`.

### Modeling, Evaluation & Explainability
- [`models/`](models/README.md): Object-oriented model wrappers inheriting from `BaseFraudClassifier`.
- [`pipeline.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/pipeline.py): End-to-end orchestrator running stratified 70/15/15 splits, 5-fold cross-validation, threshold sweeps, probability calibration, and serialization to `.joblib`.
- [`evaluation.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/evaluation.py): Computes accuracy, precision, recall, F1-score, ROC-AUC, PR-AUC (Average Precision), Brier score, and generates confusion matrices and calibration curves.
- [`xai.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/xai.py): Explainable AI engine providing `compute_permutation_importance()` (`sklearn.inspection.permutation_importance` scored on `average_precision`), `explain_single_claim()` (SHAP-style directional perturbation relative to the training baseline mean), and `plot_xai_waterfall()` visual charts.

### Clinical Adjudication & Forensic Subsystems
- [`decision_model.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/decision_model.py): Implements `ClaimDecisionModel`, a multi-provider resilient LLM adjudication engine cascading across OpenRouter (`openrouter/free`, `OPENROUTER_ALLOW_PAID=false`), Groq (`qwen/qwen3.8-27b`), Google Gemini (`gemini-3.5-flash-lite`), Fireworks AI (`gpt-oss-120b`), and a deterministic Clinical Heuristic Decision Engine (`25.0s`/`45.0s` budget).
- [`document_verifier.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/document_verifier.py): Optical and structural document verifier auditing uploaded medical bills for itemized sum tampering, date inconsistencies, and invalid CPT/ICD codes.
- [`dossier_generator.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/dossier_generator.py): Generates audit-ready forensic PDF dossiers combining claim demographics, model scores, directional baseline-deviation XAI waterfall tables, document audit checks, and LLM narratives.
- [`billing_pdf_generator.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/billing_pdf_generator.py): Synthesizes realistic CMS-1500 format clinical billing invoice PDFs for benchmark evaluation.
- [`database.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/database.py): Manages SQLite persistence (`database/claims_decision.db`) with normalized schemas (`users`, `claims`, `evaluations`, `adjudication_audits`) and transactional CRUD utilities.
- [`auth_and_chat.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/auth_and_chat.py): FastAPI `APIRouter` (`571` lines, `27,378` B) implementing **8** routes: cookie/Bearer session auth (`/api/auth/{register,login,logout,me,demo}`), per-user claim history (`/api/claims/my-history`), Indian benchmark retrieval (`/api/benchmark/indian`), and multi-approach conversational chat (`/api/chat`, persisted in `user_chat_logs`). Also note `xai.py` above uses `grouped_training_mean_replacement` (`is_additive=False`, `is_causal=False`) plus `_optional_tree_shap()`.
- [`indian_agentic_seeder.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/indian_agentic_seeder.py): Cohort seeder & 4-stage pipeline (`run_four_stage_agentic_audit`, `seed_indian_agentic_cases`, 527 lines) creating 50 disjoint Indian clinical cases (`25` Legit / `25` Fraud), billing PDFs, SQLite rows (`is_mock_sample=2`), and `evaluation/indian_agentic_benchmark.json`.
- [`agentic_engine.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/agentic_engine.py) (`48,410` B, `995` lines, `16` functions): Multi-signal agentic investigation & intake suite orchestrator exposing `get_intake_thresholds()`, `get_intake_resources()`, `evaluate_intake_suite()`, `get_historical_knn_index()`, `find_similar_historical_claims()` (`k=5`), `run_deterministic_fraud_rules()`, `fuse_agentic_signals()` (`FUSION_WEIGHTS`: `Intake_ML_28_NoCluster=0.30`, `Baseline_ML_29=0.25`, `PyTorch_DL_29=0.20`, `Deterministic_Rules=0.15`, `Historical_KNN_Rate=0.10`), `run_counterfactual_amount_check()`, `run_agentic_investigation()`, `get_dl_laboratory_summary()`, `get_four_regime_matrix()`, `get_documentation_catalog()`, and `read_documentation_item()`.

> [!NOTE]
> **Persistence & Configuration Details (Verified 2026-11-11):**
> - [`database.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/database.py) provisions SQLite tables `users`, `claims`, `evaluations`, and `adjudication_audits` (plus `ALTER TABLE` telemetry columns `decision_source`, `model_used`, `run_log_json`), `5` indexes, and `4` seeded reviewer personas (`dr_sarah_chen`, `marcus_vance`, `elena_rodriguez`, `dev_auditor`).
> - [`config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py) reads `DEMO_LOGIN_USERNAME` (default `"dev_auditor"`), `GEMINI_BASE_URL` (default `"https://generativelanguage.googleapis.com/v1beta/openai"`), and `GEMINI_MODEL` (code default `"gemini-3.5-flash-lite"`, whereas `Approch-1/.env.example` shows `gemini-2.0-flash`), alongside bounded budgets `DECISION_MAX_KEYS_PER_PROVIDER` (`3`, clamped `[1,6]`), `DECISION_REQUEST_TIMEOUT_SECONDS` (`25.0`, `[0.5,60.0]`), `DECISION_TOTAL_BUDGET_SECONDS` (`45.0`, `[1.0,90.0]`), and `SESSION_TTL_HOURS` (`12`, `[0.25,168.0]`).

**Evidence:** `Approch-1/src/agentic_engine.py`, `Approch-1/src/database.py`, `Approch-1/src/config.py`, `Approch-1/.env.example`.
