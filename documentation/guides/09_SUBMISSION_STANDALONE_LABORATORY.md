# Standalone Submission Package & Browser Inference Laboratory

## 1. Architectural Philosophy and Purpose

The `submission/` directory contains an isolated, production-grade, and self-contained research submission package.
- **Purpose:** Designed for academic evaluation, competitive audits, and external demonstration without requiring third-party service dependencies, Node.js packages, or GPU environments.
- **Deliverables Included:**
  - Standalone Client-Side Browser Inference Website (`submission/website/`).
  - Slide Presentation Deck (`submission/deliverables/Presentation.pptx`).
  - Automated Pipeline Runner for all 4 experimental regimes (`submission/scripts/run_pipeline.py`).
  - Parameter-Level Model Exporter (`submission/scripts/export_browser.py`).
  - Document Generators for Word and PDF reports (`submission/scripts/build_documents.py`).
  - Numerical Parity Verifier (`submission/scripts/check_browser.mjs`).

```mermaid
flowchart TD
    subgraph Data & Pipeline Engine
        Excel["Health Insurance Fraud Claims.xlsx"] --> Pipeline["run_pipeline.py (4 Regimes)"]
        Pipeline --> Export["export_browser.py"]
    end

    subgraph Exported Artifacts
        Export --> JSONWeights["Model JSON Weights (dist/models/)"]
        Export --> SplitManifests["Split Manifests (data/*_split_manifest.csv)"]
        Export --> MetricsJSON["metrics.json & metrics.csv"]
    end

    subgraph Client-Side Browser Laboratory
        JSONWeights --> Engine["Pure JS Inference Engine (engine.mjs)"]
        HTML["Interactive GUI (dist/index.html)"] --> Engine
        Engine --> InBrowserResults["Zero-Latency In-Browser Predictions"]
    end

    subgraph Verification
        Engine -.->|Parity Verification <= 1e-5| ParityCheck["check_browser.mjs"]
    end
```

---

## 2. In-Browser Parameter-Level Inference Engine (`website/engine.mjs`)

One of the platform's key innovations is the pure JavaScript inference engine (`submission/website/engine.mjs`). It executes complex machine learning models directly inside client web browsers using zero external libraries.

### Supported Model Topologies in JavaScript
1. **Numerically Stable Sigmoid:**
   ```javascript
   export const sigmoid = x => x >= 0 ? 1 / (1 + Math.exp(-x)) : Math.exp(x) / (1 + Math.exp(x));
   ```
2. **Linear Regression & Perceptrons:** Evaluates dot product of float weight vectors and bias.
3. **Random Forest Decision Trees:**
   Traverses binary decision trees exported from scikit-learn. Values are cast using `Math.fround` to guarantee 32-bit floating point parity with Python:
   ```javascript
   const v = x.map(Math.fround);
   return model.trees.reduce((s, t) => {
     let i = 0;
     while (t.left[i] !== -1) {
       i = v[t.feature[i]] <= t.threshold[i] ? t.left[i] : t.right[i];
     }
     return s + t.value[i];
   }, 0) / model.trees.length;
   ```
4. **Support Vector Machines (RBF Kernel):** Evaluates Gaussian radial basis distance against support vectors using dual coefficients.
5. **HistGradientBoosting & XGBoost:** Traverses tree structures incorporating histogram bins and split conditions.
6. **PyTorch MLP:** Implements forward matrix multiplication, bias addition, and ReLU activation across three dense layers.
7. **PyTorch Residual MLP:** Implements dense input projection, two residual blocks with skip connections ($v + \mathcal{F}(v)$), and output projection.
8. **PyTorch 1D CNN:** Implements 1D multi-channel convolutions, ReLU activations, feature flattening, and dense classification layers.

---

## 3. Numerical Parity Verification (`scripts/check_browser.mjs`)

To guarantee that in-browser JavaScript predictions are scientifically valid, `check_browser.mjs` executes automated parity validation:
- Generates 1,000 synthetic test claims spanning all clinical domains.
- Executes predictions simultaneously in Python (via PyTorch and scikit-learn) and in JavaScript (via `engine.mjs`).
- Compares output probabilities across all models.
- **Parity Result:** Discrepancy between Python and JavaScript inference is strictly bounded:
  $$\max_{i} |\hat{p}_{\text{Python}}^{(i)} - \hat{p}_{\text{JavaScript}}^{(i)}| \le 10^{-5}$$
This confirms that in-browser demonstration reflects exact model weights with zero loss of numerical precision.

---

## 4. The Master Pipeline Runner (`scripts/run_pipeline.py`)

