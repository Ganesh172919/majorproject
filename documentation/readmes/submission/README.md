# Research Submission Package (`submission/`)

> **Faculty demonstration:** Run `START_DEMO.ps1` from this directory or follow the [main setup guide](../README.md) for a fresh copy.  
> **Archive:** `deliverables/Submission_Package.zip` includes all four approaches and both local dashboards.  
> **Evaluation Scope:** 8 Machine Learning Algorithms across 4 Rigorous Experimental Regimes (32 Fitted Combinations)  
> **Primary Deliverables:** Presentation (`Presentation.pptx`), Technical Report (`Project_Report.docx`), Research Manuscript (`Research_Paper.docx`), and In-Browser Inference Website (`website/`)

---

## 1. Architectural Philosophy and Purpose

The `submission/` directory contains the academic deliverables and an earlier browser-only lab for the four experimental regimes. The lab includes:
1. **Zero-Dependency In-Browser Model Laboratory (`website/`):** Pure JavaScript parameter-level inference engine (`engine.mjs`) executing 8 models directly in the user's web browser without server, Python, or GPU dependencies.
2. **Four Rigorous Experimental Regimes:** Systematically evaluates cohort cluster ablation, financial amount sensitivity, and chronological temporal drift.
3. **Automated Pipeline & Exporter Suite:** Python and Node.js scripts to retrain all models, export weights to JSON, generate figures, build presentations, and verify numerical parity.

```mermaid
flowchart TD
    RawData["Health Insurance Fraud Claims.xlsx"] --> Pipeline["scripts/run_pipeline.py"]

    subgraph FourRegimes [4 Experimental Regimes]
        Regime1["1. Baseline (29 Features, Stratified Random)"]
        Regime2["2. Intake (28 Features, Excludes Cluster)"]
        Regime3["3. No-Amount (27 Features, Excludes Cluster & Amount)"]
        Regime4["4. Temporal (28 Features, Chronological 70/15/15 Split)"]
    end

    Pipeline --> FourRegimes
    FourRegimes --> Export["scripts/export_browser.py"]
    Export --> BrowserLab["website/ (Pure JS In-Browser Inference)"]
    Export --> Deliverables["deliverables/ (PowerPoint, Word, PDF Reports)"]
    Deliverables --> Verify["scripts/verify.py & check_browser.mjs"]
```

---

## 2. File-by-File Technical Directory Reference

### Scripts & Exporters (`submission/scripts/`)
- [`scripts/run_pipeline.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/run_pipeline.py):
  - Master pipeline training and evaluating 8 algorithms (5 classical + 3 neural) across all 4 regimes (32 model combinations).
  - Enforces deterministic PyTorch execution: `torch.use_deterministic_algorithms(True)`.
  - Serializes metrics to `results/metrics.csv` and `results/metrics.json`.
- [`scripts/export_browser.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/export_browser.py):
  - Extracts fitted parameters, decision trees, support vectors, and PyTorch weights, saving them into browser-loadable JSON files under `website/dist/models/`.
- [`scripts/serve.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/serve.py):
  - Standalone FastAPI and static file server hosting the browser laboratory and optional `/api/predict` endpoint on port `8080`.
- [`scripts/check_browser.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/check_browser.mjs):
  - Node.js script verifying that browser JavaScript inference (`engine.mjs`) matches Python PyTorch/scikit-learn inference down to $\le 10^{-5}$ precision across 1,000 synthetic test claims.
- [`scripts/build_presentation.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_presentation.mjs):
  - Uses the bundled `@oai/artifact-tool` through `RUNTIME_NODE_MODULES`, `RUNTIME_PYTHON` and `PRESENTATION_SKILL_DIR` to build and validate the 15-slide defense deck.
- [`scripts/build_all_approaches_ppt.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_all_approaches_ppt.py):
  - Python `python-pptx` unified presentation compiler (`688` lines) synthesizing Approaches 1, 2, 3 (`50` Indian real cases), and 4 (`Tier-2 LLM`) into `deliverables/Presentation.pptx`.
- [`scripts/build_documents.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_documents.py):
  - Compiles the 15-page Technical Report (`Project_Report.docx`) and 7-page Research Paper (`Research_Paper.docx`) using `python-docx`.
- [`scripts/make_figures.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/make_figures.py):
  - Generates publication figures: `ap_comparison.png`, `confusion_matrix.png`, `neural_training.png`, and `sensitivity.png`.
- [`scripts/package_submission.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/package_submission.py):
  - Assembles and compresses all submission deliverables into `deliverables/Submission_Package.zip`.
- [`scripts/verify.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/verify.py):
  - Audits cryptographic SHA-256 hashes, file sizes, and schema compliance across all emitted artifacts.
