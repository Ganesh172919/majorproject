# Approach 1 Pipeline & Diagnostic Scripts (`Approch-1/scripts/`)

## 1. Directory Overview

This directory contains standalone execution scripts for pipeline training, database seeding, concurrency stress testing, diagnostic reporting, and publication PDF generation.

---

## 2. File-by-File Technical Reference

### Pipeline & Training Scripts
- [`run_full_pipeline.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/run_full_pipeline.py): Orchestrates end-to-end data loading, preprocessing, 5-fold cross-validation, model fitting, and evaluation.
- [`train_all_models.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/train_all_models.py): Canonical six-model training entrypoint (`src.config` relative path resolution, no import side effects, bounded CPU threads) fitting `LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, and `DenseMLP` into `Approch-1/models/`.
- [`preprocess.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/preprocess.py): Standalone script fitting the `ColumnTransformer` and exporting processed `.csv` and `.npy` arrays to `data/processed/`.

### Server Launchers & Test Suites
- [`run_webapp.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/run_webapp.py): Launcher initiating the dedicated FastAPI web portal (`webapp/app.py`) on port `8001`.
- [`seed_database.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/seed_database.py): Seeds `database/claims_decision.db` with historical claims, benchmark invoices, synthetic fraud cases, and adjudication records.
- [`stress_test_concurrency.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/stress_test_concurrency.py): Concurrency benchmark executing multithreaded requests against adjudication services, reporting p50, p95, and p99 latency percentiles and throughput.
- [`test_webapp_comprehensive.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/test_webapp_comprehensive.py): Comprehensive integration test suite validating webapp routes, document uploads, and XAI waterfall endpoints.
- [`test_live_server.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/test_live_server.py): Smoke test pinging live running web servers.
- [`test_openrouter.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/test_openrouter.py): Diagnostic utility verifying OpenRouter API key pool connectivity and latency.

### Visualization & Report Compilers
- [`comparison_plots.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/comparison_plots.py): Generates multi-model `model_comparison_{f1,roc,prauc}.png` charts for all `6` canonical models from `evaluation/model_results.csv` via `src.config` without import side effects.
- [`eda_plots.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/eda_plots.py): Generates exploratory data analysis plots into `evaluation/eda_plots/`.
- [`error_analysis.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/error_analysis.py): Computes fixed-`0.50`-threshold test confusion counts for all `6` `.joblib` models on `PROCESSED_DATA_DIR/X_test.npy` (`src.config` paths).
- [`generate_additional_visualizations.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/generate_additional_visualizations.py): Produces four-paradigm radar charts, calibration plots, and specialty heatmaps.
- [`generate_paper_pdf.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/generate_paper_pdf.py): Compiles the IEEE research manuscript into `paper/IEEE_RESEARCH_PAPER.pdf` via ReportLab (`903` lines).
- [`generate_technical_report_pdf.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/generate_technical_report_pdf.py): Compiles the detailed technical report into `documentation/APPROACH_1_TECHNICAL_REPORT.pdf` via `fpdf2` (`464` lines).
- [`create_notebooks.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/create_notebooks.py): Maintains all `7` Jupyter notebooks (`notebooks/01`–`07_*.ipynb`) in place with portable `APPROACH_ROOT` discovery, `threadpoolctl(limits=2)`, and `n_jobs=2`.
- [`cross_paradigm_validation.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/cross_paradigm_validation.py) (`25,520` B, `414` lines): Runs schema/boundary/metadata-invariance tests and evaluates `heldout_675` (`40` fraud) and `balanced_100` cohorts across `13` outputs (`6` ML + `5` DL + `AgentK` + `DecisionRules`), writing `evaluation/cross_paradigm_validation.json`, `evaluation/cross_paradigm_metrics.csv`, and optional `--figures` (`verified_cross_paradigm.png`, `verified_latency.png`, `verified_dataset.png`) copied to `paper/figures/` and `submission/figures/`.
- [`test_auth_and_chat.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/test_auth_and_chat.py) (`7,203` B, `140` lines): FastAPI `TestClient` suite validating registration/login cookie flags (`401`/`Secure`/`HttpOnly`), field filtering, `my-history` (`401`/`422`), invalid `/api/chat` payload rejection before model load, and sync routes (`13` tests, `0` failures, `0` live provider requests in `evaluation/auth_chat_validation.json`).
- [`verify_notebooks.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/verify_notebooks.py) (`2,926` B, `69` lines): Sequentially executes plain Python code cells across `notebooks/0[1-7]_*.ipynb`, writes `evaluation/notebook_execution.json` and `logs/notebook_execution.log`, and asserts `passed == 7`.

**Evidence:** `Approch-1/scripts/cross_paradigm_validation.py`, `Approch-1/scripts/test_auth_and_chat.py`, `Approch-1/scripts/verify_notebooks.py`, `Approch-1/evaluation/auth_chat_validation.json`, `Approch-1/evaluation/notebook_execution.json`.