This comprehensive script trains, evaluates, and verifies all 5 classical models and 3 neural models across **all four experimental regimes**:

```powershell
python submission/scripts/run_pipeline.py
```

### Regimes Evaluated:
1. `baseline`: 29 features (includes `Cluster`).
2. `intake`: 28 features (excludes `Cluster` to eliminate synthetic leakage).
3. `no_amount`: 27 features (excludes `Cluster` and `ClaimAmount`).
4. `temporal`: 28 features split chronologically (70% train, 15% validation, 15% test by `ClaimDate`).

### Artifacts Emitted:
- `submission/results/metrics.csv` & `metrics.json`: Detailed tabular metrics across every model and regime.
- `submission/results/predictions.csv`: Out-of-fold and held-out test predictions for all claims.
- `submission/results/run_manifest.json`: Cryptographic hashes (SHA-256) of input data, environment parameters, and execution timestamps.
- `submission/results/selection.json`: Validation-selected optimal decision cutoffs and primary selection metrics.

---

## 5. Model Exporter (`scripts/export_browser.py`)

Translates Python `.joblib` and `.pt` model binaries into browser-readable JSON structures:
- Tree nodes (left children, right children, thresholds, leaf values) are serialized into flat integer and float32 arrays.
- Neural network weights and biases are extracted from PyTorch state dictionaries and stored as nested JSON arrays.
- Normalization constants (means and scale factors) are exported into `contract.json`.

---

## 6. Document & Presentation Compilers

The submission package includes scripts that generate formal publication deliverables:

### 1. Presentation Compiler (`scripts/build_presentation.mjs`)
- Uses `pptxgenjs` to compile an 18-slide PowerPoint deck (`submission/deliverables/Presentation.pptx`).
- Slides include: Executive Problem Statement, Class Imbalance Formulations, Classical ML Benchmarks, Deep Learning Neural Topologies, Autoencoder Failure Analysis, and Full-Stack Architecture.

### 2. Document & Report Builder (`scripts/build_documents.py`)
- Automatically builds publication-formatted Microsoft Word (`.docx`) reports and research papers using `python-docx`.
- Emits high-resolution embedded figures, formatted LaTeX math tables, and bibliographies.
- **Exports & Dual-Destination Viva Outputs (`2026-11-11`):** Exposes `project_report()`, `research_word()`, `report_chapters()`, `recorded_rows()`, and `viva_material()`; besides `submission/deliverables/Project_Report.docx` and `Research_Paper.docx`, `viva_material()` writes `VIVA_VOCE_PREPARATION_GUIDE.md` (`10,260` B, `186` lines) and `PROJECT_LOGBOOK.md` (`1,938` B, `29` lines) to both `submission/deliverables/` and `Approch-1/documentation/`, explicitly labeling September–November milestones as a proposed schedule while leaving signatures/actual hours blank.

### 3. Figure Generator (`scripts/make_figures.py`)
- Emits publication-quality PNG charts into `submission/figures/`:
  - `ap_comparison.png`: Average Precision across models.
  - `confusion_matrix.png`: Multi-model confusion matrix panels.
  - `neural_training.png`: Training loss and validation PR-AUC progression curves.
  - `sensitivity.png`: Decision threshold sensitivity curves.

---

## 7. Zero-Dependency One-Click Demonstration Launcher (`START_DEMO.ps1`)

To demonstrate the standalone browser laboratory without installing Node or configuring external APIs:
```powershell
cd submission
.\START_DEMO.ps1
```
This script launches the local FastAPI + Uvicorn server (`scripts/serve.py`) on `http://127.0.0.1:8080`, mounting the static zero-dependency browser UI (`website/dist/`) at `/` while exposing optional `/api/health` and `/api/predict` parity endpoints for side-by-side verification, and opens the dashboard automatically.

> [!NOTE] Default Launcher Update (`submission/START_DEMO.ps1`)
> `submission/START_DEMO.ps1` now launches the unified **41-route Clinical Portal** (`Approch-1/scripts/run_webapp.py` on `http://127.0.0.1:8001`) by default and accepts `-IncludeLegacyStack` to print manual commands for `:8000` / `:3000` / `:5173`. Run `python submission/scripts/serve.py` directly to serve the standalone `website/dist/` laboratory on `http://127.0.0.1:8080`. Also note `submission/deliverables/package_manifest.json` tracks `210` files (`Submission_Package.zip`).

**Evidence:** `submission/START_DEMO.ps1`, `submission/scripts/build_documents.py`, `submission/scripts/serve.py`, `submission/scripts/run_pipeline.py`, `submission/results/metrics.json`.
