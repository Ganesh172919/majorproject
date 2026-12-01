# Approach 1: Classical Machine Learning & Clinical Decision Adjudication

> **Paradigm:** Cost-Sensitive Tabular Machine Learning, Explainable AI (XAI), Clinical Document Verification, and Multi-Provider LLM Adjudication  
> **Lead Developer:** J. Ganesh (Roll No. 23BDS024)  
> **Collaborators:** B. Varshith (23BDS011), M. Jagadeshwar (23BDS033)  
> **Faculty Adviser:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`)  
> **Institution:** Indian Institute of Information Technology (IIIT) Dharwad  
> **Working Directory:** `Approch-1/`

---

## 1. Architectural Overview & System Modules

Approach 1 delivers an end-to-end clinical claims fraud detection and adjudication ecosystem. It is structured into six integrated pillars:

```mermaid
flowchart TD
    subgraph Data & Pipeline
        Raw["data/raw/Health Insurance Fraud Claims.xlsx"] --> Prep["src/preprocessor.py (29 Features)"]
        Prep --> Pipe["src/pipeline.py (5-Fold Stratified CV)"]
        Pipe --> Models["models/*.joblib (5 Classifiers)"]
    end

    subgraph Evaluation & Calibration
        Models --> Eval["src/evaluation.py"]
        Eval --> Calib["Cost-Sensitive Thresholds & Brier Calibration"]
        Models --> XAI["src/xai.py (Permutation Importance & Baseline Attribution)"]
    end

    subgraph Forensic Adjudication & DB
        Calib --> Decision["src/decision_model.py (OpenRouter -> Groq -> Google Gemini -> Fireworks -> Heuristics)"]
        XAI --> Decision
        Doc["src/document_verifier.py (OCR & Invoice Audit)"] --> Decision
        Decision --> Dossier["src/dossier_generator.py (Forensic PDF)"]
        Decision --> DB["database/claims_decision.db (SQLite)"]
    end

    subgraph Web Application
        Decision --> WebApp["webapp/app.py (FastAPI Adjudication Portal @ :8001)"]
    end
