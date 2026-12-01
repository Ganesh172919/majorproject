# File-by-File Production & Research Reference: Approach 1 (`Approch-1/`)

> **Module Role:** Classical Machine Learning Pipeline, Tabular `DenseMLP` Baseline, Multi-Provider LLM Clinical Adjudication Cascade, Cross-Paradigm Synthesis, Local Authentication & Multi-Model Chat, Forensic PDF Billing/Dossier Engine, IEEE Paper Pipeline, and FastAPI Web Portal (`http://127.0.0.1:8001`).  
> **Scope:** Complete production and research specification for every non-ignored workspace file inside `Approch-1/` (non-bill code/assets plus `150` generated PDF statements: `100` `BILL_BENCH-*.pdf` in `database/benchmark_bills/` and `50` `BILL_IND-AG-*.pdf` in `database/benchmark_bills/extra_cohort/`).

---

## 1. Architecture & Component Relationships

```mermaid
flowchart LR
    Raw["data/raw/Health Insurance Fraud Claims.xlsx\n(4,500 rows, 19 cols)"] --> Loader["src/data_loader.py"]
    Loader --> Prep["src/preprocessor.py\n(29 features, ClaimStatus excluded)"]
    Prep --> Models["src/models/*\n(LR, RF, XGB, SVM, GBM, DenseMLP)"]
    Models --> Eval["src/evaluation.py + src/xai.py\n(5-Fold CV, Permutation XAI)"]
    Prep --> WebApp["webapp/app.py\n(FastAPI :8001, 41 routes)"]
    Models --> WebApp
    AuthChat["src/auth_and_chat.py\n(7 routes: Auth + Multi-Model Chat)"] --> WebApp
    Decision["src/decision_model.py\n(OpenRouter -> Groq -> Gemini -> Fireworks -> Heuristic)"] --> WebApp
    Docs["src/document_verifier.py + dossier_generator.py + billing_pdf_generator.py"] --> WebApp
    Seeder["scripts/seed_database.py + src/indian_agentic_seeder.py\n(150 Bill PDFs + Disjoint Real Cohort)"] --> DB["database/claims_decision.db\n(SQLite WAL)"]
    DB <--> WebApp
    Eval --> Paper["paper/* + scripts/generate_*_pdf.py\n(IEEE Paper + Technical Report)"]
```

### Subsystem Inventory Summary

| Directory | File Count | Role |
|---|---:|---|
| `Approch-1/` (root) | 7 | Secrets/env config, Python dependencies, historical result snapshots (`KEY_RESULTS.md`, `results.md`) |
| `Approch-1/src/` | 16 | Preprocessing, pipeline, evaluation, permutation XAI, 4-stage LLM cascade, auth/chat router, PDF forensics, SQLite DB |
| `Approch-1/src/models/` | 9 | OOP `BaseFraudClassifier` hierarchy for 5 classical estimators + sklearn `DenseMLP` |
| `Approch-1/webapp/` & subdirs | 9+vendor | `1,290`-line FastAPI backend (`41` endpoints: `33` + `8`), `3,490`-line single-page clinical adjudication portal, and offline `/static/` assets (`research.js`, local Tailwind/Chart.js/FontAwesome) |
| `Approch-1/scripts/` | 17 | Pipeline orchestration, DB seeding, load/integration tests, PDF/plot generators, and 5 legacy `project/` scripts |
| `Approch-1/data/` | 18 | Raw Excel source (`886,099` B), fitted `preprocessor.joblib`, `29`-feature CSV/NPY train/val/test splits |
| `Approch-1/models/` | 7 | 6 serialized `.joblib` estimators (`DenseMLP`, `GradientBoosting`, `LogisticRegression`, `RandomForest`, `SVM`, `XGBoost`) |
| `Approch-1/database/` | 155 | SQLite WAL database (`1,093,632` B), 1 sample dossier PDF, `150` synthetic bill PDFs (`100` `BILL_BENCH-*` + `50` `BILL_IND-AG-*`) |
| `Approch-1/notebooks/` | 13 | 12 Jupyter exploratory/training notebooks + directory guide |
| `Approch-1/logs/` | 7 | Adjudication, pipeline, webapp logs (`claims_adjudication.log`, `webapp.log`, `pipeline.log`) + `training_metrics.json` |
| `Approch-1/evaluation/` | 54 | Benchmark JSON/CSV tables, 5-fold CV stats, Indian Agentic metrics, stress test JSON, 43 diagnostic & EDA PNGs |
| `Approch-1/paper/` | 26 | IEEE LaTeX (`ieee_paper.tex`), Markdown, compiled PDF (`3.67` MB), BibTeX (`references.bib`), 19 figures |
| `Approch-1/documentation/` | 11 | Maintained 8-chapter docs + `APPROACH_1_TECHNICAL_REPORT.pdf` + `RESEARCH_PROGRESS_AND_SUBMISSION_REPORT.md` |
| `Approch-1/docs/` | 18 | Historical HTML portals (`full_documentation.html`, `archify/interactive.html`), legacy Markdown stubs, 5 architecture diagrams |

---

## 2. Root Files (`Approch-1/`)

| File | Size (B) | Lines | Production & Research Role |
|---|---:|---:|---|
| `.env` | 3,827 | 55 | Local git-ignored runtime secret store for Approach 1 (`OPENROUTER_*`, `GROQ_*`, `GEMINI_*`, `FIREWORKS_*`, `DATABASE_PATH`, `WEBAPP_*`). Secret values are never checked into git or echoed in docs. |
| `.env.example` | 1,345 | 35 | Sanitized template defining OpenRouter (`OPENROUTER_API_KEY`, `OPENROUTER_FALLBACK_KEY`, `OPENROUTER_KEY_POOL`, `OPENROUTER_MODEL=openrouter/free`, `OPENROUTER_FALLBACK_MODEL=nvidia/nemotron-3.5-lightning:free`), Groq (`GROQ_MODEL=qwen/qwen3.8-27b`, `GROQ_FALLBACK_MODEL=openai/gpt-oss-120b`), Gemini (`GEMINI_MODEL=gemini-2.0-flash`), Fireworks (`FIREWORKS_MODEL=accounts/fireworks/models/gpt-oss-120b`), `DATABASE_PATH=database/claims_decision.db`, and `WEBAPP_HOST=127.0.0.1`, `WEBAPP_PORT=8001`. |
| `.gitignore` | 266 | 20 | Excludes `.venv/`, `__pycache__/`, `.env`, SQLite `-wal`/`-shm` sidecars, and temporary artifacts. |
| `requirements.txt` | 1,036 | 26 | Verified Python 3.11 dependency spec covering `pandas>=2.0`, `numpy>=1.24`, `openpyxl>=3.1`, `PyYAML>=6.0`, `scikit-learn>=1.3`, `joblib>=1.3`, `xgboost>=2.0`, `matplotlib>=3.7`, `seaborn>=0.12`, `fpdf2>=2.7`, `python-pptx>=0.6.23`, and `Flask>=3.0` (while live portal runtime additionally imports `fastapi`, `uvicorn`, `pypdf`, and `reportlab`). |
| `KEY_RESULTS.md` | 1,971 | 25 | Historical October 20, 2026 evaluation snapshot of the 5-model classical benchmark (`GradientBoosting` val F1 `1.0000`, `XGBoost` test F1 `0.9877`). Preserved verbatim; retains a legacy line 23 statement superseded by `webapp/app.py` and `documentation/`. |
| `results.md` | 1,971 | 25 | Byte-identical mirror of `KEY_RESULTS.md` retained for direct root-level discovery. |
| `README.md` | 11,268 | 119 | Maintained Approach 1 entry guide covering 6 models, 4-stage LLM cascade, auth/chat router, `27` routes, `150` bills, SQLite WAL DB, and CLI launch instructions. |

