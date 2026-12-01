# Standalone Submission Package Detailed File-by-File Technical Specification (`submission/`)

> **Directory Scope:** `submission/` (`183` workspace files across `submission/`, `scripts/`, `website/`, `data/`, `models/`, `results/`, `figures/`, and `deliverables/`)  
> **Research & Engineering Mandate:** Recomputes `5` classical ML models + `3` PyTorch neural architectures (`MLP`, `ResidualMLP`, `CNN1D`) across `4` experimental regimes (`baseline`, `intake`, `no_amount`, `temporal` = `32` regime-model evaluations), exports deterministic weights to zero-dependency browser JS (`<= 1e-5` parity), and compiles all final academic/presentation deliverables.

---

## 1. Root Manifests & Demo Launcher (`submission/`)

| File Path | Size | Production & Research Role |
|---|---|---|
| [`submission/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/README.md) | `9,306` B | Package guide detailing the 4 experimental regimes, comparative PR-AUC tables, script inventory, and browser lab instructions. |
| [`submission/.gitignore`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/.gitignore) | `27` B | Excludes transient `.build/` intermediates and virtualenvs. |
| [`submission/START_DEMO.ps1`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/START_DEMO.ps1) | `919` B (`19` lines) | One-click PowerShell demo launcher starting the `:8001` Clinical Portal (`Approch-1/scripts/run_webapp.py`) by default (`-IncludeLegacyStack` prints optional `:8000/:3000/:5173` commands; `scripts/serve.py` starts `:8080`). |
| [`submission/requirements.txt`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/requirements.txt) | `89` B | Direct package requirements (`fastapi`, `uvicorn`, `torch`, `scikit-learn`, `xgboost`, `python-docx`, etc.). |
| [`submission/requirements-lock.txt`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/requirements-lock.txt) | `877` B (`48` lines) | Pinned deterministic runtime lockfile (`fastapi==0.152.0`, `torch==2.14.1+cpu`, `scikit-learn==1.9.1`, `pydantic==2.14.1`, `pandas==3.0.6`, etc.). |

> [!NOTE]
> `START_DEMO.ps1` also sets `OMP_NUM_THREADS='2'`, `MKL_NUM_THREADS='2'`, and `OPENBLAS_NUM_THREADS='2'` prior to invoking `Approch-1/scripts/run_webapp.py`.

---

## 2. Automation Scripts & Exporters (`submission/scripts/`)

*(Subdirectory guide: [`submission/scripts/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/scripts/README.md))*