```

---

## 2. Directory & Subfolder Reference

### Core Source Code (`src/`)
- [`src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py): System configurations, directory constants, hyperparameter dictionaries, OpenRouter/Groq/Gemini/Fireworks API key pools (`OPENROUTER_FREE_MODELS`, `GEMINI_MODEL="gemini-3.5-flash-lite"`, `DECISION_REQUEST_TIMEOUT_SECONDS=25.0`), and logging settings.
- [`src/data_loader.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/data_loader.py): Ingestion utilities for Excel datasets, schema enforcement, and missing value checks.
- [`src/preprocessor.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/preprocessor.py): `ColumnTransformer` applying `StandardScaler` to continuous fields, `OneHotEncoder` to categorical fields, and date decomposition (`ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`), yielding the frozen 29-feature contract.
- [`src/pipeline.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/pipeline.py): 5-fold cross-validation, model training, threshold search, artifact serialization, and metrics export.
- [`src/evaluation.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/evaluation.py): Accuracy, precision, recall, F1, ROC-AUC, PR-AUC, Brier score, and confusion matrix generators.
- [`src/xai.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/xai.py): Explainability engine computing global permutation importance (`average_precision`) and normalized baseline-deviation directional feature attributions (`explain_single_claim()`).
- [`src/decision_model.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/decision_model.py) (`509` lines): Multi-provider resilient clinical adjudication engine (OpenRouter $\rightarrow$ Groq $\rightarrow$ Google Gemini `gemini-3.5-flash-lite` $\rightarrow$ Fireworks $\rightarrow$ Clinical Heuristic Decision Engine) enforcing JSON mode (`"response_format": {"type": "json_object"}`), `"max_tokens": 2400`, `25.0s`/`45.0s` timeout budgets, single malformed-JSON schema retry on `openrouter/free`, key rotation, 180s circuit breakers, and `VERDICTS` (`APPROVED`, `FLAGGED_FOR_INVESTIGATION`, `ESCALATED_TO_SIU`, `DENIED`).
- [`src/auth_and_chat.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/auth_and_chat.py): FastAPI `APIRouter` providing `hf_session` cookie authentication (`/api/auth/*`), authenticated user history (`/api/claims/my-history`), `/api/benchmark/indian`, and conversational multi-approach Q&A (`/api/chat` logged to `user_chat_logs`).
- [`src/indian_agentic_seeder.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/indian_agentic_seeder.py): Seeds `50` disjoint Indian clinical persona cases (`IND-AG-LEGIT/FRAUD-001..050`, `is_mock_sample=2`) into SQLite, renders `50` `BILL_IND-AG-*.pdf` statements, evaluates Approaches 1–4, and exports [`evaluation/indian_agentic_benchmark.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/indian_agentic_benchmark.json).
- [`src/document_verifier.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/document_verifier.py): Optical and structural verifier for hospital invoices, checking for altered amounts, code mismatches, and date discrepancies across `150` benchmark PDFs (`database/benchmark_bills/`).
- [`src/dossier_generator.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/dossier_generator.py): Forensic audit report compiler synthesizing predictions, XAI attributions, and clinical verdicts.
- [`src/billing_pdf_generator.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/billing_pdf_generator.py): Synthetic CMS-1500 clinical billing statement generator (`BILL_BENCH-*.pdf` and `BILL_IND-AG-*.pdf`).
- [`src/database.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/database.py): Relational schema (`users`, `claims`, `evaluations`, `adjudication_audits`), PBKDF2-HMAC-SHA256 authentication helpers (`120,000` iterations), and CRUD operations for `database/claims_decision.db` (`1,093,632` bytes baseline; `3,575,808` bytes active on disk `2026-11-11`).
- [`src/agentic_engine.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/agentic_engine.py) (`997` lines): Unified tool-using agentic AI and 28-feature Cluster-Free intake engine (`995` lines) integrating 5 classical ML + 3 PyTorch DL checkpoints, `K=5` historical claim similarity search across 4,500 claims, deterministic `run_fraud_rules`, a 7-tool orchestrator (`get_claim_details`, `run_ml_predictions`, `run_dl_predictions`, `run_fraud_rules`, `find_similar_claims`, `compare_models`, `get_explanations`), and documentation readers.
- [`src/logger.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/logger.py): Structured rotating logging framework.

### Classifier Models (`src/models/` & `models/`)
- [`src/models/base_model.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/base_model.py): Abstract base class `BaseFraudClassifier`, threshold optimization, and Brier score evaluation.
- [`src/models/random_forest.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/random_forest.py): 300-tree bagging ensemble with balanced class weights (`models/RandomForest.joblib`).
- [`src/models/xgboost_model.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/xgboost_model.py): Extreme Gradient Boosting classifier with `scale_pos_weight=15.67` (`models/XGBoost.joblib`).
- [`src/models/gradient_boosting.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/gradient_boosting.py): Histogram-based gradient boosting classifier (`models/GradientBoosting.joblib`).
- [`src/models/svm_model.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/svm_model.py): Support Vector Machine with Radial Basis Function kernel (`models/SVM.joblib`).
- [`src/models/logistic_regression.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/logistic_regression.py): L2-regularized logistic regression (`models/LogisticRegression.joblib`).
- [`src/models/deep_learning.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/deep_learning.py): Tabular `FraudDenseMLP` (`sklearn.neural_network.MLPClassifier`, 128-64-32 ReLU, saved as `models/DenseMLP.joblib`).

### Scripts & Workflows (`scripts/`)
- [`scripts/run_full_pipeline.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/run_full_pipeline.py): Executes complete pipeline training, cross-validation, and metrics generation.
- [`scripts/train_all_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/train_all_models.py): Fits and serializes all 6 models (5 classical + `DenseMLP`) to `models/`.
- [`scripts/run_webapp.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/run_webapp.py): Launcher for the Approach 1 adjudication web application.
- [`scripts/seed_database.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/seed_database.py): Populates `database/claims_decision.db` with historical claims and synthetic benchmarks.
- [`scripts/stress_test_concurrency.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/stress_test_concurrency.py): Concurrency load testing measuring latency percentiles under multithreaded requests.
- [`scripts/test_webapp_comprehensive.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/test_webapp_comprehensive.py): Comprehensive test suite for the FastAPI webapp.
- [`scripts/test_openrouter.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/test_openrouter.py) (`263` lines): Validates `DecisionResilienceTests` (`22` offline unit checks: free-slug lock, paid-slug block, `429` key rotation, timeout/cooldown fallback, `<think>` stripping, reasoning-only rejection, prompt label exclusion) plus `--live` OpenRouter JSON-mode checks -> [`evaluation/decision_provider_validation.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/decision_provider_validation.json).
- [`scripts/comparison_plots.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/comparison_plots.py), [`scripts/eda_plots.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/eda_plots.py), [`scripts/error_analysis.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/error_analysis.py), [`scripts/generate_additional_visualizations.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/generate_additional_visualizations.py): Visualization generators for paper figures.
- [`scripts/generate_paper_pdf.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/generate_paper_pdf.py) & [`scripts/generate_technical_report_pdf.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/generate_technical_report_pdf.py): Compiles the IEEE research paper and technical reports.
- [`scripts/cross_paradigm_validation.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/cross_paradigm_validation.py): Runs measured local validation (`414` lines) across learned models, Agent K, and deterministic decision rules over the balanced 100-case demonstration cohort and untouched 675-row test split.
- [`scripts/test_auth_and_chat.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/test_auth_and_chat.py): API-boundary `unittest` suite (`181` lines, `18` checks -> [`evaluation/auth_chat_validation.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/auth_chat_validation.json)) verifying `/api/auth/*` and `/api/chat` endpoints using isolated fixtures and temporary SQLite chat ledgers without mutating the submission database or consuming cloud quota.
- [`scripts/test_live_server.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/test_live_server.py) (`198` lines): Live HTTP endpoint probe (`--legacy`, `--live-llm`) against `:8001` portal verifying `40/40` checks (auth route gates, malformed input rejections, 2-row portfolio vectorization, grounded chat, live Groq/Gemini checks, and `12` clinical/fraud scenarios) -> [`evaluation/live_system_validation.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/live_system_validation.json).
- [`scripts/verify_notebooks.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/verify_notebooks.py): Executes ordinary Python cells in `notebooks/01..07_*.ipynb` (`69` lines) sequentially under `matplotlib` `Agg` without requiring a Jupyter installation.

### Web Application (`webapp/`)
- [`webapp/app.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/app.py): Dedicated interactive portal (`41` HTTP routes total: `33` in `app.py` + `8` in `src/auth_and_chat.py`) on port `8001`. (See [`webapp/README.md`](webapp/README.md)). *(Verified on disk 2026-11-11: `app.py` is `1,575` lines / `36` route decorators + `8` in `auth_and_chat.py` = `44` HTTP routes total; `templates/index.html` is `3,737` lines.)*
- [`webapp/templates/index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/templates/index.html): Interactive Jinja2 web interface (`3,490` lines, `253,825` bytes) with offline `/static/` CSS/JS/Chart.js/FontAwesome assets, session authentication, **150 Bills** inspector (`100` core + `50` in `extra_cohort/`), and **Talk with All Models** chat panel.

### Research Deliverables (`paper/`)
- [`paper/ieee_paper.tex`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/paper/ieee_paper.tex): Formal LaTeX manuscript in IEEE Transactions style.
- [`paper/IEEE_RESEARCH_PAPER.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/Approch-1/paper/IEEE_RESEARCH_PAPER.md): Complete Markdown research manuscript.
- [`paper/references.bib`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/paper/references.bib): BibTeX citations covering cost-sensitive learning and healthcare fraud literature.

---

## 3. Verified Benchmark Results (`evaluation/model_results.json`)

Evaluated on the held-out test split (675 samples, 40 fraud cases, 635 legitimate):

| Model | Accuracy | Precision | Recall | F1-Score | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|
| **RandomForest** | 99.85% | 100.00% | 97.50% | **98.73%** | 99.996% | **99.94%** |
| **XGBoost** | 99.85% | 97.56% | 100.00% | **98.77%** | 100.00% | **100.00%** |
| **GradientBoosting** | 99.85% | 97.56% | 100.00% | **98.77%** | 99.92% | **97.44%** |
| **SVM (RBF Kernel)** | 98.96% | 92.31% | 90.00% | **91.14%** | 99.55% | 92.52% |
| **DenseMLP (sklearn)** | 98.67% | 86.05% | 92.50% | **89.16%** | 99.59% | 95.17% |
| **LogisticRegression** | 96.44% | 62.50% | 100.00% | 76.92% | 99.50% | 91.86% |

---

## 4. How to Run Approach 1

### Retrain Models
```powershell
python Approch-1\scripts\train_all_models.py
```

### Launch Interactive Adjudication Portal (Port 8001)
```powershell
python Approch-1\scripts\run_webapp.py
```
Open `http://127.0.0.1:8001` in your browser.

**Evidence:** Verified against [`Approch-1/evaluation/model_results.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/model_results.json), [`Approch-1/src/config.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/config.py), [`Approch-1/src/agentic_engine.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/agentic_engine.py), [`Approch-1/scripts/cross_paradigm_validation.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/cross_paradigm_validation.py), [`Approch-1/scripts/test_auth_and_chat.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/test_auth_and_chat.py), [`Approch-1/scripts/verify_notebooks.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/verify_notebooks.py), [`Approch-1/webapp/app.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/app.py), and [`Approch-1/src/auth_and_chat.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/auth_and_chat.py).

---

## 5. Original October 2026 Baseline README (Preserved Intact)

> **Superseded / Extended (verified 2026-11-11):** The original October 2026 baseline document below is preserved verbatim without deletion. Since that snapshot, `DenseMLP` (sklearn), `src/agentic_engine.py`, `src/decision_model.py`, `src/auth_and_chat.py`, `src/indian_agentic_seeder.py`, and the unified interactive FastAPI portal [`Approch-1/webapp/app.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/app.py) (`:8001`) have all been added and verified as documented in Sections 1–4 above.

# Approach 1: Classical machine learning for insurance claim fraud detection

Updated: 20 October 2026.

Five classical classifiers use the supplied medical insurance claims workbook to distinguish `Fraud` from `Legitimate`. This folder contains the offline preprocessing/training workflow and saved evaluation artifacts.

**[Read the maintained documentation](documentation/README.md).**

## Documentation

- [Project overview and architecture](../documentation/modules/Approch-1/documentation/01_project_overview.md)
- [Dataset, preprocessing, and the 29-feature contract](../documentation/modules/Approch-1/documentation/02_dataset_analysis.md)
- [Exploratory data analysis](../documentation/modules/Approch-1/documentation/03_eda.md)
- [Training and evaluation methodology](../documentation/modules/Approch-1/documentation/04_methodology.md)
- [Saved results and error analysis](../documentation/modules/Approch-1/documentation/05_results.md)
- [Setup, reproduction, and local inference](../documentation/modules/Approch-1/documentation/06_setup_and_usage.md)
- [Limitations, learning notes, and next steps](../documentation/modules/Approch-1/documentation/07_learning_notes.md)

## Verified baseline

| Item | Saved or verified value |
|---|---|
| Workbook | `data/raw/Health Insurance Fraud Claims.xlsx` (matches the repository-root copy) |
| Raw data | 4,500 rows, 19 columns; 270 Fraud and 4,230 Legitimate |
| Split | Train 3,150 / validation 675 / test 675; stratified, seed 42 |
| Features | 13 inputs after date expansion; 29 transformed columns |
| Leakage exclusion | `ClaimStatus` is excluded from model inputs |
| Models | LogisticRegression, RandomForest, XGBoost, SVM, GradientBoosting |
| Validation-selected model | GradientBoosting, validation F1 = 1.0000 |
| Highest saved test F1 | XGBoost, F1 = 0.9877; 1 false positive and 0 false negatives |

Metrics come from [model_results.csv](evaluation/model_results.csv); selection comes from [best_model.txt](evaluation/best_model.txt). Test metrics describe 675 claims, including only 40 fraud cases. Scores have no independent calibration audit in this approach.

## Read the saved results

From the repository root in PowerShell:

```powershell
Get-Content '.\Approch-1\evaluation\best_model.txt'
Import-Csv '.\Approch-1\evaluation\model_results.csv' |
    Format-Table Model, Val_F1, Test_F1, Test_ROC_AUC, Test_PR_AUC
```

For training, first follow the [setup guide](../documentation/modules/Approch-1/documentation/06_setup_and_usage.md). The scripts still use legacy `project/` relative paths; the guide explains the required path mapping and which artifacts are overwritten. It also provides an inference example using the saved transformer and selected classical model without rebuilding artifacts.

## What is present

- Six scripts under `scripts/`, five fitted models under `models/`, and processed splits under `data/processed/`.
- Metrics, confusion matrices, ROC/PR curves, comparison figures, error counts, and ten EDA figures under `evaluation/`.
- Saved training metadata under `logs/` and five notebook templates under `notebooks/`.
- Maintained documentation under `documentation/`; older `docs/` entry points link to it.

The notebook templates contain placeholders and incomplete imports; use the training script as the reproduction entry point.

## Application status

`Approch-1/website/`, `Approch-1/outputs/`, and the PDF/PPT generation scripts mentioned in older material are absent from this checkout. No Approach 1 Flask service is available here. The shared [ML service](../ml-service/README.md) reuses this folder's fitted preprocessor but runs the Approach 2 MLP, rather than the classical models.

Other approaches live in `../Approch-2-DL/` and `../Approach-3-Agentic-AI/`. Architecture illustrations in `docs/images/` include design context; they do not establish that all services shown are operational.

## Project team

IIIT Dharwad, B.Tech (Data Science and AI). Faculty adviser: Prof. Ramesh Athe. Team: B Varshith (23BDS011), M Jagadeshwar (23BDS033), J Ganesh (23BDS024). Approach 1 owner recorded by the repository: Ganesh.

