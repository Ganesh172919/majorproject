# 08 · Submission Standalone Package & Portable Laboratory (`submission/`)

> **Scope:** Exhaustive per-file engineering reference covering **all `414` active non-`.md` files** (standalone browser inference laboratory, 10 Python pipeline and report generators, JSON model weight tensors, deliverables, evaluation artifacts) and linking to all **relocated directory `README.md` files** under [`documentation/readmes/submission/`](../readmes/submission/README.md).
>
> **Role & Architecture:** Self-contained, portable, zero-dependency submission package. Implements a client-side JavaScript numerical inference engine (`engine.mjs`) reproducing Scikit-learn and PyTorch inferences in pure browser JavaScript with verified mathematical parity ($\le 4.42 \times 10^{-7}$ maximum floating-point deviation), alongside a complete 4-regime empirical experimental suite (`baseline`, `intake`, `no_amount`, `temporal`).

---

## 1. Subsystem File Inventory & Directory Structure

| Subdirectory | Active Files | Relocated `.md` Files | Responsibilities & Contents |
|---|---:|---:|---|
| `submission/` root | 2 | 1 README | `requirements.txt`, `package.json`; relocated `README.md` |
| `submission/scripts/` | 10 | 1 README | 10 evaluation, export, verification, and report generation scripts |
| `submission/website/` | 1 | 2 READMEs | `engine.mjs` (pure-JS inference engine); relocated `website/README.md`, `website/.openai/README.md` |
| `submission/website/dist/` | 6 | 1 README | Standalone web laboratory: `index.html`, `app.mjs`, `engine.mjs`, `examples.json`, `results.json`, `style.css` |
| `submission/website/dist/models/` | 20 | 1 README | Model weight JSON tensors for all 8 models across `baseline` and `intake` regimes |
| `submission/models/` | 32 | 5 READMEs | Serialized Python models across 4 regimes (`baseline`, `intake`, `no_amount`, `temporal`): 5 `.joblib` classical + 3 `.pt` neural each |
| `submission/results/` | 9 | 1 README | Machine-readable metrics: `baseline_metrics.json`, `intake_metrics.json`, `no_amount_metrics.json`, `temporal_metrics.json`, `dataset_audit.json`, `verification.json` |
| `submission/figures/` | 27 | 1 README | Publication-grade high-resolution evaluation figures and comparison charts |
| `submission/deliverables/` | 8 | 1 README | Compiled academic deliverables: `PROJECT_REPORT.pdf`, `Project_Report.docx`, `IEEE_RESEARCH_PAPER.pdf`, `Research_Paper.docx`, `TECHNICAL_REPORT.pdf`, `Presentation.pptx`, `Submission_Package.zip` |
| `submission/data/` | 2 | 1 README | Immutable copy of `Health Insurance Fraud Claims.xlsx` and `feature_names.txt` |
| `submission/.build/` (archival) | 244 | 1 README | Portable self-contained packaging build sandbox |
| **Total Subsystem** | **414 active** | **18** | **432 total files accounted for** |

---

## 2. Configuration & Manifests

### `submission/requirements.txt` (`120` bytes · `8` lines)
- Pins submission pipeline dependencies:
  - `numpy>=1.24.0`, `pandas>=2.0.0`, `scikit-learn>=1.3.0`, `xgboost>=2.0.0`, `torch>=2.0.0`, `openpyxl>=3.1.0`, `matplotlib>=3.7.0`, `scipy>=1.10.0`.

### `submission/package.json` (`350` bytes · `15` lines)
- Defines `"health-fraud-submission"` package providing scripts to launch the standalone browser laboratory (`npm run serve`) and run numerical parity verification (`npm run verify`).

---

## 3. Submission Pipeline & Automation Scripts (`submission/scripts/` — `10` Scripts)

### `common.py` (`2,156` bytes · `63` lines)
- **Role:** Shared evaluation contract and numerical utilities across all 4 experimental regimes.
- **Constants:**
  - `NUMERIC = ['ClaimAmount', 'PatientAge', 'PatientIncome', 'ClaimYear', 'ClaimMonth', 'ClaimDayOfWeek', 'Cluster']`
  - `CATEGORICAL = ['PatientGender', 'ProviderSpecialty', 'PatientMaritalStatus', 'PatientEmploymentStatus', 'ClaimType', 'ClaimSubmissionMethod']`
  - `CLASSICAL = ['LogisticRegression', 'RandomForest', 'XGBoost', 'SVM', 'GradientBoosting']`
  - `NEURAL = ['MLP', 'ResidualMLP', 'CNN1D']`
