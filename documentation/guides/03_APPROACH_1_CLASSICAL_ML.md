# Approach 1: Classical Machine Learning & Clinical Adjudication Engine

## 1. Architectural Philosophy and Lead Authorship

Approach 1 represents the classical machine learning foundation, clinical adjudication framework, and explainable AI infrastructure of the platform.
- **Lead Developer:** J. Ganesh (Roll No. 23BDS024)
- **Collaborators:** B. Varshith (23BDS011), M. Jagadeshwar (23BDS033)
- **Faculty Adviser:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`)
- **Institution:** Indian Institute of Information Technology (IIIT) Dharwad
- **Directory Root:** `Approch-1/`

Approach 1 is designed to satisfy the rigorous audit, explainability, and cost-containment requirements of hospital billing departments and insurance Special Investigation Units (SIUs).

```mermaid
flowchart TD
    subgraph Data & Models
        RawData["Raw Claims Data"] --> Preprocessor["Fitted Preprocessor (.joblib)"]
        Preprocessor --> TrainingPipeline["Stratified 5-Fold Training"]
        TrainingPipeline --> Models["6 Fitted Classifiers:<br/>RF, XGBoost, GradBoost, SVM, LogReg, DenseMLP"]
    end

    subgraph Evaluation & Calibration
        Models --> Brier["Brier Score & Probability Calibration"]
        Models --> ThresholdOpt["Cost-Sensitive Threshold Optimization"]
        Models --> XAI["Explainable AI (Permutation + Local Sensitivity)"]
    end

    subgraph Forensic Adjudication
        ThresholdOpt --> DecisionEngine["Multi-Provider LLM Adjudication Engine<br/>(OpenRouter -> Groq -> Google Gemini -> Fireworks -> Heuristics)"]
        XAI --> DecisionEngine
        DocVerify["Document Verifier (OCR & Tamper Detection)"] --> DecisionEngine
        DecisionEngine --> DossierGen["Forensic Dossier Generator"]
        DecisionEngine --> SQLiteDB["SQLite Persistence (claims_decision.db)"]
    end
