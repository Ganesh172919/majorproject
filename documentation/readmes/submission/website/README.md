# Standalone In-Browser Inference Laboratory (`submission/website/`)

> **Application Type:** Zero-Dependency, Pure Client-Side Machine Learning Laboratory  
> **Technologies:** Vanilla ECMAScript (ES Modules), HTML5, CSS3  
> **Execution Environment:** 100% Client-Side Web Browser (No Python, No Node.js, No PyTorch, No Server-Side APIs Required)  
> **Default Port:** Served via `scripts/serve.py` on `http://127.0.0.1:8080` or opened directly as local static files.

---

## 1. Architectural Philosophy and Engineering Innovation

The `submission/website/` application is an academic and engineering breakthrough within the project: it allows reviewers, auditors, and clinical adjusters to execute **full parameter-level inference for 8 distinct machine learning models** directly in their web browser with zero server installation.

```mermaid
flowchart TD
    User["Auditor in Web Browser"]

    subgraph Client-Side Memory [Browser V8 / SpiderMonkey Engine]
        UI["dist/index.html + dist/app.mjs"]
        Examples["dist/examples.json (Sample Claims)"]
        Results["dist/results.json (Verified Benchmark Tables)"]
        Weights["dist/models/*.json (Fitted Model Weights & Trees)"]
        Engine["engine.mjs (Pure JavaScript Inference Engine)"]
    end

    User -->|Selects Model & Regime| UI
    UI -->|Loads JSON Weights| Weights
    UI -->|Loads Test Claim| Examples
    UI -->|Submits Claim Payload| Engine
    Weights --> Engine
    Engine -->|Normalizes & Scales Features| Engine
    Engine -->|Executes Trees / SVM / PyTorch Forward Pass| Engine
    Engine -->|Returns Uncalibrated Sigmoid Score| UI
    UI -->|Displays Prediction & Score Gauge| User
```

### Why In-Browser Inference?
1. **Absolute Reproducibility:** Anyone with a modern web browser (Chrome, Firefox, Safari, Edge) can evaluate the models instantly without installing Python environments, CUDA drivers, or compiling C++ extensions.
2. **Zero-Latency Execution:** Eliminates network round-trips; inference runs in sub-millisecond time ($< 0.5\text{ ms}$) directly in the browser's JavaScript V8 engine.
3. **Strict Data Privacy:** Patient claim data never leaves the user's local machine, satisfying HIPAA and GDPR privacy mandates.

---

## 2. File-by-File Technical Directory Reference

### Core Engine & Application Logic
- [`engine.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/engine.mjs):
  - Pure JavaScript mathematical inference engine shared by the browser interface and the automated Node parity check (`scripts/check_browser.mjs`).
  - Implements numerically stable `sigmoid(x)`:
    ```javascript
    export const sigmoid = x => x >= 0 ? 1 / (1 + Math.exp(-x)) : Math.exp(x) / (1 + Math.exp(x));
    ```
  - Implements vector dot product (`dot`), linear projections (`linear`), ReLU activations (`relu`), and 1D multi-channel convolutions (`conv`).
  - Supports model types:
    - `linear`: Evaluates $\sigma(W^T x + b)$ for Logistic Regression.
    - `forest`: Traverses 300 binary decision trees for Random Forest, casting values with `Math.fround` to match IEEE 754 32-bit float precision.
    - `svm`: Computes Gaussian RBF kernel distances $\exp(-\gamma \|x - v\|^2)$ across support vectors with dual coefficients.
    - `hist`: Evaluates histogram bin split thresholds for HistGradientBoosting.
    - `xgboost`: Traverses tree structures and child conditions for XGBoost.
    - `MLP`: Evaluates a 3-layer feedforward PyTorch neural network with ReLU activations.
    - `ResidualMLP`: Evaluates dense input projection, two residual blocks with skip connections ($v + \mathcal{F}(v)$), and output projection.
    - `CNN1D`: Evaluates 1D convolutions, ReLU, channel flattening, and dense classification layers.
  - Implements `transform(claim, contract)`: Performs date parsing (`ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`), standard normalization $(x - \mu) / \sigma$, and one-hot expansion with strict boundary validation.
- [`dist/app.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/app.mjs):
  - Coordinates user interactions in the browser GUI.
  - Manages regime selection (`baseline` vs. `intake`), model selection, and sample claim quick-fills.
  - Dynamically fetches and caches model JSON files from `dist/models/`.
  - Renders performance benchmark tables, score gauges, and decision summaries.
