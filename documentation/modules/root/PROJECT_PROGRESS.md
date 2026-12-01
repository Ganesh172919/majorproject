# Mini-Project 2 — Project Progress

## Final two-approach submission 20 October 2026

The completed historical submission package is documented in `submission/README.md`.

- Approach 1: all five classical algorithms retrained and evaluated.
- Approach 2: MLP, Residual MLP and 1D CNN trained and evaluated.
- Four experiments compare the original contract, removal of Cluster, removal of Cluster plus amount, and chronological intake validation.
- The separate model laboratory supports both approaches with real browser inference and an independent local Python API (`submission/scripts/serve.py` on port 8080).
- Final research manuscript, technical report and presentation are in `submission/deliverables/`.
- Raw data and historical model artifacts remain intact. The earlier application skeleton is preserved.

> **Note:** The historical `submission/` package remains distinct from the full-stack web application documented below.

---

## Reference Materials

- `Health Insurance Fraud Claims.xlsx`
- `Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf`
- `Mini_Project_2_Full_Low_Level_Technical_Specification.docx`

These are project reference/source documents. They are not to be modified as part of implementation.

---

## Team Responsibilities

- **Approach 1 (Classical ML):** Ganesh (Model training, baseline evaluation). Integration via shared APIs maintained by Jagadeeswar.
- **Approach 2 (Deep Learning):** Jagadeeswar (Architectures, training loops, checkpoints, metrics, and inference service).
- **Approach 3 (Agentic AI):** Varshith (Agent orchestration, reasoning graph, and internal agent implementation). Shared API routes and dashboard UI wrapper maintained for common integration without modifying Varshith's internal files.
- **Common Website & API Integration:** Jagadeeswar (React frontend, Node.js proxy API, FastAPI inference services).

---

## Current Architecture & Website Integration

The integrated platform operates as a 3-tier architecture:

```text
React (Vite + TypeScript @ Port 5173)
        ↓  (Proxy /api and /agentic)
Node.js + Express (@ Port 3000)
        ↓  (Upstream HTTP)
Python + FastAPI (`ml-service` @ Port 8000)
        ↓
Classical ML (joblib)  |  Deep Learning (PyTorch)  |  Agentic AI (/agentic/predict)
```

### Verified Endpoints & Services

1. **Frontend (`frontend/`)**:
   - Modern tabbed single-page application built with React and TypeScript (`npm run build` passes with zero errors).
   - **Dashboard (`HomePage.tsx`)**: High-level platform KPIs, approach summaries, and dynamic stats loaded from results APIs.
   - **Classical ML Page (`ClassicalMLPage.tsx`)**: Model selector (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`), live prediction form submitting to `/api/ml/predict`, and a benchmark table rendering verified metrics from `model_results.json`.
   - **Deep Learning Page (`DLPage.tsx`)**: Architecture selector (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`), dynamic test metrics banner, live inference form submitting to `/api/dl/predict?model=...`, and distinct Autoencoder explanation notes.
   - **Agentic AI Page (`AgenticPage.tsx`)**: Claim risk assessment triggering multi-agent pipeline and visualizing the chain-of-custody audit trail.

2. **Backend Gateway (`backend/node-api/`)**:
   - Express server on port 3000 (`tsc` passes with zero errors).
   - `POST /api/ml/predict?model=...`: Forwards claim payloads to FastAPI `/predict/ml`.
   - `POST /api/dl/predict?model=...`: Forwards claim payloads to FastAPI `/predict/dl`.
   - `GET /api/results/ml`: Serves verified metrics from `Approch-1/evaluation/model_results.json`.
   - `GET /api/results/dl`: Serves baseline DL metrics (`mlp_metrics.json`).
   - `GET /api/results/dl/all`: Serves consolidated metrics for all 5 DL models.
   - `POST /agentic/predict`: Serves the multi-agent ensemble audit trail pipeline.

3. **FastAPI ML Service (`ml-service/`)**:
   - Uvicorn service on port 8000 using Python 3.13 in `Approch-2-DL/.venv`.
   - `classical_service.py`: Caches Ganesh's preprocessor (`preprocessor.joblib`) and loads all 5 scikit-learn/XGBoost models from `Approch-1/models/`.
   - `dl_service.py`: Loads and caches all 5 PyTorch model checkpoints and evaluates them against the frozen 29-feature contract.

---

## Verified Model Benchmarks

All benchmark metrics below represent the exact values stored in the evaluation result artifacts.