```

---

## 2. Mathematical Formulations of the 5 Classical Models

Each model is configured to counteract the severe 15.67:1 class imbalance using inverse frequency sample weighting:

### 1. Random Forest Classifier (`RandomForestClassifier`)
An ensemble of $B = 300$ de-correlated decision trees constructed via bootstrap aggregating (bagging):
$$\hat{P}(Y=1|X=x) = \frac{1}{B} \sum_{b=1}^B T_b(x)$$
- **Hyperparameters:** `n_estimators=300`, `class_weight='balanced'`, `n_jobs=2`, `random_state=42`.
- **Class Weighting:** $w_k = \frac{N}{2 \cdot N_k}$, heavily penalizing misclassifications on minority fraud cases.

### 2. Extreme Gradient Boosting (`XGBClassifier`)
Sequential additive boosting minimizing regularized logistic loss:
$$\mathcal{L}^{(t)} = \sum_{i=1}^N \ell\left(y_i, \hat{y}_i^{(t-1)} + f_t(x_i)\right) + \Omega(f_t)$$
where $\Omega(f_t) = \gamma T + \frac{1}{2}\lambda \sum_{j=1}^T w_j^2$.
- **Hyperparameters:** `n_estimators=100`, `max_depth=6`, `learning_rate=0.3`, `scale_pos_weight = (N - P) / P \approx 15.67`, `eval_metric='logloss'`.

### 3. Histogram-Based Gradient Boosting (`HistGradientBoostingClassifier`)
Discretizes continuous numerical features into 256 integer bins, dramatically accelerating split finding on large tabular cohorts:
- **Hyperparameters:** `max_iter=100`, `class_weight='balanced'`, `random_state=42`.

### 4. Support Vector Machine (`SVC`)
Constructs an optimal maximum-margin hyperplane in a reproducing kernel Hilbert space using the Radial Basis Function (RBF) kernel:
$$K(x, x') = \exp\left(-\gamma \|x - x'\|^2\right)$$
- **Hyperparameters:** `kernel='rbf'`, `class_weight='balanced'`, `C=1.0`, `gamma='scale'`, `random_state=42`.

### 5. Logistic Regression (`LogisticRegression`)
Maximum likelihood estimation with L2 Ridge shrinkage penalty:
$$\hat{p}(x) = \sigma(w^T x + b) = \frac{1}{1 + \exp(-(w^T x + b))}$$
- **Hyperparameters:** `max_iter=2000`, `class_weight='balanced'`, `penalty='l2'`, `random_state=42`.

---

## 3. Cost-Sensitive Adjudication Matrix & Threshold Optimization

Standard default classification cutoffs ($c = 0.50$) assume symmetric misclassification costs. In healthcare insurance adjudication:
- **Cost of False Negative ($C_{FN}$):** Undetected fraudulent claim payout $\approx \$10,000$.
- **Cost of False Positive ($C_{FP}$):** Administrative desktop review by an investigator $\approx \$150$.

The total financial risk function $\mathcal{R}(c)$ is:
$$\mathcal{R}(c) = C_{FP} \cdot \text{FP}(c) + C_{FN} \cdot \text{FN}(c)$$

### Bayes Optimal Decision Cutoff
Under perfect Bayesian posterior probability estimates, the theoretical optimal decision cutoff $c^*$ is:
$$c^* = \frac{C_{FP}}{C_{FP} + C_{FN}} = \frac{150}{150 + 10,000} \approx 0.01478 \quad (1.48\%)$$

`Approch-1/src/models/base_model.py` executes two distinct sweeps over validation predictions:
1. **F1-Score Maximization:**
   $$c_{F1}^* = \arg\max_{c \in [0.05, 0.95]} F_1(c; \mathcal{D}_{\text{val}})$$
2. **Cost Minimization:**
   $$c_{\text{Cost}}^* = \arg\min_{c \in [0.02, 0.98]} \mathcal{R}(c; \mathcal{D}_{\text{val}}, C_{FP}, C_{FN})$$

### Multi-Tier Operational Risk Hierarchy
Continuous risk probabilities $P(Y=1|X=x)$ are partitioned into operational workflows:
- **Tier 1 — Low Risk $[0.00, 0.20)$:** Fast-Track Straight-Through Electronic Clearance (STP).
- **Tier 2 — Moderate Risk $[0.20, 0.50)$:** Routine Utilization Review & Automated Coding Check.
- **Tier 3 — High Risk $[0.50, 0.80)$:** Prior-Authorization Hold & Medical Necessity Audit.
- **Tier 4 — Critical Risk $[0.80, 1.00)$:** Immediate Payment Freeze & Escalation to Special Investigations Unit (SIU).

---

## 4. Probability Calibration & The Brier Metric

Because raw tree-based model outputs often cluster near 0 or 1, probabilistic reliability is quantified using the mean squared Brier score:
$$\text{BS} = \frac{1}{N} \sum_{i=1}^N \left(p_i - y_i\right)^2$$
Lower Brier scores denote well-calibrated probabilities suitable for downstream actuarial risk modeling.

---

## 5. Explainable AI (XAI) Framework (`xai.py`)

To satisfy regulatory explainability requirements without heavy external runtime overhead during synchronous HTTP requests, `Approch-1/src/xai.py` implements both global and local attribution methods:
- **Global Feature Importance (`compute_permutation_importance`):** Uses `sklearn.inspection.permutation_importance` scored on `average_precision` against the validation set across model families (LogisticRegression, RandomForest, XGBoost, SVM, HistGradientBoosting).

> [!NOTE] Local XAI Method Update (`explain_single_claim`)
> `Approch-1/src/xai.py` (`explain_single_claim`) computes directional local attributions using `grouped_training_mean_replacement` (`is_additive=False`, `is_causal=False`) plus optional `_optional_tree_shap()`.
- **Local Directional Attribution (`explain_single_claim`):** Computes normalized SHAP-style directional deviations relative to the training population baseline mean $\bar{x}$:
  $$\phi_j(x^*) = \frac{(x^*_j - \bar{x}_j) \cdot w_j}{\sum_{k=1}^M \left|(x^*_k - \bar{x}_k) \cdot w_k\right|}$$
  where weights $w_j$ are extracted directly from linear coefficients (`coef_`) or tree importances (`feature_importances_`), separating risk-elevating ($\phi_j > 0$) and risk-mitigating ($\phi_j < 0$) drivers for the waterfall visualizer.

---

## 6. Multi-Provider Resilient LLM Decision Engine (`decision_model.py`)

`Approch-1/src/decision_model.py` synthesizes tabular ML risk scores, directional baseline-deviation feature attributions, and clinical claim metadata into a structured, audit-ready clinical adjudication report.

### Multi-Tier Failover Cascade
1. **Primary Provider:** OpenRouter API key rotation pool (`openrouter/free`, `OPENROUTER_ALLOW_PAID=false`, with per-provider/total timeout budgets of `25.0s`/`45.0s` and `DECISION_MAX_KEYS_PER_PROVIDER=3`).
2. **Secondary Provider:** Groq high-speed LPU inference engine (querying `qwen/qwen3.8-27b` or `openai/gpt-oss-120b`).
3. **Tertiary Provider:** Google Gemini Flash Lite (`gemini-3.5-flash-lite`) via key rotation pool (`_call_gemini_adjudication`).
4. **Quaternary Provider:** Fireworks AI inference engine (querying `accounts/fireworks/models/gpt-oss-120b`).
5. **Deterministic Baseline:** Embedded Clinical Heuristic Decision Engine based on CMS billing rules. Guarantees 100% system uptime even during complete network or API outages.

### Sanitization and Security
All API keys are dynamically masked in memory (`_mask_key`), ensuring sensitive credentials never appear in application logs or forensic dossiers.

---

## 7. Document Verification & Forensic Audit Dossiers

### Document Verifier (`document_verifier.py`)
Provides automated optical and structural verification of submitted billing receipts, hospital invoices, and diagnostic records:
- **Tampering Detection:** Validates itemized procedure sums against the total billed `ClaimAmount`. Flags discrepancies $> \$1.00$.
- **Temporal Alignment:** Ensures that hospital service dates precede or match `ClaimDate`.
- **Code Validation:** Verifies that ICD-10 diagnosis codes and CPT/HCPCS procedure codes exist in standard clinical terminologies.

### Forensic Dossier Generator (`dossier_generator.py`)
Assembles a complete, auditable legal package containing:
1. Executive claim summary and patient demographic profile.
2. Tabular model predictions, calibrated fraud probabilities, and risk tiering.
3. Top positive and negative directional feature attributions.
4. Document verification audit findings.
5. Expert clinical reasoning narrative from the LLM/Heuristic adjudication engine.
6. Chain-of-custody timestamps and investigator sign-off blocks.

### Clinical Billing PDF Generator (`billing_pdf_generator.py`)
Generates standardized CMS-1500 and UB-04 format billing statements for benchmark testing and evaluation.

---

## 8. Relational Persistence Architecture (`database.py`)

Persistent state is stored in an SQLite relational database located at `Approch-1/database/claims_decision.db`.

### Relational Schema Overview (`claims_decision.db`)
Persistent state is stored in an SQLite relational database located at `Approch-1/database/claims_decision.db` (`1,093,632` bytes) with five tables: `users`, `claims`, `evaluations`, `adjudication_audits` (managed by `src/database.py`, `608` lines), and `user_chat_logs` (created by `src/auth_and_chat.py`). See [`Approch-1/database/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/Approch-1/database/README.md) for the complete column schema.