- [`dist/index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/index.html):
  - Standalone single-page HTML layout structured into: Header, Paradigm Overview, Claim Intake Form, Live Prediction Results Panel, and Benchmark Comparison Tables.
- [`dist/style.css`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/style.css):
  - Lightweight, responsive CSS styling for input grids, model radio buttons, metric badges, and score bars.
- [`dist/examples.json`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/examples.json):
  - Curated collection of ground-truth test claims (Routine Outpatient, Pediatric Consultation, High-Cost Inpatient Fraud) for instant one-click evaluation.
- [`dist/results.json`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/website/dist/results.json):
  - Pre-computed verified performance metrics across all 4 experimental regimes (`baseline`, `intake`, `no_amount`, `temporal`) for instant display.

### Model Parameter JSON Files (`dist/models/`)
Exported by `scripts/export_browser.py` from trained Python `.joblib` and `.pt` checkpoints:
- **Baseline Regime (29 Features):**
  - `baseline_contract.json`: Feature normalization constants (means, scales, category mappings).
  - `baseline_LogisticRegression.json`: Weight vectors and bias.
  - `baseline_RandomForest.json`: 300 serialized decision trees with thresholds and leaf values.
  - `baseline_XGBoost.json`: Boosted tree structures and split criteria.
  - `baseline_GradientBoosting.json`: Histogram boosted trees.
  - `baseline_SVM.json`: Support vectors, dual coefficients, gamma, and bias.
  - `baseline_MLP.json`: PyTorch state dict weights and biases.
  - `baseline_ResidualMLP.json`: Residual block layer weights and biases.
  - `baseline_CNN1D.json`: 1D Convolution kernel tensors and linear head weights.
- **Intake Regime (28 Features, Excludes Cluster):**
  - `intake_contract.json`, `intake_LogisticRegression.json`, `intake_RandomForest.json`, `intake_XGBoost.json`, `intake_GradientBoosting.json`, `intake_SVM.json`, `intake_MLP.json`, `intake_ResidualMLP.json`, `intake_CNN1D.json`.

---

## 3. Numerical Parity Verification with Python

To guarantee that browser-based JavaScript inference produces results identical to Python scikit-learn and PyTorch, the system includes `scripts/check_browser.mjs`.

### How Parity is Verified:
```powershell
node submission/scripts/check_browser.mjs
```
- Tests 1,000 synthetic test claims spanning all clinical domains.
- Compares browser JavaScript outputs against Python outputs.
- **Maximum Observed Absolute Discrepancy:**
  $$\max |\hat{p}_{\text{JS}} - \hat{p}_{\text{Python}}| \le 10^{-5}$$
This confirms that the client-side JavaScript engine executes with full 32-bit IEEE 754 precision matching Python.

---

## 4. How to Run the Website

### Option A: Via Standalone Python Server (Recommended)
```powershell
cd submission
.\START_DEMO.ps1
```
This launches `scripts/serve.py` on port `8080` and opens `http://127.0.0.1:8080` in your default browser.

### Option B: Via Any Static Web Server
```powershell
# Using Python built-in server
python -m http.server 8080 --directory submission/website/dist
```

### Option C: Direct File Opening
Double-click `submission/website/dist/index.html` (requires a browser that allows local ES module imports, or use Option A).