| Script File | Size / Lines | Exports / CLI Role | Technical & Research Details |
|---|---|---|---|
| [`scripts/run_pipeline.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/run_pipeline.py) | `11,481` B, `161` lines | `save_json()`, `neural_fit()`, `model_factory()`, `main()` | Recomputes all `8` models (`5` classical + `3` PyTorch) across all `4` regimes (`baseline` 29f, `intake` 28f, `no_amount` 27f, `temporal` chronological 28f = `128` metric rows across val/test and default/selected thresholds). Enforces `torch.use_deterministic_algorithms(True)` and `torch.set_num_threads(2)`. |
| [`scripts/common.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/common.py) | `3,203` B, `63` lines | `frame()`, `metrics()`, `select_threshold()`, `scores()`, `load_model()` | Shared feature framing (`ClaimDate` decomposition), Precision-Recall/ROC metrics, validation threshold selector, and checkpoint loader. |
| [`scripts/export_browser.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/export_browser.py) | `4,151` B, `62` lines | `tree()`, `export()`, `main()` | Exports linear weights (`LogisticRegression`), sklearn/GB/XGB tree node arrays (`children_left`, `children_right`, `feature`, `threshold`, `value`), RBF `SVM` support vectors + dual coefficients, and PyTorch layer weights into `website/dist/models/`. |
| [`scripts/serve.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/serve.py) | `2,976` B, `62` lines | `Claim`, `Request`, `model()`, `preprocessor()`, `health()`, `predict()` | Standalone FastAPI server on port `8080` exposing `GET /api/health`, `POST /api/predict` (strict `baseline` vs `Cluster`-free `intake` enforcement with `@lru_cache`), and mounting `website/dist` at `/` (launched directly via `python submission/scripts/serve.py`; note `START_DEMO.ps1` launches `:8001` by default). |
| [`scripts/check_browser.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/check_browser.mjs) | `1,408` B, `21` lines | Parity harness | Loads `website/engine.mjs` in Node and asserts $\max \|\hat{p}_{\text{JS}} - \hat{p}_{\text{Python}}\| \le 10^{-5}$ across synthetic claim test matrices (`results/browser_parity.json`). |
| [`scripts/build_documents.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_documents.py) | `46,060` B, `282` lines | `paper()`, `report()`, Word table/figure helpers | Programmatically compiles formatted `deliverables/Project_Report.docx` (`15` pages) and `deliverables/Research_Paper.docx` (`7` pages) via `python-docx`. |
| [`scripts/build_presentation.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_presentation.mjs) | `15,798` B, `192` lines | `@oai/artifact-tool` presentation builder | Compiles baseline 18-slide widescreen deck via `@oai/artifact-tool` + `finalizePresentation()`; requires `RUNTIME_NODE_MODULES`, `RUNTIME_PYTHON`, and `PRESENTATION_SKILL_DIR` (optional `PRESENTATION_OUTPUT` defaults to `submission/deliverables/Presentation.pptx`). |
| [`scripts/build_all_approaches_ppt.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_all_approaches_ppt.py) | `37,144` B, `688` lines | `_fig_path()`, `_add_slide_chrome()`, `_add_card()`, `_add_image_card()`, `_add_table()`, `build_presentation()` | Python `python-pptx` unified compiler building the clean 18-slide (`13.33" x 7.5"`) `deliverables/Presentation.pptx` synthesizing Approaches 1, 2, 3 (`50` Indian real cases), and 4 (`Tier-2 LLM`), sourcing high-DPI charts from `Approch-1/paper/figures/` & `evaluation/`. |
| [`scripts/render_word.ps1`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/render_word.ps1) | `script` | Word COM automation | Converts `.docx` reports into high-resolution PDFs and preview PNGs on Windows hosts with Microsoft Word installed. |
| [`scripts/make_figures.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/make_figures.py) | `4,949` B, `58` lines | `main()` | Generates core publication charts (`ap_comparison.png`, `confusion_matrix.png`, `neural_training.png`, `selected_curves.png`, `sensitivity.png`) under `submission/figures/`. |
| [`scripts/evaluate_legacy.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/evaluate_legacy.py) | `1,639` B, `31` lines | `main()` | Audits backward compatibility against historical model checkpoints (`results/legacy_artifact_audit.json`). |
| [`scripts/verify.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/verify.py) | `3,079` B, `48` lines | `main()` | Computes SHA-256 checksums and schema audits across exported submission bundles (`results/verification.json`). |
| [`scripts/package_submission.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/package_submission.py) | `2,000` B, `36` lines | `main()` | Validates manifests and zips deliverables + code into `deliverables/Submission_Package.zip` (`results/package_manifest.json`). |

---

## 3. Standalone In-Browser Website (`submission/website/` — **Website 2**)

*(Subdirectory guides: [`submission/website/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/website/README.md) (`7,742` B), [`website/dist/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/website/dist/README.md) (`2,135` B), [`website/dist/models/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/website/dist/models/README.md) (`1,738` B), [`website/.openai/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/website/.openai/README.md) (`485` B))*