---

## 9. Comprehensive Directory & File Inventory for Approach 1

### Core Modules (`Approch-1/src/`)
- `__init__.py`: Package initialization.
- `config.py`: Central configuration defining file paths, hyperparameters, OpenRouter/Groq/Fireworks/Gemini API key pools, and logging targets.
- `data_loader.py`: Ingestion utilities for Excel datasets, schema enforcement, and missing value checks.
- `database.py`: Complete SQLite schema definition, PBKDF2-HMAC-SHA256 user auth helpers (`120,000` iterations), and transactional CRUD methods.
- `auth_and_chat.py`: FastAPI `APIRouter` (`571` lines, `27,378` B) implementing **8** routes: `/api/auth/{register,login,logout,me,demo}`, `/api/claims/my-history`, `/api/benchmark/indian`, and conversational `/api/chat`.
- `indian_agentic_seeder.py`: Seeds `50` disjoint Indian clinical cases (`IND-AG-LEGIT/FRAUD-001..050`, `is_mock_sample=2`) + `50` PDFs + `evaluation/indian_agentic_benchmark.json`.
- `decision_model.py`: Multi-provider resilient LLM adjudication engine (`OpenRouter -> Groq -> Google Gemini (gemini-3.5-flash-lite) -> Fireworks -> Clinical Heuristic`, `25.0s`/`45.0s` timeout budget) with 180s circuit breakers. *(Updated to `509` lines: enforces JSON mode `"response_format": {"type": "json_object"}`, `"max_tokens": 2400`, single malformed-JSON schema retry on `openrouter/free`, and `VERDICTS` including `DENIED`.)*
- `document_verifier.py`: Structural and clinical consistency verifier for billing invoices and medical records.
- `dossier_generator.py`: Forensic audit report compiler synthesizing predictions, XAI, and clinical verdicts.
- `billing_pdf_generator.py`: Synthetic CMS-1500 clinical billing invoice PDF generator (`BILL_BENCH-*.pdf` and `BILL_IND-AG-*.pdf`).
- `evaluation.py`: Computes test accuracy, precision, recall, F1, ROC-AUC, PR-AUC, and generates confusion matrices.
- `logger.py`: Structured logging configuration with file and console handlers.
- `pipeline.py`: Full orchestrator executing data loading, preprocessing, 5-fold cross-validation, model fitting, and evaluation.
- `preprocessor.py`: StandardScaler and OneHotEncoder transformer configuration producing the 29-feature contract.
- `xai.py`: Global permutation importance (`average_precision`), `grouped_training_mean_replacement` local attribution (`explain_single_claim`, `is_additive=False`, `is_causal=False`), and `_optional_tree_shap()`.