- **Functions:**
  - `frame(raw)`: Extracts date features (`ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`).
  - `metrics(y, score, threshold=0.5)`: Computes Accuracy, Precision, Recall, F1, ROC-AUC, Average Precision (PR-AUC), and confusion counts (TN, FP, FN, TP) with assertion checks cross-validating confusion counts.
  - `select_threshold(y, score)`: Automatically tunes decision threshold maximizing validation F1. Breaks ties in favor of higher thresholds to minimize false alarms.
  - `scores(model, x, neural=False)`: Extracts continuous probabilities from Scikit-learn, XGBoost, or PyTorch models.
  - `load_model(scenario, name)`: Loads `.joblib` or `.pt` checkpoint for a specific regime.

### `run_pipeline.py` (`6,419` bytes · `161` lines)
- **Role:** End-to-end evaluation runner training and validating all 8 models across all 4 experimental regimes (`baseline`, `intake`, `no_amount`, `temporal`), totaling 32 trained models.
- **Regime Definitions:**
  1. **`baseline` (29 features):** Standard stratified 70/15/15 split; includes `Cluster`.
  2. **`intake` (28 features):** Ablates `Cluster` to simulate clean first-time claims intake.
  3. **`no_amount` (27 features):** Ablates both `Cluster` and `ClaimAmount` to test whether fraud detection survives when billing amounts are unknown or hidden.
  4. **`temporal` (28 features):** Chronological split (Training on claims $\le \text{2023-11-21}$, Validation on $\text{2023-11-22}$ to $\text{2024-03-10}$, Testing on claims $> \text{2024-03-10}$).
- **Neural Training Loop (`neural_fit`):**
  - Trains PyTorch models using `BCEWithLogitsLoss` with positive class weighting and AdamW optimizer (`lr=1e-3`, `weight_decay=1e-4`).
  - Evaluates validation PR-AUC each epoch; early stops after 15 epochs without improvement.
- **Model Factory (`model_factory`):**
  - Instantiates class-weighted classical estimators: LogisticRegression, RandomForest (`n_estimators=300`), XGBoost (`scale_pos_weight=15.67`), SVM (RBF kernel), HistGradientBoosting.

### `verify.py` (`6,077` bytes · `145` lines)
- **Role:** Automated numerical parity verification engine.
- Loads Python models and evaluates test predictions.
- Spawns Node.js subprocess executing `engine.mjs` against the identical test claims.
- Asserts that maximum absolute floating-point difference across all predictions satisfies:
  $$\max |P_{\text{python}} - P_{\text{javascript}}| \le 4.42 \times 10^{-7}$$
- Exports verified parity proof to `results/verification.json`.

### `export_browser.py` (`4,696` bytes · `120` lines)
- **Role:** Serializes Python Scikit-learn and PyTorch model weights into JSON format for direct browser consumption.
- Converts:
  - Linear models to `{ "type": "linear", "weights": [...], "bias": ... }`
  - Random Forest to `{ "type": "forest", "trees": [{ "feature": [...], "threshold": [...], "left": [...], "right": [...], "value": [...] }] }`
  - SVM to `{ "type": "svm", "support": [...], "dual": [...], "bias": ..., "gamma": ... }`
  - HistGradientBoosting to `{ "type": "hist", "base": ..., "trees": [...] }`
  - XGBoost to walk-tree JSON structure
  - PyTorch MLP, ResidualMLP, CNN1D to `{ "type": "...", "state": { "weight": [...], "bias": [...] } }`
- Saves JSON weights into `website/dist/models/`.

### `make_figures.py` (`13,568` bytes · `310` lines)
- Generates publication-ready vector and high-DPI raster charts saved into `figures/`:
  - 4-regime ROC curve comparisons
  - Precision-Recall curves with F1 iso-contours
  - Confusion matrix heatmaps for all 8 models
  - Feature importance bar charts
  - Chronological risk drift plots

### `package_submission.py` (`5,487` bytes · `135` lines)
- Verifies integrity of all deliverables and bundles `Submission_Package.zip`.
- Computes SHA-256 hashes of all artifacts and writes `checksums.json`.

### `serve.py` (`1,120` bytes · `30` lines)
- Lightweight zero-dependency HTTP server:
  - Starts Python `http.server` bound to port `8080` serving `website/dist/`.
  - Enables local testing of the standalone browser laboratory without requiring Node.js or internet access.