### Core Runtime Website Files (`submission/website/` & `website/dist/`)
| File Path | Size / Lines | Exports & Role |
|---|---|---|
| [`website/engine.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/engine.mjs) & [`website/dist/engine.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/engine.mjs) | `3,113` B, `43` lines (identical pair) | Exports `sigmoid()`, `predict()`, `transform()`. Pure ES module inference supporting `linear`, `forest` (`Math.fround` float32 node thresholds matching sklearn), `svm` (RBF kernel), `hist`, `xgboost`, `MLP`, `ResidualMLP`, and `CNN1D`. |
| [`website/dist/index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/index.html) | `8,563` B, `23` lines | Standalone browser laboratory UI supporting `baseline` vs `intake` regime toggle, 8-model selector, sample presets, and metric tables. |
| [`website/dist/app.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/app.mjs) | `7,206` B, `34` lines | Client controller binding form events, fetching JSON weights dynamically from `dist/models/`, invoking `transform()` + `predict()`, and rendering risk scores. |
| [`website/dist/style.css`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/style.css) | `7,032` B, `2` lines | Clean responsive stylesheet for the zero-dependency standalone web laboratory. |
| [`website/dist/examples.json`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/examples.json) | `759` B, `28` lines | Pre-curated sample claim payloads (Routine consultation, Pediatric visit, High-Cost inpatient fraud). |
| [`website/dist/results.json`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/results.json) | `79,082` B, `3,092` lines | Full benchmark dataset powering the browser laboratory's metric tables across all 4 regimes. |
| [`website/.openai/hosting.json`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/.openai/hosting.json) | `106` B | Static hosting descriptor pointing root publication path to `website/dist/`. |

### Exported Browser Model JSON Artifacts (`submission/website/dist/models/` — `18` Files)
- **Baseline Contract (`29` features):**
  - `baseline_contract.json` (`1,239` B), `baseline_LogisticRegression.json` (`962` B), `baseline_RandomForest.json` (`3,309,499` B), `baseline_XGBoost.json` (`68,606` B), `baseline_GradientBoosting.json` (`140,009` B), `baseline_SVM.json` (`187,620` B), `baseline_MLP.json` (`124,647` B), `baseline_ResidualMLP.json` (`575,426` B), `baseline_CNN1D.json` (`479,886` B).
- **Intake Contract (`28` features, `Cluster` ablated):**
  - `intake_contract.json` (`1,174` B), `intake_LogisticRegression.json` (`943` B), `intake_RandomForest.json` (`3,968,862` B), `intake_XGBoost.json` (`69,297` B), `intake_GradientBoosting.json` (`140,007` B), `intake_SVM.json` (`212,212` B), `intake_MLP.json` (`122,583` B), `intake_ResidualMLP.json` (`573,750` B), `intake_CNN1D.json` (`463,345` B).

---

## 4. Data Splits, Checkpoints, Results & Figures (`data/`, `models/`, `results/`, `figures/`)