### Model Implementations (`Approch-1/src/models/`)
- `base_model.py`: Base abstract class `BaseFraudClassifier`, threshold optimizer, and Brier score evaluator.
- `random_forest.py`: `RandomForestClassifier` wrapper with feature importance and probability estimators.
- `xgboost_model.py`: `XGBClassifier` wrapper with tree booster configurations.
- `gradient_boosting.py`: `HistGradientBoostingClassifier` wrapper with histogram-based binning.
- `svm_model.py`: `SVC` wrapper with RBF kernel and probability calibration support.
- `logistic_regression.py`: L2-penalized `LogisticRegression` wrapper.
- `deep_learning.py`: Scikit-learn tabular `MLPClassifier` (`FraudDenseMLP`, `128-64-32` ReLU) wrapper serialized as `models/DenseMLP.joblib`.

### Execution Scripts (`Approch-1/scripts/`)
- `run_full_pipeline.py`: Executes the complete training, cross-validation, and evaluation cycle.
- `run_webapp.py`: Launches the dedicated Approach 1 FastAPI portal on `:8001`.
- `train_all_models.py`: Fits and serializes all 5 classical models + `DenseMLP` to `.joblib` artifacts.
- `preprocess.py`: Standalone preprocessing script exporting 70/15/15 splits and `preprocessor.joblib`.
- `create_notebooks.py`: Programmatically generates and executes `7` Jupyter notebooks (`01`–`07`, covering dataset/EDA, preprocessing, `LogisticRegression`, `RandomForest`, `XGBoost`, `HistGradientBoosting`, `DenseMLP`, and 4-paradigm evaluation; verified `7/7` in `66.59s`).
- `seed_database.py`: Populates `claims_decision.db` with historical claims and benchmark records.
- `stress_test_concurrency.py`: Executes concurrent multithreaded load tests against adjudication services.
- `test_webapp_comprehensive.py`: End-to-end integration test suite for the FastAPI clinical adjudication web application.
- `test_live_server.py`: Health and prediction smoke test (`198` lines, `40/40` passing probes recorded in `evaluation/live_system_validation.json`) against live running `:8001` / `:3000` web servers.
- `test_openrouter.py`: Diagnostic and resilience suite (`263` lines, `22/22` offline `DecisionResilienceTests` passing + `--live` mode -> `evaluation/decision_provider_validation.json`) validating free-slug locking, `429` API key rotation, JSON-mode `2400`-token handling, timeout/cooldown fallback, `<think>` stripping, and reasoning-only rejection.
- `test_auth_and_chat.py`: API-boundary `unittest` suite (`181` lines, `18/18` passing -> `evaluation/auth_chat_validation.json`) verifying PBKDF2 auth, cookie flags, throttles, private claim isolation, and offline grounded chat.
- `comparison_plots.py`: Generates comparative ROC, PR, and F1 bar charts across all classical models.
- `eda_plots.py`: Produces exploratory data analysis visualizations (distributions, correlations, violin plots).
- `error_analysis.py`: Detailed analysis of False Positive and False Negative decision boundaries.
- `generate_additional_visualizations.py`: Generates radar charts, calibration plots, and specialty heatmaps.
- `generate_paper_pdf.py`: Compiles the IEEE research paper into a publication-ready PDF deliverable.
- `generate_technical_report_pdf.py`: Compiles the detailed low-level engineering technical report.