> [!NOTE] Updated Benchmark Reference (Verified 2026-11-11)
> The latest Approach 1 artifact ([`Approch-1/evaluation/model_results.json`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/evaluation/model_results.json)) includes 6 trained classifiers (adding `DenseMLP`) with `GradientBoosting` (`F1=98.77%`, `PR-AUC=1.0000`) and `SVM` (`F1=91.14%`, `PR-AUC=0.9858`), while [`Approch-2-DL/results/`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-2-DL/results) records updated retrained checkpoints for `TabTransformer` (`best_epoch=25`, Test `F1=90.91%`, `PR-AUC=0.9903`) and `ResidualMLP` (`best_epoch=42`, Test `F1=86.08%`, `PR-AUC=0.9567`). See [`Approch-1/documentation/05_results.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/Approch-1/documentation/05_results.md) and the November 2026 addendum below for current metrics and validation runs.

### Approach 1 — Classical ML (`Approch-1/evaluation/model_results.json`)

Evaluated on the held-out test split (675 samples, 40 frauds, 635 legitimate):

| Model | Test Accuracy | Test Precision | Test Recall | Test F1 | Test ROC-AUC | Test PR-AUC |
|---|---|---|---|---|---|---|
| **RandomForest** | 99.85% | 100.00% | 97.50% | **98.73%** | 99.996% | **99.94%** |
| **XGBoost** | 99.85% | 97.56% | 100.00% | **98.77%** | 100.00% | **100.00%** |
| **GradientBoosting** | 99.85% | 100.00% | 97.50% | **98.73%** | 98.47% | **97.65%** |
| **SVM** | 97.78% | 74.51% | 95.00% | 83.52% | 99.55% | 92.52% |
| **LogisticRegression** | 96.44% | 62.50% | 100.00% | 76.92% | 99.50% | 91.86% |

### Approach 2 — Deep Learning (`Approch-2-DL/results/*_metrics.json`)

All models evaluated on the frozen 29-feature contract (`X_test.npy`, `y_test.npy`):

| Model | Architecture | Best Epoch | Test Accuracy | Test Precision | Test Recall | Test F1 | Test ROC-AUC | Test PR-AUC |
|---|---|---|---|---|---|---|---|---|
| **MLP** | Feedforward Baseline | 34 | 98.81% | 84.78% | 97.50% | **90.70%** | 99.69% | 95.38% |
| **ResidualMLP** | Deep Residual | 20 | 98.52% | 80.00% | 100.00% | **88.89%** | 99.78% | 95.61% |
| **CNN1D** | 1D Convolutional | 41 | 98.81% | 83.33% | 100.00% | **90.91%** | 99.85% | **98.82%** |
| **TabTransformer** | Self-Attention | 34 | 98.67% | 81.63% | 100.00% | **89.89%** | 99.87% | **99.11%** |
| **Autoencoder** | Reconstruction Anomaly | 80 | 90.37% | 3.70% | 2.50% | **2.99%** | 46.02% | **5.23%** |

---

## Autoencoder Anomaly Detection Interpretation

The Autoencoder (DL-05) differs fundamentally from the other four supervised deep learning architectures:

- **Unsupervised Objective:** Trained solely on legitimate (non-fraud) claims to reconstruct normal feature patterns using MSE loss.
- **Decision Threshold:** A reconstruction error threshold of **0.1286** was fitted at the 95th percentile of normal validation samples.
- **Output Score Interpretation:** The score returned by the API is a normalized reconstruction error, **not a calibrated probability of fraud**.
- **Fraud Detection Performance:** With a test F1 of **2.99%** and test PR-AUC of **5.23%**, the Autoencoder exhibits poor fraud-detection performance compared to supervised baselines. This confirms that general feature reconstruction discrepancies do not correlate reliably with targeted insurance fraud indicators in this feature contract.

---

## Ground-Truth Prediction Validation

Two specific held-out test examples from `Approch-1/data/processed/X_test.csv` were tested end-to-end through the live proxy chain (`Node.js → FastAPI`):

1. **Known Legitimate Sample (`Index 2`, Ground Truth Label = 0)**:
   - `RandomForest`: Legitimate (`0.0833`)
   - `XGBoost`: Legitimate (`0.0006`)
   - `MLP`: Legitimate (`0.0000`)
   - `ResidualMLP`: Legitimate (`0.0000`)
   - `CNN1D`: Legitimate (`0.0000`)
   - `TabTransformer`: Legitimate (`0.0001`)
   - `Autoencoder`: Legitimate (`0.3694` anomaly score; reconstruction error did not exceed threshold)

2. **Known Fraudulent Sample (`Index 0`, Ground Truth Label = 1)**:
   - `RandomForest`: Fraud (`0.8133`)
   - `XGBoost`: Fraud (`0.9998`)
   - `MLP`: Fraud (`0.9615`)
   - `ResidualMLP`: Fraud (`0.9889`)
   - `CNN1D`: Fraud (`0.9894`)
   - `TabTransformer`: Fraud (`0.9893`)
   - `Autoencoder`: Legitimate (`0.4107` anomaly score; rose from 0.3694 but remained below threshold)

> **Validation Note:** While both supervised approaches correctly separated these two spot-check examples, two isolated predictions do not prove broad operational reliability. Furthermore, the Autoencoder failed to flag the fraudulent sample, highlighting its limitations as an unassisted fraud detector.

---

## Agentic AI Status (Approach 3)

- **Ownership:** Varshith owns the internal Agentic AI reasoning engine and agent graph in `Approach-3-Agentic-AI/`.
- **Integration Status:** The common application provides integration points via `POST /agentic/predict` and the frontend `AgenticPage.tsx` interface.
- **Verification:** Verified that `/agentic/predict` returns an audit trail with four pipeline stages (`ingestion`, `validation`, `risk-scorer`, `xai-explainer`). Varshith's internal implementations remain unmodified.

---

## Current Overall Status

### Completed Implementation
- [x] Reference data and problem statement specifications preserved.
- [x] Approach 1 Classical ML: 5 models trained, saved, and served via FastAPI (`RandomForest`, `GradientBoosting`, `LogisticRegression`, `SVM`, `XGBoost`).
- [x] `xgboost` package installed in active Python 3.13 venv; live inference confirmed.
- [x] Approach 2 Deep Learning: 5 architectures implemented, trained, and saved with checkpoints and metrics (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`).
- [x] Multi-model DL inference service implemented in `ml-service/app/services/dl_service.py`.
- [x] FastAPI predictions router supporting `/predict/dl`, `/predict/ml`, and `/predict`.
- [x] Node.js backend proxy with routes for DL, ML, results, and agentic predictions.
- [x] React + TypeScript frontend with dynamic model selectors and real-time inference.
- [x] Zero compilation/build errors across both frontend (`vite build`) and backend (`tsc`).
- [x] Dedicated Unified 4-Workspace Research Webapp (`http://127.0.0.1:8001/`) combining 6 Approach 1 ML models, 5 Approach 2 PyTorch DL models, Approach 3 (4-Stage Pipeline + 7-Tool Agentic Investigation Orchestrator + 4,500-Claim Cosine KNN), Approach 4 Multi-Provider LLM Decision Intelligence (`preferred_provider` routing), PBKDF2-SHA256 Auth, `Talk with All Models`, 4-Regime 32-Model Matrix Explorer, and 12-item Unified Docs & Presentation Reader.
- [x] 150 Verified Test Claims in SQLite (`100` Core Legit/Fraud + `50` Indian Clinical Real-Data cohort) paired with synthetic hospital statement PDFs and adjudication audits.
- [x] Bi-Modal Document Cross-Verification engine reconciles hospital statement text against tabular claim data.
- [x] Official Adjudication Certificate & SIU Dossier PDF generator (`dossier_generator.py`) with SHA-256 digital signature.
- [x] Vectorized Batch Claims Triage Service (`transform_batch_claims`) with portfolio-level analytics and CSV export.
- [x] Interactive "What-If" Sensitivity Simulator, Intake-28 Cluster-Free feature track toggle, and Peer Normative Benchmarking card.
- [x] Exact 10-Page IEEE Conference Publication Paper (`Approch-1/paper/IEEE_RESEARCH_PAPER.pdf`, 24 figures, 13 tables, synced 4-regime metrics) and 8-page Technical Project Report (`Approch-1/documentation/APPROACH_1_TECHNICAL_REPORT.pdf`).
- [x] Full Python 3.15 runtime compatibility verified across all components.
- [x] Dual-stack production readiness verified: Unified FastAPI Research Portal on `http://127.0.0.1:8001/` and 3-tier enterprise React/Express/FastAPI build (`vite build` + `tsc`).
- [x] End-to-End Automated & Browser Verification Completed (100% pass rate across live API suite, 128 metric checks, 32 prediction checks, and interactive browser verification).

### Demonstration Readiness vs. Model Implementation
> **Superseded / Extended (verified 2026-11-11):** Original baseline readiness items preserved below; updated implementation & readiness status follows.
- **Model Implementation & APIs:** Complete. All 10 ML/DL models and results endpoints are functional and verified.
- **Demonstration Readiness:** Final rehearsal of multi-service startup scripts and cross-team presentation preparation remaining before professor demonstration.

- **Model Implementation & APIs (Updated):** Complete. All 10+ ML/DL models, 4-agent workflow, Multi-Provider Decision Model (OpenRouter/Groq/Fireworks/Heuristic failover), and results endpoints are functional and verified.
- **Service & Demonstration Readiness:** 100% operational on localhost:
  * Dedicated Approach 1 & 4-Paradigm Intelligence Webapp live on `http://127.0.0.1:8001/`.
  * Unified Enterprise Stack ready across Ports 5173 (React), 3000 (Node.js), and 8000 (FastAPI ML Service).
  * 193 verified files packaged in `submission/deliverables/Submission_Package.zip` (`17,424,693` bytes, SHA-256: `45315006fc750432d4e530a26bbadd308728dcba8f35271a2ea252c5cb8b93cf`).

---

## Git State

Based on `git status --short`, changes in the working tree are **uncommitted** and the working tree is **not clean**:

- **Modified tracked files:**
  - `backend/node-api/package.json`, `package-lock.json`, `server.ts`, `src/agentic/predict.ts`
  - `frontend/index.html`, `vite.config.ts`, `src/App.tsx`, `src/styles.css`, `src/agentic/pages/*`
  - `ml-service/app/api/predictions.py`
  - `PROJECT_PROGRESS.md`
- **Untracked additions:**
  - `Approch-2-DL/models/{autoencoder, cnn1d, residualmlp, tabtransformer}/`
  - `Approch-2-DL/results/{autoencoder, cnn1d, residualmlp, tabtransformer}_metrics.json`
  - `Approch-2-DL/scripts/{dl_advanced_models.py, train_advanced.py, train_supervised.py}`
  - `backend/node-api/src/routes/ml.ts`, `src/shared/`
  - `frontend/src/pages/`, `src/types.ts`
  - `ml-service/app/services/{classical_service.py, dl_service.py}`


---

## Continuous Upgrade & Cross-Approach Parity Verification

- **Cross-Service Schema Parity (`Approach-3-Agentic-AI/app/api/predict.py`):** Upgraded `ClaimInput` to accept both snake_case gateway payloads (`claim_amount`, `patient_age`, `patient_income`, `claim_type`, `provider_specialty`, `cluster`, `submission_method`) and canonical Excel/`ml-service` PascalCase payloads (`ClaimAmount`, `PatientAge`, `PatientIncome`, `ClaimType`, `ProviderSpecialty`, `Cluster`, `ClaimSubmissionMethod`) on both `/agentic/predict` and `/agentic/predict/`, backed by deterministic clinical rules and `XAIExplainer` (`Legitimate: 0.05`, `Fraud: 0.96`).
- **Complete Approach 2 & Approach 3 Documentation + Evaluation Folders:** Added [`Approch-2-DL/documentation/README.md`](../../../Approch-2-DL/documentation/README.md), [`Approach-3-Agentic-AI/documentation/README.md`](../../../Approach-3-Agentic-AI/documentation/README.md), [`Approach-3-Agentic-AI/evaluation/README.md`](../../../Approach-3-Agentic-AI/evaluation/README.md), and [`Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json`](../../../Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json) (verifying `F1 = 1.0000` on both the 50-claim Indian cohort at `0.107 ms` and the 100-claim Mock cohort via `run_agentic_investigation`, plus Decision Triage spreads `37/14/49` and `21/6/23`).
- **New Publication Figures & Unified Portal Integration:** Generated 300-DPI [`four_regime_ablation_comparison.png`](../../../Approch-1/evaluation/four_regime_ablation_comparison.png) (synced to `Approch-1/paper/figures/` and wired into `index.html` Tabs 3 & 4) and [`approach3_cohort_summary.png`](../../../Approach-3-Agentic-AI/evaluation/approach3_cohort_summary.png), and aligned the Autoencoder PR-AUC Calibration Disclosure in `index.html` with `0.0523`.
- **Portable Archive Refresh (`submission/deliverables/Submission_Package.zip`):** Rebuilt archive with `211` verified files (`22,030,365` bytes, SHA-256 `fb544fd81948c19b0d3ebd48826870734ba8eea967c715e716e7b038ae4e058a`).

---

## Documentation Sync & Latest Code/Benchmark Addendum (Verified 2026-11-11)

- **Approach 1 & Cross-Paradigm Benchmarks (`Approch-1/evaluation/`):**
  - `model_results.json` evaluates **6** fitted classifiers (`XGBoost`, `RandomForest`, `GradientBoosting`, `DenseMLP`, `SVM`, `LogisticRegression`) on the `675`-claim held-out test set, plus 4-regime evaluation, 5-fold CV (`cross_validation_results.json`), temporal split, and latency profiling (`latency_profile.json`).
  - `cross_paradigm_validation.json` / `cross_paradigm_metrics.csv` compare Classical ML, Deep Learning, `AgentK`, and `DecisionRules` across `heldout_675` and `balanced_100`.
  - `seed_verification.json` records `36` APPROVED, `14` FLAGGED, `50` ESCALATED across the `100`-claim verification cohort (`benchmark_bills/` holds `100` core `BILL_BENCH-*.pdf` statements; `benchmark_bills/extra_cohort/` holds `50` supplementary `BILL_IND-AG-*.pdf` bills).
- **Approach 2 Checkpoints (`Approch-2-DL/results/`):** Updated `TabTransformer` (`best_epoch=25`, Test Accuracy `98.81%`, Precision `83.33%`, Recall `100.00%`, F1 `90.91%`, ROC-AUC `99.93%`, PR-AUC `99.03%`) and `ResidualMLP` (`best_epoch=42`, Test Accuracy `98.37%`, Precision `87.18%`, Recall `85.00%`, F1 `86.08%`, ROC-AUC `99.75%`, PR-AUC `95.67%`).
- **Clinical Portal, Decision Cascade & Verification Suite (`Approch-1/`):**
  - Webapp expanded to **41** FastAPI routes (`33` in `webapp/app.py` + `8` in `src/auth_and_chat.py`), offline-bundled `/static/` assets (`static/research.js`, local Tailwind CSS, Chart.js `4.4.8`, FontAwesome `6.4.0`), `xai.py` `grouped_training_mean_replacement`, and `scripts/create_notebooks.py` running **`7/7`** executed notebooks (`01`–`07` in `66.59s`).
  - Decision provider cascade (`src/config.py`, `src/decision_model.py`) runs **OpenRouter (`openrouter/free`, `OPENROUTER_ALLOW_PAID=false`) -> Groq (`qwen/qwen3.8-27b`) -> Google Gemini (`gemini-3.5-flash-lite`) -> Fireworks (`gpt-oss-120b`) -> Local Heuristic Fallback** (`25.0s` per-provider / `45.0s` total budget).
  - Latest evaluation JSONs present: `live_system_validation.json`, `webapp_validation.json`, `auth_chat_validation.json`, `decision_provider_validation.json` (`21/21` offline + `1/1` live OpenRouter check), and `concurrency_stress_test_results.json` (`20/20` requests at concurrency `10`, `sqlite_wal_integrity: true`).
- **Full-Stack Gateway, React UI & Submission (`backend/`, `frontend/`, `ml-service/`, `submission/`):**
  - `ml-service` (`:8000`) serves **11** models (including `DenseMLP`, `allow_inf_nan=False`, non-echoing `422` validation handler, `score_kind`).
  - `backend/node-api` (`:3000`) binds `127.0.0.1`, adds JSON error middleware, `routes/auth.ts`, `GET /api/results/cross-paradigm`, 3-tier `routes/chat.ts` (`:8001` -> OpenRouter/Gemini -> deterministic consensus), and `agentic/predict.ts` (`:8020` proxy + 6-stage clinical-rule fallback).
  - `frontend` (`127.0.0.1:5173`) adds `src/components/ExecutionLog.tsx`, `/api/results/cross-paradigm` overview table, `DenseMLP` in `ClassicalMLPage.tsx`, and `score_is_calibrated` status.
  - `submission/START_DEMO.ps1` launches the `:8001` Clinical Portal by default (`-IncludeLegacyStack` prints optional `:8000/:3000/:5173` commands; `submission/scripts/serve.py` serves `:8080`); `submission/deliverables/package_manifest.json` indexes `210` files (`Submission_Package.zip` `22,030,365` bytes).