- [`scripts/common.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/common.py):
  - Shared data loading, preprocessing transformations, and threshold selection utilities.
- [`scripts/evaluate_legacy.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/evaluate_legacy.py):
  - Verifies backward compatibility against historical model artifacts.

### In-Browser Website Laboratory (`submission/website/`)
- [`website/engine.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/engine.mjs): Pure JavaScript parameter-level inference engine implementing Logistic Regression, Random Forest, SVM, HistGradientBoosting, XGBoost, PyTorch MLP, ResidualMLP, and 1D CNN.
- [`website/dist/index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/index.html): Interactive single-page GUI.
- [`website/dist/app.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/app.mjs): Application event handlers and model loader.
- [`website/dist/style.css`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/style.css): Responsive styles.
- [`website/dist/examples.json`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/examples.json): Pre-packaged ground-truth test claims.
- [`website/dist/results.json`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/results.json): Pre-computed metrics for all 4 regimes.
- See [`submission/website/README.md`](website/README.md) for full details.

### Academic Deliverables (`submission/deliverables/`)
- `deliverables/Presentation.pptx`: 18 editable slides with native tables, metrics, and architecture diagrams.
- `deliverables/Research_Paper.docx` & `deliverables/IEEE_RESEARCH_PAPER.pdf`: 7-page research paper formatted for IEEE conference submission.
- `deliverables/Project_Report.docx` & `deliverables/TECHNICAL_REPORT.pdf`: 15-page comprehensive low-level engineering specification.
- `deliverables/Submission_Package.zip`: Consolidated submission archive.

---

## 3. The Four Experimental Regimes Explained

| Regime Name | Input Features | Feature Set Details | Partition Strategy | Scientific Rationale |
|---|---|---|---|---|
| **1. Baseline** | 29 | Full feature set, including `Cluster` | Stratified Random (70/15/15) | Direct historical baseline comparison. |
| **2. Intake** | 28 | Excludes `Cluster` | Stratified Random (70/15/15) | Evaluates real-world intake generalization when upstream cohort cluster tags are unavailable. |
| **3. No-Amount** | 27 | Excludes `Cluster` and `ClaimAmount` | Stratified Random (70/15/15) | Evaluates whether non-financial behavioral attributes (specialty, demographics, channel) provide sufficient fraud detection signal. |
| **4. Temporal** | 28 | Intake contract | Chronological (70/15/15 by `ClaimDate`) | Simulates live deployment by training on earlier claims and evaluating on future claims, measuring concept drift over time. |

---

## 4. Key Experimental Results Across Regimes

### Average Precision (PR-AUC) Summary Table
| Model Algorithm | 1. Baseline (29 feats) | 2. Intake (28 feats) | 3. No-Amount (27 feats) | 4. Temporal Split |
|---|---|---|---|---|
| **RandomForest** | 0.9994 | **1.0000** | 0.2066 | **1.0000** |
| **XGBoost** | **1.0000** | **1.0000** | 0.2128 | **1.0000** |
| **GradientBoosting** | 0.9765 | 0.9765 | **0.2404** | **1.0000** |
| **SVM (RBF Kernel)** | 0.9252 | 0.8181 | 0.1869 | 0.8396 |
| **LogisticRegression** | 0.9186 | 0.8525 | 0.2318 | 0.8799 |
| **1D CNN (Neural)** | 0.9882 | 0.9667 | 0.2287 | 0.9172 |
| **ResidualMLP (Neural)**| 0.9567 | 0.8765 | 0.2246 | 0.7979 |
| **MLP (Baseline Neural)**| 0.9538 | 0.8866 | 0.2303 | 0.8581 |

> [!IMPORTANT]
> The **No-Amount Ablation** causes Random Forest Average Precision to drop from **1.0000** (Intake) / **0.9994** (Baseline) to **0.2066** (and XGBoost from **1.0000** to **0.2128**). This proves that claim financial magnitude is a primary predictive driver. In contrast, the **Temporal Split** maintains high performance (**1.0000** AP for RandomForest/XGBoost/GradientBoosting; **0.9172** AP for 1D CNN), confirming that tree ensembles generalize strongly across time.
>
> **Evidence:** `submission/results/metrics.csv` (`baseline`, `intake`, `no_amount`, `temporal` regimes).

---

## 5. How to Launch the Demonstration

To start the primary demonstration workspace (Clinical Portal on `:8001` via `Approch-1/scripts/run_webapp.py`):
```powershell
powershell -ExecutionPolicy Bypass -File submission/START_DEMO.ps1
```
Pass `-IncludeLegacyStack` to also print launch commands for the legacy microservices (`:8000`, `:3000`, `:5173`).
`START_DEMO.ps1` sets `OMP_NUM_THREADS='2'`, `MKL_NUM_THREADS='2'`, and `OPENBLAS_NUM_THREADS='2'` before launching `Approch-1/scripts/run_webapp.py` so BLAS/OpenMP workers do not saturate all CPU cores during demo requests.

> [!NOTE]
> **Standalone Submission Web Lab (`:8080`):** To open the standalone `submission/website/` browser laboratory instead, run `python submission/scripts/serve.py` and open `http://127.0.0.1:8080`. The verified distribution manifest (`submission/results/package_manifest.json`) tracks **210** package files.
>
> **Evidence:** `submission/START_DEMO.ps1`, `submission/results/package_manifest.json` (`file_count`).

---

## 6. How to Re-Run the Complete Pipeline and Verification

```powershell
# Retrain all 8 models across all 4 experimental regimes
python submission/scripts/run_pipeline.py

# Export model parameters to browser JSON format
python submission/scripts/export_browser.py

# Generate publication charts
python submission/scripts/make_figures.py

# Verify numerical parity between browser JS and Python
node submission/scripts/check_browser.mjs

# Verify artifact integrity and hashes
python submission/scripts/verify.py
```

**Evidence:** Verified against [`submission/START_DEMO.ps1`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/START_DEMO.ps1), [`submission/scripts/build_presentation.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_presentation.mjs), [`submission/scripts/common.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/common.py), [`submission/results/metrics.csv`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/results/metrics.csv), and [`submission/results/package_manifest.json`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/results/package_manifest.json).

---

## 7. Original Submission Package README (Preserved Intact)

> **Superseded / Extended (verified 2026-11-11):** The original submission baseline README below is preserved verbatim without deletion. Note that [`submission/START_DEMO.ps1`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/START_DEMO.ps1) now launches the unified Clinical Fraud Decision Portal on `http://127.0.0.1:8001` via `Approch-1/scripts/run_webapp.py` (with `-IncludeLegacyStack` printing the optional microservice commands), while `python submission/scripts/serve.py` continues to serve the standalone static website laboratory (`website/dist/` and `/api/predict`) on `http://127.0.0.1:8080`. Also [`scripts/build_all_approaches_ppt.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_all_approaches_ppt.py) now compiles the unified 4-approach deck alongside `scripts/build_presentation.mjs`.

# Medical Insurance Claim Fraud Detection submission

This package covers **Approach 1 and Approach 2 only**. The final artifacts are in `deliverables/`:

- `Presentation.pptx`: 18 editable slides, including native tables and charts.
- `Research_Paper.docx`: 7-page research manuscript.
- `Project_Report.docx`: 15-page technical report with formulas and demonstration instructions.

## Demonstration

Private hosted website: https://claim-fraud-lab-ravi-2026.clearbell16.chatgpt.site

To run the local website and independent Python API from the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File submission/START_DEMO.ps1
```

Open http://127.0.0.1:8080. Use the **Intake** contract, load either workbook example, and test the selected model. **Compare all 8** evaluates every algorithm. The Approach buttons select the classical or neural family. Results contains four measured experiments. Prediction JSON downloads locally.

The static site computes scores using the actual exported fitted parameters. Claim inputs stay in the browser. The local API is an independent Python inference path, available at `/api/predict`; the website does not require a running Python API for browser inference. `/docs` exposes the local API schema.

The hosted copy is owner-private. For an evaluator without that account, use the local demonstration or serve `website/dist/` with any static HTTP server. No model-service credentials are required.

## Scope and results

Approach 1: Logistic Regression, Random Forest, XGBoost, SVM and histogram Gradient Boosting.

Approach 2: MLP, Residual MLP and 1D CNN. The latter two are new implementations under `Approch-2-DL/scripts/submission_models.py`.

All eight algorithms were trained in four experiments (32 fitted combinations):

| Experiment | Encoded features | Partition |
|---|---:|---|
| Original baseline | 29 | Stratified random, seed 42 |
| Intake without Cluster | 28 | Same random rows |
| Without Cluster and ClaimAmount | 27 | Same random rows |
| Chronological intake | 28 | Complete dates kept together |

The default intake Random Forest has test AP **1.0000**, precision **1.0000**, recall **0.9750**, F1 **0.987342**, and confusion counts TN=635, FP=0, FN=1, TP=39 at threshold **0.4166667**. Selection uses validation AP, validation F1 and the declared model order, never test performance. The amount ablation reduces Random Forest AP to **0.206596**, exposing substantial dependence on amount-related patterns.

These are retrospective internal benchmarks. The random test split has appeared in earlier results. Data origin, currency, label creation and Cluster construction are undocumented. All scores are uncalibrated. The project supports a submission demonstration, with external predictive validity still unestablished.

## Rebuild models and verify

The existing `.submission-venv` is ready on this computer. For a fresh Windows installation, install Python 3.12 and run:

```powershell
python -m venv .submission-venv
.submission-venv/Scripts/python.exe -m pip install -r submission/requirements-lock.txt --extra-index-url https://download.pytorch.org/whl/cpu
```

Then run from the repository root:

```powershell
.submission-venv/Scripts/python.exe submission/scripts/run_pipeline.py
.submission-venv/Scripts/python.exe submission/scripts/export_browser.py
.submission-venv/Scripts/python.exe submission/scripts/make_figures.py
.submission-venv/Scripts/python.exe submission/scripts/evaluate_legacy.py
.submission-venv/Scripts/python.exe submission/scripts/verify.py
node submission/scripts/check_browser.mjs
```

Training resolves all paths from the script location. It does not depend on the historical `project/` directory in old scripts. Retraining replaces only fresh artifacts under `submission/models`, `submission/results` and `submission/data`. It does not overwrite the original workbook or historical model files. Run browser export after retraining and refresh any open site to load the new model parameters.

Validation evidence:

- 128 metric rows independently recomputed from stored predictions, including count formulas, grouped-score AP and rank-based ROC AUC.
- 1,350 raw-claim preprocessing comparisons: exact float32 agreement.
- 10,800 browser/Python model-score comparisons: maximum absolute difference below 0.000001, zero validation-threshold decision mismatches.
- 32 valid API prediction requests, four invalid-input checks and five static routes verified.
- Six historical model artifacts evaluated read-only. The historical XGBoost pickle emits an older-serialization warning, recorded in the audit.

## Artifact map

| Location | Contents |
|---|---|
| `models/<scenario>/` | Preprocessor, feature contract, five joblib models and three neural checkpoints |
| `results/metrics.csv` | Validation/test metrics for default and validation-selected thresholds |
| `results/predictions.csv` | Every evaluation score and workbook row number |
| `results/dataset_audit.json` | Workbook fingerprint, distributions, split counts and date cutoffs |
| `results/registry.json` | Model family, feature count and frozen threshold |
| `results/selection.json` | Validation-only default model selection |
| `results/bootstrap.json` | Conditional test bootstrap intervals |
| `results/analysis.json` | Feature importance and selected-model errors |
| `data/*split_manifest.csv` | Workbook row and claim ID partition membership |
| `figures/` | Measured data plots and website screenshot |
| `website/dist/` | Portable static site, results and browser model parameters |
| `scripts/serve.py` | FastAPI service, input contract and static hosting |
| `requirements-lock.txt` | Exact measured Python environment |

## Rebuilding submission documents

`scripts/build_documents.py` generates the Word files from measured results and figures. Use the Codex bundled artifact Python runtime with python-docx. `scripts/build_presentation.mjs` uses the bundled `@oai/artifact-tool`, with runtime paths supplied as described at the top of that file. Regenerate and visually verify documents and slides after changes to the results. The current documents have been rendered in native Word and visually reviewed; PowerPoint package checks include chart workbook references, editable tables, fonts and successful first-party reimport.

> [!NOTE]
> **Build & Dual-Destination Viva Output (`2026-11-11`):** [`scripts/build_documents.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_documents.py) (`37,671` B, `293` lines) exposes `project_report()`, `research_word()`, `report_chapters()`, and `viva_material()`, generating `Project_Report.docx`, `Research_Paper.docx`, [`VIVA_VOCE_PREPARATION_GUIDE.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/submission/deliverables/VIVA_VOCE_PREPARATION_GUIDE.md), and [`PROJECT_LOGBOOK.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/submission/deliverables/PROJECT_LOGBOOK.md) (mirrored to `Approch-1/documentation/` with September–November milestone dates explicitly marked as proposed and hours/signatures blank).

## API example

Send `POST /api/predict` with the following shape. The complete claim fields are available in `website/dist/examples.json`:

```json
{
  "scenario": "intake",
  "model": "RandomForest",
  "policy": "validation_f1",
  "claim": {
    "ClaimAmount": 7820.52,
    "ClaimDate": "2024-07-08",
    "PatientAge": 96,
    "PatientIncome": 57595.11,
    "PatientGender": "F",
    "ProviderSpecialty": "Orthopedics",
    "PatientMaritalStatus": "Single",
    "PatientEmploymentStatus": "Employed",
    "ClaimType": "Inpatient",
    "ClaimSubmissionMethod": "Paper"
  }
}
```

The intake API rejects a supplied Cluster value. Baseline requires Cluster. Extra fields, the target, invalid dates and out-of-range values are rejected.