*(Subdirectory guides: [`submission/data/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/data/README.md), [`submission/models/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/models/README.md), [`models/{baseline,intake,no_amount,temporal}/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/models/baseline/README.md), [`submission/results/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/results/README.md), [`submission/figures/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/figures/README.md))*

- **Deterministic Split Manifests & Tensors (`submission/data/`, `28` data files + `README.md`):**
  - **`baseline` (29f):** `baseline_split_manifest.csv` (`217,398` B), `baseline_X_train.npy` (`365,528` B), `baseline_X_val.npy` (`78,428` B), `baseline_X_test.npy` (`78,428` B), `baseline_y_train.npy` (`25,328` B), `baseline_y_val.npy` (`5,528` B), `baseline_y_test.npy` (`5,528` B).
  - **`intake` (28f):** `intake_split_manifest.csv` (`217,398` B), `intake_X_train.npy` (`352,928` B), `intake_X_val.npy` (`75,728` B), `intake_X_test.npy` (`75,728` B), `intake_y_train.npy` (`25,328` B), `intake_y_val.npy` (`5,528` B), `intake_y_test.npy` (`5,528` B).
  - **`no_amount` (27f):** `no_amount_split_manifest.csv` (`217,398` B), `no_amount_X_train.npy` (`340,328` B), `no_amount_X_val.npy` (`73,028` B), `no_amount_X_test.npy` (`73,028` B), `no_amount_y_train.npy` (`25,328` B), `no_amount_y_val.npy` (`5,528` B), `no_amount_y_test.npy` (`5,528` B).
  - **`temporal` (28f chronological):** `temporal_split_manifest.csv` (`217,398` B), `temporal_X_train.npy` (`353,152` B), `temporal_X_val.npy` (`75,952` B), `temporal_X_test.npy` (`75,280` B), `temporal_y_train.npy` (`25,344` B), `temporal_y_val.npy` (`5,544` B), `temporal_y_test.npy` (`5,496` B).
- **Trained Regime Models (`submission/models/{baseline,intake,no_amount,temporal}/`, `40` model files + `5` `README.md`):**
  Every experimental regime stores `10` serialized artifacts (`contract.json`, `preprocessor.joblib`, 5 classical `.joblib`, 3 PyTorch `.pt`) enabling bit-reproducible cross-regime verification:
  | Artifact Name | `baseline` (29f) | `intake` (28f) | `no_amount` (27f) | `temporal` (28f) | Production & Research Role |
  |---|---:|---:|---:|---:|---|
  | `contract.json` | `1,605` B | `1,584` B | `1,559` B | `1,584` B | Exact regime feature names, scaler params, OHE categories |
  | `preprocessor.joblib` | `5,598` B | `5,558` B | `5,502` B | `5,555` B | Fitted sklearn `ColumnTransformer` restricted to regime cols |
  | `LogisticRegression.joblib` | `971` B | `971` B | `971` B | `971` B | L2 linear classifier baseline |
  | `RandomForest.joblib` | `3,465,913` B | `4,147,513` B | `11,570,233` B | `4,603,849` B | Bagged ensemble (`intake` RF selected by AP `1.0`, thresh `0.4167`) |
  | `XGBoost.joblib` | `91,650` B | `91,786` B | `246,245` B | `87,571` B | Gradient-boosted decision trees |
  | `GradientBoosting.joblib` | `72,352` B | `72,256` B | `369,104` B | `69,568` B | HistGradientBoosting trees |
  | `SVM.joblib` | `96,475` B | `111,755` B | `247,627` B | `116,395` B | Calibrated RBF Support Vector Machine |
  | `MLP.pt` | `18,981` B | `18,725` B | `18,469` B | `18,725` B | PyTorch 3-layer dense neural network checkpoint |
  | `ResidualMLP.pt` | `79,687` B | `79,431` B | `79,175` B | `79,431` B | PyTorch 2-block residual skip-connection network |
  | `CNN1D.pt` | `64,753` B | `62,705` B | `60,657` B | `62,705` B | PyTorch 1D convolutional tabular sequence classifier |
  | `README.md` | `1,383` B | `1,051` B | `931` B | `1,029` B | Regime directory summary (`submission/models/README.md`: `1,097` B) |

- **Empirical Telemetry (`submission/results/`, `26` JSON/CSV files + `README.md`):**
  | Result File | Size (B) | Schema & Observed Research Findings |
  |---|---:|---|
  | `metrics.csv` | `22,645` | Flat CSV matrix of all `128` regime $\times$ model $\times$ split/policy evaluations (`4` regimes $\times$ `8` models). |
  | `metrics.json` | `64,461` | Complete JSON twin of `metrics.csv` consumed by `build_documents.py`, `make_figures.py`, and `website/dist/results.json`. |
  | `predictions.csv` | `2,234,872` | Per-row score & predicted-label ledger across test splits for statistical verification and bootstrap resampling. |
  | `analysis.json` | `3,726` | Summarizes `selected_test` (`intake` `RandomForest`: Test Acc `99.85%`, Prec `100%`, Recall `97.5%`, F1 `98.73%`, AP `1.0`, TN=`635`, FP=`0`, FN=`1`, TP=`39`, threshold `0.4167`) and `feature_importance` (`num__PatientIncome: 0.4400`, `num__ClaimAmount: 0.4316`, `num__PatientAge: 0.0248`). |
  | `bootstrap.json` | `358` | Stratified test bootstrap (`1,000` replicates, `seed=2026`) on `RandomForest`: `ap` `[1.0, 1.0]`, `f1` `[0.9610, 1.0]`, `recall` `[0.925, 1.0]`. |
  | `browser_parity.json` | `2,703` | Verifies zero label mismatches across `675` test rows in both `baseline` and `intake` regimes (`max_absolute_error`: `0` RF/preprocessing, `4.42e-7` LR, `7.38e-8` XGB, `3.39e-15` SVM, `3.73e-20` GB, `8.00e-8` MLP, `4.00e-7` ResMLP, `2.05e-7` CNN1D). |
  | `dataset_audit.json` | `2,681` | Audits `4,500` rows, `19` columns, `270` frauds (`prevalence: 0.06`), `0` missing values, `0` duplicate rows, and per-column cardinalities. |
  | `deployment.json` | `414` | Static web portal deployment receipt (`owner-private`, `status: succeeded`, URL `https://claim-fraud-lab-ravi-2026.clearbell16.chatgpt.site`). |
  | `legacy_artifact_audit.json` | `3,069` | Verifies held-out parity of original Approach 1 `.joblib` checkpoints against the submission evaluation harness. |
  | `package_manifest.json` | `37,946` | Full recursive file inventory & SHA-256 manifest (`210` tracked files) emitted when creating `Submission_Package.zip`. |
  | `registry.json` | `4,641` | Maps `(scenario, model)` pairs across all `4` regimes to tuned thresholds and feature dimensionalities (`29`, `28`, `27`, `28`). |
  | `run_manifest.json` | `804` | Reproducibility stamp: Python/sklearn `1.9.1`, XGBoost `3.4.1`, PyTorch `2.14.1+cpu`, joblib `1.6.0`, runtime `63.88` s, `source_sha256`. |
  | `selection.json` | `245` | Records formal model selection: `scenario="intake"`, `model="RandomForest"`, criterion validation AP then F1 (`1.0 / 1.0`), `threshold=0.4166666666666667`. |
  | `verification.json` | `3,644` | FastAPI `serve.py` integration verification receipt (`128` metric rows, `32` `/api/predict` checks, `4` negative input tests, `5` static route checks). |
  | `package_manifest` / `README.md` | `2,391` | `submission/results/README.md` indexing all metrics tables, JSON receipts, and training logs. |
  - Per-regime neural training histories (`12` JSONs): `baseline_MLP_training.json` (`7,393` B), `baseline_ResidualMLP_training.json` (`8,636` B), `baseline_CNN1D_training.json` (`8,454` B), `intake_MLP_training.json` (`6,347` B), `intake_ResidualMLP_training.json` (`6,333` B), `intake_CNN1D_training.json` (`10,764` B), `no_amount_MLP_training.json` (`3,069` B), `no_amount_ResidualMLP_training.json` (`4,588` B), `no_amount_CNN1D_training.json` (`5,137` B), `temporal_MLP_training.json` (`4,336` B), `temporal_ResidualMLP_training.json` (`4,676` B), `temporal_CNN1D_training.json` (`4,681` B).

- **Visual Figures (`submission/figures/`, `25` PNG files + `README.md` (`3,805` B)):**
  - **Submission Pipeline Charts (`7`):** `ap_comparison.png` (`52,706` B), `confusion_matrix.png` (`36,097` B), `neural_training.png` (`67,245` B), `selected_curves.png` (`71,021` B), `sensitivity.png` (`40,923` B), `system_architecture.png` (`137,699` B), `website_demo.png` (`62,521` B).
  - **Synchronized Approach 1 & Comparative Publication Charts (`18`):** `billing_amount_distribution.png` (`126,411` B), `calibration_curves.png` (`223,330` B), `cluster_fraud_distribution.png` (`144,461` B), `correlation_matrix_heatmap.png` (`185,757` B), `error_analysis_fp_fn.png` (`92,720` B), `feature_importance_DenseMLP.png` (`116,604` B), `feature_importance_GradientBoosting.png` (`113,615` B), `feature_importance_RandomForest.png` (`106,200` B), `feature_importance_XGBoost.png` (`116,832` B), `four_paradigm_radar_comparison.png` (`383,048` B), `income_vs_claim_amount_scatter.png` (`1,327,896` B), `latency_vs_performance.png` (`82,914` B), `model_comparison_f1.png` (`105,588` B), `model_comparison_prauc.png` (`75,257` B), `model_comparison_roc.png` (`68,631` B), `multi_model_pr.png` (`142,274` B), `multi_model_roc.png` (`146,652` B), `specialty_vs_claim_type_fraud_heatmap.png` (`134,637` B).

---

## 5. Final Deliverables (`submission/deliverables/`)

*(Subdirectory guide: [`submission/deliverables/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/submission/deliverables/README.md))*

| Deliverable File | Verified Size | Provenance & Contents |
|---|---|---|
| [`Presentation.pptx`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/deliverables/Presentation.pptx) | `150,326` B | 18-slide widescreen deck compiled via `scripts/build_all_approaches_ppt.py` covering Approaches 1–4, 50 Indian Agentic cases, and live web portals. |
| [`Research_Paper.docx`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/deliverables/Research_Paper.docx) | `121,027` B | 7-page formatted IEEE manuscript compiled by `scripts/build_documents.py`. |
| [`IEEE_RESEARCH_PAPER.pdf`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/deliverables/IEEE_RESEARCH_PAPER.pdf) | `3,665,670` B | Published two-column IEEEtran conference PDF research paper. |
| [`Project_Report.docx`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/deliverables/Project_Report.docx) | `247,038` B | 15-page comprehensive low-level technical specification report (`scripts/build_documents.py`). |
| [`TECHNICAL_REPORT.pdf`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/deliverables/TECHNICAL_REPORT.pdf) | `584,272` B | Compiled Approach 1 & cross-approach PDF engineering report. |
| [`Submission_Package.zip`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/deliverables/Submission_Package.zip) | `17,424,693` B | Consolidated submission bundle generated by `scripts/package_submission.py`. |
| [`VIVA_VOCE_PREPARATION_GUIDE.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/submission/deliverables/VIVA_VOCE_PREPARATION_GUIDE.md) | `10,260` B (`186` lines) | Evidence-grounded viva Q&A guide generated by [`viva_material()`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_documents.py#L218-L289) (also written to `Approch-1/documentation/VIVA_VOCE_PREPARATION_GUIDE.md`). |
| [`PROJECT_LOGBOOK.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/submission/deliverables/PROJECT_LOGBOOK.md) | `1,938` B (`29` lines) | Timeline logbook and artifact ownership table generated by [`viva_material()`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_documents.py#L218-L289) (also written to `Approch-1/documentation/PROJECT_LOGBOOK.md`, marking September–November milestones as proposed with blank actual hours/signatures). |

> [!NOTE]
> **Verified `scripts/build_documents.py` Signature & Size (`2026-11-11`):** [`submission/scripts/build_documents.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_documents.py) is `37,671` B (`293` lines) and exports `read()`, `recorded_rows()`, `report_chapters()`, `base()`, `paragraph()`, `heading()`, `table()`, `figure()`, `project_report()`, `research_word()`, and `viva_material()`.

**Evidence:** `submission/START_DEMO.ps1`, `submission/scripts/build_documents.py`, `submission/scripts/run_pipeline.py`, `submission/scripts/serve.py`, `submission/deliverables/VIVA_VOCE_PREPARATION_GUIDE.md`, `submission/deliverables/PROJECT_LOGBOOK.md`.