### Interactive Web Application (`Approch-1/webapp/`)
- `app.py`: FastAPI + Uvicorn web server (`1,290` lines, `54,802` B) implementing the clinical adjudication portal on port `8001` (`41` routes: `33` in `app.py` + `8` via `auth_and_chat_router`), paired with `templates/index.html` (`3,490` lines, `253,825` B) and offline `/static/` assets including `static/research.js`.
- `templates/index.html`: Single-file Jinja2/Tailwind/Chart.js frontend interface (`2,962` lines, `209,244` bytes) for claim entry, PBKDF2 authentication, multi-model consensus, **"Talk with All Models"** chat panel, local XAI waterfall charts, `150` benchmark bills modal (`100` core + `50` Indian Agentic), batch triage, and forensic PDF dossier downloads.

> [!NOTE]
> **Verified On-Disk Portal Sizes & Route Count (2026-11-11):** [`Approch-1/webapp/app.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/app.py) is `1,570` lines (`71,308` B) exposing **`36`** decorators alongside **`8`** in `src/auth_and_chat.py` (**`44` HTTP endpoints** total); `templates/index.html` is `3,737` lines (`277,204` B). Earlier snapshot figures above (`1,290` / `2,962` / `3,490`) remain untouched for history.

**Evidence:** `Approch-1/scripts/preprocess.py`, `Approch-1/scripts/train_all_models.py`, `Approch-1/webapp/app.py`, `Approch-1/src/auth_and_chat.py`, `Approch-1/evaluation/model_results.csv`, `Approch-1/documentation/04_methodology.md`, `Approch-1/documentation/05_results.md`.