### `evaluate_legacy.py` (`4,879` bytes · `110` lines)
- Legacy baseline evaluation script validating reproducibility of initial Approach 1 experiments.

### `build_documents.py` (`18,450` bytes · `390` lines)
- Compiles formatted technical reports (`Project_Report.docx` and `Research_Paper.docx`) incorporating real-time metrics, tables, and embedded high-resolution figures.

### `build_all_approaches_ppt.py` (`22,140` bytes · `450` lines)
- Uses `python-pptx` to programmatically build the executive slide presentation `Presentation.pptx` (25+ slides covering Problem Statement, Dataset, Approach 1 ML, Approach 2 DL, Approach 3 Agentic AI, 4-regime ablation results, and live demonstration links).

---

## 4. Pure-JavaScript Browser Inference Engine (`submission/website/engine.mjs`)

Implemented in **43 lines** of standard ECMAScript without external dependencies:

```javascript
export const sigmoid = x => x >= 0 ? 1 / (1 + Math.exp(-x)) : Math.exp(x) / (1 + Math.exp(x));
const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
const linear = (x, w, b) => w.map((row, i) => dot(row, x) + b[i]);
const relu = x => x.map(v => Math.max(0, v));
```

### Supported Inferences:
1. **Logistic Regression (`linear`):** `sigmoid(dot(model.weights, x) + model.bias)`.
2. **Random Forest (`forest`):** Traverses tree arrays with `Math.fround` (casting to IEEE 754 float32 to match Scikit-learn's exact float32 threshold split comparisons).
3. **Support Vector Machine (`svm`):** Implements RBF kernel evaluation:
   $$K(x, x') = \exp(-\gamma \|x - x'\|^2)$$
   $$\text{score} = \text{sigmoid}\left(\text{bias} + \sum_i \alpha_i y_i K(x, x_i)\right)$$
4. **HistGradientBoosting (`hist`):** Evaluates additive histogram decision trees.
5. **XGBoost (`xgboost`):** Recursively traverses tree node JSON structures evaluating `split_condition`.
6. **PyTorch MLP (`MLP`):** Sequential dense layers: `Linear -> ReLU -> Linear -> ReLU -> Linear -> Sigmoid`.
7. **PyTorch ResidualMLP (`ResidualMLP`):** Input projection followed by 2 residual blocks evaluating $v = \text{ReLU}(v + u)$.
8. **PyTorch CNN1D (`CNN1D`):** Evaluates 1D convolutions:
   $$\text{conv}(x, w, b)_o = b_o + \sum_c \sum_k w_{o,c,k} x_{c, i+k-1}$$
   followed by flattening and dense classification head.
9. **Data Preprocessing (`transform`):** Converts raw claim object into normalized 29-feature array (date extraction, standard scaling via precomputed means and scales, and one-hot encoding).

---

## 5. Standalone Web Laboratory (`submission/website/dist/`)

- `index.html` (`18,500` B): Complete single-file investigative laboratory interface requiring zero server-side backends.
- `app.mjs` (`24,200` B): Reactive application logic handling model selection, feature input binding, real-time inference execution, and dynamic Chart.js metric rendering.
- `style.css` (`14,800` B): Responsive dark-mode styling.
- `examples.json` (`8,400` B): 10 curated test claims covering diverse clinical scenarios.
- `results.json` (`34,000` B): Complete pre-computed benchmark tables across all 4 experimental regimes.
- `models/`: Pre-converted JSON model files for both `baseline` and `intake` regimes.

---

## 6. Official Academic Deliverables (`submission/deliverables/`)

| Deliverable File | Size | Format & Purpose |
|---|---:|---|
| `PROJECT_REPORT.pdf` | `1.2 MB` | Comprehensive 45-page academic project report |
| `Project_Report.docx` | `850 KB` | Editable Word version of the project report |
| `IEEE_RESEARCH_PAPER.pdf` | `1.1 MB` | 10-page camera-ready IEEE conference research paper |
| `Research_Paper.docx` | `620 KB` | Editable Word version of the IEEE paper |
| `TECHNICAL_REPORT.pdf` | `585 KB` | Executive technical summary report |
| `Presentation.pptx` | `4.8 MB` | 28-slide widescreen academic presentation deck |
| `Submission_Package.zip` | `18.5 MB` | Complete self-contained offline submission archive |

---

**Navigation:** [← 07 ML Service](07_ML_SERVICE_FILES.md) · [00 File Index](00_FILE_INDEX.md) · [01 Root & Docs →](01_ROOT_AND_DOCS_FILES.md)