---

## 3. Core Python Source (`Approch-1/src/`)

| File | Size (B) | Lines | Exports & Responsibilities |
|---|---:|---:|---|
| `__init__.py` | 84 | 4 | Package initializer exposing `Approch-1/src` as an importable Python package. |
| `config.py` | 5,592 | 153 | Central dynamic `pathlib.Path` resolver (`SRC_DIR`, `APPROACH_ROOT`, `PROJECT_ROOT`, `RAW_DATA_PATH`, `PROCESSED_DATA_DIR`, `MODELS_DIR`, `EVALUATION_DIR`, `LOGS_DIR`, `DATABASE_PATH`, `PAPER_DIR`, `WEBAPP_DIR`). Declares the leakage-free 29-feature schema (`NUMERIC_FEATURES` [7], `INTAKE_NUMERIC_FEATURES` [6 excluding `Cluster`], `CATEGORICAL_FEATURES` [6 expanding to 22 OHE columns], `CATEGORICAL_CATEGORIES`, `LEAKY_COLUMNS=['ClaimStatus']`, `TARGET_MAP={'Fraud':1,'Legitimate':0}`). Configures `OPENROUTER_FREE_MODELS`, Groq, `GEMINI_*`, Fireworks, `WEBAPP_PORT=8001`, `RANDOM_STATE=42`, `CV_FOLDS=5`, and `0.70/0.15/0.15` splits. |
| `logger.py` | 3,881 | 105 | Configures structured formatters and rotating file handlers via `get_logger`, `get_webapp_logger` (`logs/webapp.log`), and `get_decision_logger` (`logs/claims_adjudication.log`). |
| `data_loader.py` | 2,000 | 59 | `compute_file_hash` (SHA-256 provenance verification) and `load_raw_dataset` (reads `Health Insurance Fraud Claims.xlsx` via `openpyxl`). |
| `preprocessor.py` | 13,507 | 336 | `build_date_features` (`ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`), `clean_and_prepare_features`, `create_preprocessor` (`ColumnTransformer` with `StandardScaler` + deterministic `OneHotEncoder`), `run_preprocessing_pipeline`, `transform_single_claim`, and `transform_batch_claims`. Produces the frozen 29-feature contract shared with Approach 2 MLP. |
| `pipeline.py` | 14,592 | 376 | `instantiate_model` and `run_training_pipeline` — orchestrates loading splits, fitting all 6 `BaseFraudClassifier` subclasses, running 5-fold stratified CV, calibration, permutation XAI, and persisting `.joblib` artifacts + JSON/CSV metrics. |
| `evaluation.py` | 7,098 | 201 | `calculate_metrics`, `find_optimal_threshold`, `run_stratified_cross_validation` (5 folds, Brier score + mean/std metrics), `plot_confusion_matrix`, `plot_roc_curve`, `plot_pr_curve`, `plot_calibration_curves`. |
| `xai.py` | 4,104 | 117 | `compute_permutation_importance`, `explain_single_claim` (top positive/negative feature contributors for real-time claims), and `plot_xai_waterfall`. Note: Approch-1 XAI uses permutation attribution/linear sensitivity rather than exact SHAP Shapley values unless paired with external notebooks. |
| `decision_model.py` | 29,208 | 502 | `_mask_key` and `ClaimDecisionModel` (`evaluate_claim`, `_call_openrouter_adjudication`, `_call_groq_adjudication`, `_call_gemini_adjudication`, `_call_fireworks_adjudication`, `_extract_json_from_response`, `_clinical_heuristic_adjudication`, `_build_adjudication_prompt`). Executes a resilient cascade: OpenRouter (`openrouter/free`, `OPENROUTER_ALLOW_PAID=false`) -> Groq (`qwen/qwen3.8-27b`) -> Google Gemini (`gemini-3.5-flash-lite`) -> Fireworks (`gpt-oss-120b`) -> local heuristic fallback (`25.0s`/`45.0s` budget) with structured JSON verdicts (`APPROVED`, `FLAGGED_FOR_INVESTIGATION`, `ESCALATED_TO_SIU`). |
| `document_verifier.py` | 11,105 | 283 | `DocumentVerifier` (`extract_statement_text`, `parse_statement_fields`, `verify_claim_against_document`) using `pypdf` to extract billed amounts, patient/hospital metadata, CPT/ICD indicators, and detect statement-vs-claim discrepancies. |
| `dossier_generator.py` | 13,351 | 309 | `generate_claim_dossier_pdf` using `reportlab` to compile a forensic claim adjudication dossier PDF combining consensus probabilities, XAI attributions, LLM clinical rationale, and SIU action items. |
| `billing_pdf_generator.py` | 13,565 | 335 | `MedicalBillingPDF` (`fpdf2` custom `FPDF` header/footer layout) and `generate_billing_pdf` generating itemized CMS-1500 / Indian clinical PDF statements under `database/benchmark_bills/`. |
| `database.py` | 22,596 | 608 | SQLite WAL persistence engine (`get_connection`, `init_db`, `seed_sample_users`) with PBKDF2-HMAC-SHA256 authentication (`hash_password`, `verify_password`, `create_user_account`, `authenticate_user`, `get_user_by_token`, `invalidate_session`), claim & audit writers (`save_claim`, `save_evaluation`, `save_adjudication_audit`), and query helpers (`get_recent_claims`, `get_all_benchmark_claims`, `get_indian_agentic_claims`, `get_claim_details`, `get_users`, `get_claims_by_user`). |
| `auth_and_chat.py` | 20,939 | 479 | FastAPI `APIRouter` exposing **7 endpoints** (`/api/auth/register`, `/api/auth/login`, `/api/auth/logout`, `/api/auth/me`, `/api/claims/my-history`, `/api/benchmark/indian`, `/api/chat`). Defines `_ensure_chat_table` (`user_chat_logs`), bearer/cookie session helpers (`resolve_session_token`, `resolve_current_user`), Pydantic models (`RegisterRequest`, `LoginRequest`, `ModelChatRequest`), `_extract_inline_claim`, `api_talk_with_all_models`, and `_query_cloud_advisor` (runs live 6-model classical + Approach 2 DL + Approach 3 agentic inference alongside cloud LLM narrative or deterministic clinical synthesis). |
| `indian_agentic_seeder.py` | 22,574 | 527 | `_pick_indian_persona`, `run_four_stage_agentic_audit`, `_evaluate_dl_row`, `seed_indian_agentic_cases`, `seed_indian_agentic_cases_standalone`. Evaluates 50 disjoint Indian real-data claims (`is_mock_sample=2`), generates `50` `BILL_IND-AG-*.pdf` statements, persists audit rows in SQLite, and writes `evaluation/indian_agentic_benchmark.json` (TP=25, FP=0, TN=25, FN=0; 100% F1). |
| `agentic_engine.py` | 48,410 | 995 | 16-function multi-signal orchestrator exposing `get_intake_thresholds`, `get_intake_resources`, `evaluate_intake_suite`, `get_historical_knn_index`, `find_similar_historical_claims` (`k=5`), `run_deterministic_fraud_rules`, `fuse_agentic_signals` (`FUSION_WEIGHTS`: `Intake_ML_28_NoCluster=0.30`, `Baseline_ML_29=0.25`, `PyTorch_DL_29=0.20`, `Deterministic_Rules=0.15`, `Historical_KNN_Rate=0.10`), `run_counterfactual_amount_check`, `run_agentic_investigation`, `get_dl_laboratory_summary`, `get_four_regime_matrix`, `get_documentation_catalog`, and `read_documentation_item`. |
| `README.md` | 5,158 | 31 | Package overview for `Approch-1/src/` Python modules. |

> [!NOTE]
> **Updated Size & Endpoint Count (Verified 2026-11-11):** [`Approch-1/src/auth_and_chat.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/auth_and_chat.py) has expanded on disk to `571` lines (`27,378` B) and now exposes **8** routes (`/api/auth/{register,login,logout,me,demo}`, `/api/claims/my-history`, `/api/benchmark/indian`, `/api/chat`). Historical row values above are preserved intact.

---

## 4. Model Wrappers (`Approch-1/src/models/`)

All estimators inherit from [`BaseFraudClassifier`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/base_model.py), standardizing balanced class weights, threshold tuning, latency profiling, and `.joblib` persistence.

| File | Size (B) | Lines | Class & Methods | Research Role |
|---|---:|---:|---|---|
| `__init__.py` | 815 | 24 | Exports all 6 model wrapper classes and `BaseFraudClassifier`. | Clean package API for `pipeline.py` & `webapp/app.py`. |
| `base_model.py` | 21,099 | 495 | `class BaseFraudClassifier`: `__init__`, `build_estimator`, `fit`, `predict_proba`, `predict`, `predict_with_tier`, `tune_threshold_for_f1`, `set_optimal_threshold`, `tune_threshold_for_cost`, `profile_inference`, `get_feature_importances`, `save`, `load`, `__repr__`. | Cost-sensitive F1/cost threshold optimization & reproducible `joblib` serialization. |
| `logistic_regression.py` | 9,708 | 227 | `class FraudLogisticRegression`: `build_estimator`, `get_coefficients`, `get_odds_ratios`, `get_odds_ratio_table`, `explain_sample_linear`. | Interpretable L2 linear baseline (`1,103` B); Test Recall `1.0000`, F1 `0.7692`, ROC-AUC `0.9950`. |
| `random_forest.py` | 10,541 | 243 | `class FraudRandomForest`: `build_estimator`, `get_oob_score`, `get_tree_depths`, `get_leaf_counts`, `predict_with_uncertainty`, `get_top_gini_features`. | Bagged tree ensemble (`3,465,961` B); Test F1 `0.9873`, ROC-AUC `1.0000` (`0.999961`), PR-AUC `0.9994`. |
| `xgboost_model.py` | 10,228 | 239 | `class FraudXGBoost`: `build_estimator`, `fit_with_ratio`, `get_feature_importances_by_type`, `get_top_gain_features`, `get_booster_info`. | Top test F1 (`0.9877`) gradient boosted trees (`85,788` B); Test Recall `1.0000`, FP=`1`, FN=`0`. |
| `svm_model.py` | 7,695 | 182 | `class FraudSVM`: `build_estimator`, `decision_function`, `get_support_vector_stats`, `get_margin_distribution`. | RBF-kernel calibrated margin classifier (`96,459` B); Test F1 `0.8352` (`0.9114` in tuned `benchmark_comparison.json`). |
| `gradient_boosting.py` | 7,962 | 182 | `class FraudGradientBoosting`: `build_estimator`, `get_iteration_count`, `get_loss_history`, `get_binning_summary`. | Best model by validation F1 (`1.0000`, saved in `best_model.txt`); Test F1 `0.9873`, Brier `0.000427` (5-fold CV). |
| `deep_learning.py` | 10,337 | 223 | `class FraudDenseMLP`: `build_estimator`, `get_network_architecture`, `get_parameter_count`, `get_loss_curve`, `get_input_layer_sensitivities`. | `scikit-learn` `MLPClassifier` tabular neural baseline (`164,650` B); CV F1 `0.9018`, Test ROC-AUC `0.9959`. Not PyTorch. |
| `README.md` | 3,336 | 60 | Documents class inheritance and parameter benchmarks across the 6 wrappers. | Quick reference for adding or inspecting estimators. |

---

## 5. FastAPI Web Portal (`Approch-1/webapp/`)

| File | Size (B) | Lines | Production & Research Role |
|---|---:|---:|---|
| `app.py` | 54,802 | 1,290 | FastAPI server on port `8001` (`get_loaded_resources`, `ClaimInput`, `BatchClaimInput`, `evaluate_deep_learning_suite`, `evaluate_agentic_pipeline`, `startup_event`, `allow_inf_nan=False`, non-echoing `422` handler). Mounts `auth_and_chat_router` (8 routes) alongside 33 core routes for a verified total of **41 HTTP endpoints**. |
| `templates/index.html` | 253,825 | 3,490 | Offline Tailwind CSS + Chart.js `4.4.8` + FontAwesome `6.4.0` + [`static/research.js`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/static/research.js) single-page adjudication UI: claim input + 4 sample claim buttons, PDF invoice auto-fill upload, 6-model + Cross-Paradigm Synthesis cards, XAI waterfall canvas, `benchmarkModal`, `billsModal` (`openBillsModalBtn` covering all `150` bills + `loadIndianAgenticSummaryCard()`), `batchModal`, auth buttons (`openLoginBtn`, `openRegisterBtn`, `openMyHistoryBtn`), and multi-model interactive chat panel. |
| `README.md` | - | - | Portal architecture guide covering the `41` routes, features, offline `/static/` assets, and sample curl payloads. |
| `templates/README.md` | 1,513 | 12 | Template UI component breakdown for `index.html` (updated sizes/routes/auth/bills controls). |
| `static/README.md` | 896 | 13 | Documents the offline `/static/` bundle (zero CDN dependency during demo) and Tailwind CSS 3.4.17 build command. |
| `static/source.css` | 445 | 9 | Tailwind input directives and focus/scroll-margin accessibility styles compiled into `static/app.css`. |
| `static/app.css` | 41,447 | — | Minified Tailwind CSS bundle compiled from `static/source.css` for offline `:8001` rendering. |
| `static/research.js` | 12,476 | — | Frontend controller script for the `:8001` portal modals, tabs, charts, execution logs, and API calls. |
| `static/vendor/chart.umd.js` | 206,279 | — | Vendored Chart.js `4.4.8` UMD bundle (MIT) served from `/static/vendor/`. |
| `static/vendor/fontawesome.css` | 101,973 | — | Vendored Font Awesome Free `6.4.0` CSS (pairing with `vendor/webfonts/fa-*.woff2`). |

> **Expanded Specification (verified 2026-11-11):**
> - [`src/auth_and_chat.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/auth_and_chat.py) is now `27,378` B (`571` lines) exposing **8 routes** (adding `POST /api/auth/demo`), while [`webapp/app.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/app.py) (`54,802` B, `1,290` lines) exposes **33 core routes** (**41 routes total**; new routes include `/api/diagnostics/requests`, `/api/validation/latest`, `/api/validation/evidence`, `/api/experiments/matrix`, `/api/deep-learning/summary`, `/api/figures/dl/{fig_name}`, `/api/dataset/summary`, `/api/benchmark/all`, `/api/deliverables/{artifact}`, `/api/users`, `/api/claims/recent`, `/api/claims/{claim_id}`).
> - [`src/xai.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/xai.py) (`6,527` B, `139` lines) uses `grouped_training_mean_replacement` (`is_additive=False`, `is_causal=False`) plus `_optional_tree_shap()`; [`scripts/create_notebooks.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/create_notebooks.py) generates and executes **`7/7`** notebooks (`01`–`07` in `66.59s`).
> - `database/benchmark_bills/` contains `100` core `BILL_BENCH-*.pdf` statements at root while `database/benchmark_bills/extra_cohort/` stores the `50` supplementary `BILL_IND-AG-*.pdf` bills.
> - `evaluation/` now includes `model_results.json` (`4,891` B, `176` lines) / `model_results.csv` (`1,716` B, `7` lines) covering **`6`** estimators adding `DenseMLP` (`GradientBoosting` F1 `98.77%`, `SVM` F1 `91.14%`, `DenseMLP` F1 `89.16%`), plus `cross_paradigm_validation.json`, `latency_profile.json`, `live_system_validation.json`, `webapp_validation.json`, `auth_chat_validation.json`, `decision_provider_validation.json`, `notebook_execution.json`, `seed_verification.json` (`36`/`14`/`50`), and `concurrency_stress_test_results.json` (`20/20`).
> - Current exact portal file counts verified on disk: [`webapp/app.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/app.py) is `71,308` B (`1,570` lines, **`36`** route decorators) + [`src/auth_and_chat.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/auth_and_chat.py) (`27,378` B, `571` lines, **`8`** route decorators) = **`44` HTTP endpoints** total (`templates/index.html`: `277,204` B, `3,737` lines).

### Verified Core HTTP Route Contract (`app.py` [36 route decorators] + `src/auth_and_chat.py` [8 route decorators] = 44 Routes)

| Source Module | Method & Route | Handler | Purpose |
|---|---|---|---|
| `webapp/app.py:420` | `GET /` | `serve_home` | Renders `templates/index.html` |
| `webapp/app.py:436` | `GET /api/health` | `health_check` | Returns loaded model count, preprocessor status, LLM pool count |
| `webapp/app.py:455` | `GET /api/diagnostics/requests` | `get_request_log` | Authenticated request diagnostic log (excludes bodies and API keys) |
| `webapp/app.py:463` | `GET /api/decision/models` | `list_decision_models` | Lists configured providers and live/fallback OpenRouter free model catalogue |
| `webapp/app.py:487` | `GET /api/validation/latest` | `latest_validation` | Serves latest validation JSON reports (`cross_paradigm`, `decision_provider`, `webapp`, `browser`, `live_system`) |
| `webapp/app.py:501` | `GET /api/validation/evidence` | `download_validation_evidence` | Streams full `cross_paradigm_validation.json` |
| `webapp/app.py:509` | `GET /api/deliverables/{artifact}` | `download_submission_artifact` | Checks availability (`status`) or downloads submission deliverables |
| `webapp/app.py:528` | `GET /api/users` | `list_users` | Lists seeded/registered portal accounts |
| `webapp/app.py:535` | `GET /api/claims/samples` | `get_sample_claims` | Returns 4 curated fraud & legitimate claim presets |
| `webapp/app.py:615` | `GET /api/claims/recent` | `get_recent_claims_api` | Queries recent adjudicated claims from SQLite |
| `webapp/app.py:622` | `GET /api/claims/{claim_id}` | `get_claim_details_api` | Returns full claim record, ML scores, and audit trace |
| `webapp/app.py:632` | `GET /api/claims/{claim_id}/log` | `claim_execution_log` | Returns recorded stage execution log for a claim |
| `webapp/app.py:645` | `GET /api/benchmarks` | `get_benchmarks_api` | Serves `evaluation/benchmark_comparison.json` & CV metrics |
| `webapp/app.py:655` | `GET /api/paper/pdf` | `download_paper_pdf` | Streams `paper/IEEE_RESEARCH_PAPER.pdf` |
| `webapp/app.py:670` | `GET /api/report/pdf` | `download_technical_report_pdf` | Streams `documentation/APPROACH_1_TECHNICAL_REPORT.pdf` |
| `webapp/app.py:685` | `GET /api/paper/tex` | `download_paper_tex` | Streams `paper/ieee_paper.tex` |
| `webapp/app.py:699` | `GET /api/figures/{fig_name}` | `get_figure` | Serves publication PNG figures safely by basename |
| `webapp/app.py:708` | `GET /api/deep-learning/summary` | `get_deep_learning_summary` | Returns consolidated Approach 2 neural benchmark metrics |
| `webapp/app.py:714` | `GET /api/figures/dl/{fig_name}` | `get_dl_figure` | Serves Approach 2 PNG diagnostic charts safely |
| `webapp/app.py:724` | `GET /api/experiments/matrix` | `get_experiments_matrix_endpoint` | Serves complete 32-row 4-Regime Experiment Matrix |
| `webapp/app.py:730` | `POST /api/agentic/investigate` | `agentic_investigate_endpoint` | Authenticated 7-tool Agent K investigation graph + baseline-29/intake-28/DL telemetry |
| `webapp/app.py:811` | `POST /api/simulate` | `simulate_claim` | Authenticated real six-model what-if slider inference (`no mock curve`) |
| `webapp/app.py:828` | `GET /api/dataset/summary` | `dataset_summary` | Descriptive full-workbook statistics, class counts, and SHA-256 |
| `webapp/app.py:844` | `GET /api/docs/catalog` | `get_docs_catalog_endpoint` | Lists platform documentation items across approaches |
| `webapp/app.py:850` | `GET /api/docs/view` | `read_doc_endpoint` | Reads formatted Markdown documentation item by `doc_key` |
| `webapp/app.py:861` | `GET /api/deliverables/ppt` | `download_presentation_pptx` | Streams `submission/deliverables/Presentation.pptx` |
| `webapp/app.py:874` | `GET /api/benchmark/all` | `get_benchmark_cases_endpoint` | Returns all `150` benchmark + Indian Agentic claim records |
| `webapp/app.py:882` | `GET /api/benchmark/bills/{claim_id}` | `download_claim_billing_pdf` | Streams statement PDF from `database/benchmark_bills/` |
| `webapp/app.py:899` | `GET /api/benchmark/bills/{claim_id}/verify` | `verify_claim_billing_pdf` | Runs `DocumentVerifier.verify_claim_against_document` |
| `webapp/app.py:919` | `GET /api/claims/{claim_id}/dossier` | `download_claim_dossier_pdf_endpoint` | Compiles & serves ReportLab forensic PDF dossier |
| `webapp/app.py:941` | `POST /api/bills/parse-upload` | `parse_uploaded_statement_pdf` | Extracts claim fields from uploaded user PDF statement |
| `webapp/app.py:975` | `GET /api/batch/sample-portfolio` | `get_sample_portfolio_endpoint` | Supplies multi-claim JSON batch portfolio preset |
| `webapp/app.py:1007` | `POST /api/batch/evaluate` | `evaluate_batch_endpoint` | Scores batch JSON claims for SIU queue triage |
| `webapp/app.py:1157` | `POST /api/batch/upload-evaluate` | `batch_upload_evaluate_endpoint` | Scores uploaded CSV/Excel claim files in bulk |
| `webapp/app.py:1188` | `POST /api/decision/custom` | `custom_decision_call` | Authenticated custom LLM provider/model decision query with deterministic rule fallback |
| `webapp/app.py:1272` | `POST /api/evaluate` | `evaluate_claim_endpoint` | End-to-end 6-model + DL/Agentic synthesis + XAI + 4-stage LLM adjudication + DB log |
| `src/auth_and_chat.py:170` | `POST /api/auth/register` | `api_register` | Creates PBKDF2-HMAC-SHA256 user account + session token |
| `src/auth_and_chat.py:189` | `POST /api/auth/login` | `api_login` | Authenticates user credentials and issues session cookie/token |
| `src/auth_and_chat.py:205` | `POST /api/auth/demo` | `api_demo_login` | Signs into the built-in non-persistent reviewer demo session |
| `src/auth_and_chat.py:222` | `POST /api/auth/logout` | `api_logout` | Invalidates session token in SQLite |
| `src/auth_and_chat.py:232` | `GET /api/auth/me` | `api_me` | Returns authenticated session profile |
| `src/auth_and_chat.py:241` | `GET /api/claims/my-history` | `api_my_history` | Returns claim evaluations scoped to logged-in user |
| `src/auth_and_chat.py:269` | `GET /api/benchmark/indian` | `api_indian_benchmark` | Returns 50-case Indian Agentic benchmark metrics & rows |
| `src/auth_and_chat.py:306` | `POST /api/chat` | `api_talk_with_all_models` | "Talk with All Models" multi-paradigm advisor + `user_chat_logs` persistence |

---

## 6. Automation, Verification & Legacy Scripts (`Approch-1/scripts/`)

| File | Size (B) | Lines | Symbols & Role |
|---|---:|---:|---|
| `run_full_pipeline.py` | 4,621 | 112 | `run_all`: master orchestrator running preprocessing, 6-model training, CV, calibration, permutation XAI, and cross-approach benchmark assembly (imports `build_cross_approach_benchmarks` cleanly via `scripts.train_all_models` path context). |
| `run_webapp.py` | 733 | 23 | `main`: Uvicorn launcher starting `webapp.app:app` on `WEBAPP_HOST:WEBAPP_PORT` (`127.0.0.1:8001`). |
| `seed_database.py` | 8,528 | 195 | `seed_database`: seeds `100` synthetic CMS-1500 benchmark claims + `BILL_BENCH-<uuid>.pdf` PDFs into `claims_decision.db` and `database/benchmark_bills/`. |
| `stress_test_concurrency.py` | 10,061 | 252 | `send_claim_request`, `run_stress_test`: fires `20` concurrent requests (`10` workers) against `/api/evaluate`, verifies `sqlite_wal_integrity: true`, saves `evaluation/concurrency_stress_test_results.json`. |
| `test_live_server.py` | 4,945 | 104 | `test_endpoint`, `main`: HTTP smoke suite verifying health, samples, recent claims, benchmarks, and live inference on `:8001`. |
| `test_openrouter.py` | 1,478 | 41 | Standalone connectivity check validating `OPENROUTER_KEY_POOL` responses. |
| `test_webapp_comprehensive.py` | 7,285 | 152 | `run_tests`: FastAPI `TestClient` suite validating PDF parsing, bill verification, dossiers, batch evaluation, and `/api/evaluate`. |
| `generate_additional_visualizations.py` | 9,691 | 206 | `generate_income_vs_claim`, `generate_cluster_distribution`, `generate_radar_comparison`, `generate_correlation_matrix`, `generate_specialty_claim_type_heatmap`, `main`: produces supplementary publication charts. |
| `generate_paper_pdf.py` | 48,229 | 903 | `_draw_page_chrome`, `_build_styles`, `_eq`, `_ieee_table`, `_find_fig`, `_ieee_figure`, `build_ieee_paper_pdf`: compiles `paper/IEEE_RESEARCH_PAPER.pdf` using ReportLab two-column typography. |
| `generate_technical_report_pdf.py` | 24,589 | 464 | `TechnicalReportPDF`, `build_technical_report`: compiles `documentation/APPROACH_1_TECHNICAL_REPORT.pdf` via `fpdf2`. |
| `create_notebooks.py` | 2,424 | 42 | `generate_all_notebooks`: maintains `notebooks/0[1-7]_*.ipynb` in place with portable `APPROACH_ROOT` discovery, `threadpoolctl(limits=2)`, and `n_jobs=2` (execution is handled by `verify_notebooks.py`). |
| `cross_paradigm_validation.py` | 25,520 | 414 | Schema/boundary/metadata-invariance verifier and cohort evaluator across `heldout_675` (`40` fraud) and `balanced_100` for `13` outputs (`6` ML + `5` DL + `AgentK` + `DecisionRules`), writing `cross_paradigm_validation.json`, CSVs, and optional `--figures`. |
| `test_auth_and_chat.py` | 7,203 | 140 | FastAPI `TestClient` suite (`13` tests, `0` failures, `0` live provider requests) validating auth cookies (`Secure`/`HttpOnly`), field filtering, `my-history` (`401`/`422`), invalid `/api/chat` payload rejection, and sync routes. |
| `verify_notebooks.py` | 2,926 | 69 | Sequentially executes plain Python cells across `notebooks/0[1-7]_*.ipynb`, logs to `logs/notebook_execution.log`, and writes `evaluation/notebook_execution.json` (`passed == 7`). |
| `preprocess.py` | 4,444 | 98 | Standalone legacy script (retains `project/` relative path assumption; production imports use `src/preprocessor.py`). |
| `train_all_models.py` | — | — | Canonical six-model training entrypoint (`src.config` path resolution, zero import side effects, bounded BLAS threads) fitting LogisticRegression, RandomForest, XGBoost, SVM, GradientBoosting, and DenseMLP. |
| `comparison_plots.py` | 1,680 | 36 | `generate_comparison_plots`: generates `model_comparison_{f1,roc,prauc}.png` for all 6 canonical models from `EVALUATION_DIR/model_results.csv` without import side effects. |
| `eda_plots.py` | 3,761 | 109 | Standalone legacy 10-figure EDA generator (`project/` path convention). |
| `error_analysis.py` | 2,520 | 53 | `run_error_analysis`: evaluates all 6 `.joblib` models on `PROCESSED_DATA_DIR/X_test.npy` (`0.50` fixed threshold) using `src.config` without selecting thresholds on test labels. |
| `README.md` | 3,718 | 31 | Script execution guide & legacy path note. |

---

## 7. Data Artifacts (`Approch-1/data/` — 18 Files)

| File | Size (B) | Lines | Format & Purpose |
|---|---:|---:|---|
| `data/README.md` | 1,201 | 22 | Top-level data governance & split summary (`3,150` / `675` / `675`). |
| `data/raw/Health Insurance Fraud Claims.xlsx` | 886,099 | - | Immutable 4,500-row Excel source dataset (`270` Fraud `6.0%`, `4,230` Legitimate `94.0%`, 19 raw columns). |
| `data/raw/README.md` | 832 | 10 | Documents source dataset provenance & integrity checks. |
| `data/processed/README.md` | 1,209 | 16 | Documents processed 29-feature splits and shared contract with `Approch-2-DL`. |
| `data/processed/feature_names.txt` | 703 | 29 | Canonical ordered 29 feature names: `ClaimAmount`, `PatientAge`, `PatientIncome`, `ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`, `Cluster`, `PatientGender_{F,M}`, `ProviderSpecialty_{Cardiology,General Practice,Neurology,Orthopedics,Pediatrics}`, `PatientMaritalStatus_{Divorced,Married,Single,Widowed}`, `PatientEmploymentStatus_{Employed,Retired,Student,Unemployed}`, `ClaimType_{Emergency,Inpatient,Outpatient,Routine}`, `ClaimSubmissionMethod_{Online,Paper,Phone}`. |
| `data/processed/preprocessor.joblib` | 4,297 | - | Fitted `ColumnTransformer` (`StandardScaler` + deterministic `OneHotEncoder`) fit strictly on `X_train`. |
| `data/processed/X_train.csv` / `X_train.npy` | 250,491 / 730,928 | 3,151 / - | `(3150, 29)` training feature matrix (header + 3,150 rows). |
| `data/processed/X_val.csv` / `X_val.npy` | 53,928 / 156,728 | 676 / - | `(675, 29)` validation feature matrix. |
| `data/processed/X_test.csv` / `X_test.npy` | 53,930 / 156,728 | 676 / - | `(675, 29)` held-out test feature matrix. |
| `data/processed/y_train.csv` / `y_train.npy` | 9,458 / 25,328 | 3,151 / - | Stratified training binary labels (`189` fraud). |
| `data/processed/y_val.csv` / `y_val.npy` | 2,033 / 5,528 | 676 / - | Stratified validation binary labels (`41` fraud). |
| `data/processed/y_test.csv` / `y_test.npy` | 2,033 / 5,528 | 676 / - | Stratified held-out test binary labels (`40` fraud). |

---

## 8. Serialized Models (`Approch-1/models/` — 7 Files)

| File | Size (B) | Research & Runtime Role |
|---|---:|---|
| `LogisticRegression.joblib` | 1,103 | Fast linear baseline (`predict_100_seconds: 0.0003`, `balanced` weights). |
| `RandomForest.joblib` | 3,465,961 | High-variance bagged ensemble (`3.47` MB); Test F1 `0.9873`, PR-AUC `0.9994`. |
| `XGBoost.joblib` | 85,788 | Best Test F1 (`0.9877`) gradient-boosted trees; Test ROC-AUC `1.0000`, PR-AUC `1.0000`. |
| `SVM.joblib` | 96,459 | RBF support vector classifier with Platt scaling (`0.9955` Test ROC-AUC). |
| `GradientBoosting.joblib` | 72,352 | Validation-selected champion (`Val_F1=1.0000`, recorded in `best_model.txt`). |
| `DenseMLP.joblib` | 164,650 | Scikit-learn tabular `MLPClassifier` comparator (`5`-fold CV F1 `0.9018`). |
| `models/README.md` | 1,342 | Model inventory & checksum/loading reference (`27` lines). |

---

## 9. Database, Forensic Dossiers & 150 Bills (`Approch-1/database/`)

| Path | Size / Count | Contents & Role |
|---|---|---|
| `database/claims_decision.db` | 1,093,632 B | SQLite WAL database storing `users` (with PBKDF2-HMAC-SHA256 `password_hash`, `role`, `session_token`), `claims` (original presets, `100` `BILL_BENCH-*` records `is_mock_sample=1`, `50` Indian `IND-AG-*` records `is_mock_sample=2`, live submissions), `evaluations`, `adjudication_audits`, and `user_chat_logs`. Size increments with portal traffic. |
| `database/README.md` | 2,632 B (64 lines) | Schema ER overview, WAL concurrency notes, and auth tables guide. |
| `database/dossiers/DOSSIER_BENCH-ae8c5dbc-5760-420f-9ebf-0a1de17526e3.pdf` | 4,934 B | Generated sample forensic claim adjudication dossier PDF. |
| `database/dossiers/README.md` | 736 B (8 lines) | Documents dossier output directory. |
| `database/benchmark_bills/README.md` | 1,225 B (8 lines) | Documents the 150 synthetic PDF statements (`100` `BILL_BENCH-<uuid>.pdf` from `seed_database.py` + `50` `BILL_IND-AG-<LEGIT|FRAUD>-*.pdf` from `indian_agentic_seeder.py`). |
| `database/benchmark_bills/*.pdf` | 150 files | `100` `BILL_BENCH-<uuid>.pdf` US/CMS-1500 style statements + `50` `BILL_IND-AG-*.pdf` Indian clinical hospital statements served via `/api/benchmark/bills/{claim_id}`. |

---

## 10. Notebooks & Logs (`Approch-1/notebooks/` & `Approch-1/logs/`)

### Notebooks (`Approch-1/notebooks/` — 13 Files)

| File | Size (B) | Lines | Focus |
|---|---:|---:|---|
| `01_LogisticRegression.ipynb` | 9,791 | 224 | Linear L2 baseline, coefficients, and odds-ratio walkthrough |
| `02_RandomForest.ipynb` | 9,768 | 225 | OOB error analysis, tree depth inspection, Gini importances |
| `03_XGBoost.ipynb` | 10,079 | 231 | `scale_pos_weight` tuning, gain importances, threshold tuning |
| `04_SupportVectorMachine.ipynb` | 9,836 | 225 | RBF kernel margin inspection and support-vector count analysis |
| `05_HistGradientBoosting.ipynb` | 9,915 | 226 | Histogram gradient boosting training & validation selection |
| `06_Tabular_Deep_Learning_MLP.ipynb` | 10,180 | 230 | Scikit-learn `MLPClassifier` (`DenseMLP`) convergence & sensitivity |
| `07_Master_Benchmark_and_XAI.ipynb` | 3,956 | 100 | Cross-model PR/ROC comparison and permutation importance |
| `GradientBoosting.ipynb` | 3,007 | 95 | Compact standalone GradientBoosting experiment template |
| `LogisticRegression.ipynb` | 3,022 | 95 | Compact standalone LogisticRegression experiment template |
| `RandomForest.ipynb` | 3,016 | 95 | Compact standalone RandomForest experiment template |
| `SVM.ipynb` | 3,008 | 95 | Compact standalone SVM experiment template |
| `XGBoost.ipynb` | 2,998 | 95 | Compact standalone XGBoost experiment template |
| `notebooks/README.md` | 1,617 | 24 | Notebook execution guide (`Approch-1/notebooks/`) |

### Execution Logs (`Approch-1/logs/` — 7 Files)

| File | Size (B) | Lines | Role & Observed Content |
|---|---:|---:|---|
| `claims_adjudication.log` | 212,531 | 1,319 | 4-stage LLM adjudication cascade telemetry & Indian Agentic cohort trace logs. |
| `pipeline.log` | 96,171 | 576 | Full training, CV, calibration, and benchmark execution logs. |
| `pipeline_run_20260913-032235.log` | 14,677 | 165 | Archival baseline run (`2026-09-13`). |
| `pipeline_run_20260913-044429.log` | 14,140 | 162 | Archival verified training run matching `training_metrics.json`. |
| `training_metrics.json` | 3,946 | 125 | Authoritative fit timings & test metrics (`4.12` s wall clock, Python `3.11.2`, scikit-learn `1.9.1`, split `3150/675/675`, `n_features=29`, `best_model_by_val_f1="GradientBoosting"`). |
| `webapp.log` | 92,449 | 544 | Live FastAPI request, auth/chat, bill verification, and SQLite write traces. |
| `logs/README.md` | 936 | 15 | Log rotation and audit interpretation guide. |

---

## 11. Evaluation Metrics & Plots (`Approch-1/evaluation/` — 54 Files)

### Structured Evaluation Artifacts (`11` Non-PNG Files across `evaluation/` & `eda_plots/`)

| File | Size (B) | Lines | Observed Benchmark / Schema Facts |
|---|---:|---:|---|
| `best_model.txt` | 16 | 1 | Contains `GradientBoosting` (`Val_F1=1.0000`). |
| `model_results.csv` / `model_results.json` | 1,056 / 1,979 | 6 / 77 | 5 classical estimators across val/test (`XGBoost` Test F1 `0.9877`, ROC-AUC `1.0000`, PR-AUC `1.0000`). |
| `benchmark_comparison.json` | 7,547 | 255 | Unified benchmark JSON combining `classical_ml` (6 models incl. `DenseMLP`), `deep_learning_baseline` (5 Approach 2 PyTorch models), `intake_ablation_without_cluster` (4 non-`Cluster` ablations), and `agentic_decision_model`. |
| `indian_agentic_benchmark.json` | 23,165 | 626 | 50 disjoint Indian real-data cohort evaluation (`TP=25, FP=0, TN=25, FN=0`, `1.0` accuracy/precision/recall/F1, `mean_agentic_latency_ms=0.107`, verdicts: `APPROVED=21`, `FLAGGED_FOR_INVESTIGATION=6`, `ESCALATED_TO_SIU=23`). |
| `concurrency_stress_test_results.json` | 547 | 25 | `20` requests (`concurrency_level=10`), `100.0%` success rate, `p50=4376.31 ms`, `p95=10510.82 ms`, `sqlite_wal_integrity: true`, `failures: []`. |
| `cross_validation_results.json` | 2,678 | 98 | 5-fold stratified CV means/stds across all 6 models (incl. Brier scores: `GradientBoosting 0.000427`, `XGBoost 0.000779`, `RandomForest 0.005001`). |
| `result_analysis.md` / `result_analysis.txt` | 1,574 / 708 | 21 / 13 | Held-out test confusion matrices (`LogisticRegression FP=24 FN=0`, `RandomForest FP=0 FN=1`, `XGBoost FP=1 FN=0`, `SVM FP=13 FN=2`, `GradientBoosting FP=0 FN=1`) + `Cluster` signal caveat. |
| `evaluation/README.md` | 3,276 | 30 | Index of metric outputs and plotting guides. |
| `evaluation/eda_plots/README.md` | 1,632 | 20 | Index of the 10 exploratory data analysis plots. |

### Evaluation & EDA Visualization Figures (`43` PNGs)

- **Confusion Matrices (`6`):** `cm_DenseMLP.png`, `cm_GradientBoosting.png`, `cm_LogisticRegression.png`, `cm_RandomForest.png`, `cm_SVM.png`, `cm_XGBoost.png`
- **Precision-Recall Curves (`6`):** `pr_DenseMLP.png`, `pr_GradientBoosting.png`, `pr_LogisticRegression.png`, `pr_RandomForest.png`, `pr_SVM.png`, `pr_XGBoost.png`
- **ROC Curves (`6`):** `roc_DenseMLP.png`, `roc_GradientBoosting.png`, `roc_LogisticRegression.png`, `roc_RandomForest.png`, `roc_SVM.png`, `roc_XGBoost.png`
- **Feature Importances (`4`):** `feature_importance_DenseMLP.png`, `feature_importance_GradientBoosting.png`, `feature_importance_RandomForest.png`, `feature_importance_XGBoost.png`
- **Comparative & Calibration Plots (`11`):** `calibration_curves.png`, `cluster_fraud_distribution.png`, `correlation_matrix_heatmap.png`, `error_analysis_fp_fn.png`, `four_paradigm_radar_comparison.png`, `income_vs_claim_amount_scatter.png`, `latency_vs_performance.png`, `model_comparison_f1.png`, `model_comparison_prauc.png`, `model_comparison_roc.png`, `specialty_vs_claim_type_fraud_heatmap.png`
- **Exploratory Plots in `evaluation/eda_plots/` (`10`):** `age_distribution.png`, `claimstatus_target.png`, `claim_amount_by_target.png`, `claim_type_counts.png`, `cluster_target.png`, `correlation_heatmap.png`, `income_vs_amount.png`, `monthly_fraud_trend.png`, `specialty_target.png`, `target_distribution.png`

---

## 12. Research Paper & Publication Figures (`Approch-1/paper/` — 26 Files)

| File | Size (B) | Lines | Role |
|---|---:|---:|---|
| `generate_paper_figures.py` | 5,978 | 131 | `build_paper_figures`: generates publication-DPI matplotlib figures inside `paper/figures/`. |
| `ieee_paper.tex` | 24,835 | 331 | Full two-column IEEEtran LaTeX manuscript detailing leakage prevention, 6-model classical suite, intake ablation, and neuro-symbolic LLM adjudication. |
| `IEEE_RESEARCH_PAPER.md` | 31,744 | 341 | Clean Markdown edition of the IEEE manuscript for online/repository reading. |
| `IEEE_RESEARCH_PAPER.pdf` | 3,665,481 | - | Compiled multi-page IEEE research paper PDF served by `/api/paper/pdf`. |
| `references.bib` | 5,448 | 178 | BibTeX citations for XGBoost, LightGBM/GBM, SHAP/permutation interpretability, tabular deep learning, and healthcare fraud literature. |
| `paper/README.md` | 1,714 | 16 | Manuscript build & figure guide. |
| `paper/figures/README.md` | 1,534 | 17 | Index of all `19` publication figures. |
| `paper/figures/*.png` (`19` PNGs) | - | - | `billing_amount_distribution.png`, `calibration_curves.png`, `cluster_fraud_distribution.png`, `correlation_matrix_heatmap.png`, `error_analysis_fp_fn.png`, `feature_importance_DenseMLP.png`, `feature_importance_GradientBoosting.png`, `feature_importance_RandomForest.png`, `feature_importance_XGBoost.png`, `four_paradigm_radar_comparison.png`, `income_vs_claim_amount_scatter.png`, `latency_vs_performance.png`, `model_comparison_f1.png`, `model_comparison_prauc.png`, `model_comparison_roc.png`, `multi_model_pr.png`, `multi_model_roc.png`, `specialty_vs_claim_type_fraud_heatmap.png`, `system_architecture.png`. |

---

## 13. Maintained Chapters (`Approch-1/documentation/`) & Legacy HTML Portals (`Approch-1/docs/`)

### Maintained Monograph (`Approch-1/documentation/` — 11 Files)

| File | Size (B) | Lines | Role |
|---|---:|---:|---|
| `01_project_overview.md` | 4,676 | 88 | Problem formulation, repository structure, and design objectives |
| `02_dataset_analysis.md` | 4,839 | 89 | Schema audit, `ClaimStatus` leakage exclusion, and 29-feature contract |
| `03_eda.md` | 3,244 | 49 | Distributional statistics, class imbalance (`6.0%`), and EDA chart commentary |
| `04_methodology.md` | 4,751 | 65 | 6 estimators, `DenseMLP` comparator, `5`-fold CV, and evaluation protocol |
| `05_results.md` | 5,346 | 78 | Complete validation/test benchmarks, error counts, and `Cluster` provenance caveat |
| `06_setup_and_usage.md` | 7,344 | 133 | Environment installation, legacy junction guidance, and CLI inference recipes |
| `07_learning_notes.md` | 4,928 | 51 | Research limitations, temporal split recommendations, and boundary contracts |
| `08_decision_model_and_xai.md` | 8,935 | 202 | 4-stage LLM clinical cascade (`OpenRouter -> Groq -> Fireworks -> Heuristic`), permutation XAI, SQLite WAL + PBKDF2 ER diagram, and `:8001` (`27` routes, `150` bills) architecture |
| `APPROACH_1_TECHNICAL_REPORT.pdf` | 584,272 | - | Compiled `fpdf2` technical report PDF served by `/api/report/pdf` |
| `RESEARCH_PROGRESS_AND_SUBMISSION_REPORT.md` | 20,330 | 257 | Milestone log, 4-paradigm comparison, and submission inventory |
| `documentation/README.md` | 4,169 | 41 | Reading guide and provenance notes for `documentation/` |
| [`VIVA_VOCE_PREPARATION_GUIDE.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/Approch-1/documentation/VIVA_VOCE_PREPARATION_GUIDE.md) | 10,260 | 186 | Evidence-grounded viva Q&A guide written by `submission/scripts/build_documents.py` (`viva_material()`) |
| [`PROJECT_LOGBOOK.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/Approch-1/documentation/PROJECT_LOGBOOK.md) | 1,938 | 29 | Proposed September–November milestone schedule & student responsibility table (actual hours/signatures left blank) |

### Historical Portals, Legacy Stubs & Diagrams (`Approch-1/docs/` — 18 Files)

| File | Size (B) | Lines | Role |
|---|---:|---:|---|
| `docs/01_project_overview.md` through `docs/07_detailed_learning_notes.md` | 534–700 | 11 each | Legacy 11-line redirect stubs linking readers to maintained files in `../documentation/`. Named individually: `01_project_overview.md`, `02_dataset_analysis.md`, `03_eda.md`, `04_methodology.md`, `05_results.md`, `06_website_usage.md`, `07_detailed_learning_notes.md`. |
| `docs/full_documentation.html` | 22,689 | 267 | Historical October 2026 static HTML report preserved with a yellow `<aside role="note">` banner directing readers to `../documentation/README.md`. |
| `docs/README.md` | 490 | 5 | Explains historical status of `docs/` and redirects to `../documentation/`. |
| `docs/archify/interactive.html` | 28,383 | 460 | Historical SVG interactive architecture explorer preserved with a yellow `<aside role="note">` banner pointing to `../../documentation/README.md`. |
| `docs/archify/README.md` | 464 | 5 | Explains historical status of `archify/interactive.html`. |
| `docs/images/architecture_approach1.png`, `architecture_data_flow.png`, `architecture_deployment.png`, `architecture_unified.png`, `explainable_reasoning_layer.png` + `images/README.md` | 746 KB–1.46 MB | - / 11 | Five high-resolution system architecture illustrations + `images/README.md` index (`848` B). |

**Evidence:** `Approch-1/webapp/app.py`, `Approch-1/src/auth_and_chat.py`, `Approch-1/scripts/preprocess.py`, `Approch-1/scripts/train_all_models.py`, `Approch-1/evaluation/model_results.csv`, `Approch-1/documentation/README.md`.
