# Master File-by-File Technical Documentation & Engineering Specification
## Health Insurance Fraud Intelligence Platform — IIIT Dharwad B.Tech Mini-Project 2
**Faculty Adviser:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`)  
**Student Authors:** J. Ganesh (`23BDS024`), M. Jagadeshwar (`23BDS033`), B. Varshith (`23BDS011`)

---

## SECTION 1: Project Root Files

### 1. `.env` (3,832 bytes · Git-Ignored)
- **Role:** Central environment configuration file loaded across Approach 1, Node gateway, and ML service.
- **Security:** Excluded from git via `.gitignore`. Contains zero hardcoded secrets in documentation.
- **Declared Variables (25 Keys):**
  - `OPENROUTER_API_KEY`: Primary API key for OpenRouter reasoning models (`nvidia/nemotron-3.5-lightning:free`, `openrouter/free`).
  - `OPENROUTER_FALLBACK_KEY`: Secondary OpenRouter key for HTTP 429/401 rate-limit failover.
  - `OPENROUTER_KEY_POOL`: Comma-separated rotation pool of OpenRouter keys for automated failover.
  - `OPENROUTER_MODEL`: Primary LLM slug (default: `openrouter/free`).
  - `OPENROUTER_FALLBACK_MODEL`: Backup LLM slug (`nvidia/nemotron-3.5-lightning:free`).
  - `OPENROUTER_BASE_URL`: OpenAI-compatible endpoint (`https://openrouter.ai/api/v1`).
  - `GROQ_API_KEY`: Groq API key for low-latency LPU inference.
  - `GROQ_KEY_POOL`: Key rotation pool for Groq.
  - `GROQ_MODEL`: Model slug (default: `qwen/qwen3.8-27b`).
  - `GROQ_FALLBACK_MODEL`: Secondary Groq slug (`openai/gpt-oss-120b`).
  - `GROQ_BASE_URL`: Groq OpenAI-compatible base URL.
  - `GEMINI_API_KEY`: Google Gemini API key used by `ClaimDecisionModel._call_gemini_adjudication`.
  - `GEMINI_KEY_POOL`: Key rotation pool for Gemini.
  - `GEMINI_OAUTH_TOKEN`: Optional OAuth token slot.
  - `GEMINI_MODEL`: Gemini model slug (`gemini-2.0-flash`).
  - `FIREWORKS_API_KEY`: Primary key for Fireworks AI provider fallback.
  - `FIREWORKS_KEY_POOL`: Key rotation pool for Fireworks AI.
  - `FIREWORKS_MODEL`: Fireworks model identifier.
  - `FIREWORKS_BASE_URL`: Fireworks API base URL.
  - `XAI_API_KEY`: Reserved key slot for xAI Grok.
  - `TOGETHER_API_KEY`: Reserved key slot for Together AI.
  - `DATABASE_PATH`: Relative SQLite database path (`database/claims_decision.db`).
  - `WEBAPP_HOST`: Uvicorn bind interface (`127.0.0.1`).
  - `WEBAPP_PORT`: Uvicorn bind port (`8001`).
  - `WEBAPP_DEBUG`: Boolean debug flag (`True`/`False`).

### 2. `.gitignore` (611 bytes · 54 lines)
- Excludes virtual environments (`.venv/`, `env/`), bytecode caches (`__pycache__/`, `*.pyc`), test artifacts (`.pytest_cache/`), secret files (`.env`, `.env.*` with exception for `!.env.example`), IDE directories (`.vscode/`, `.idea/`), build outputs (`build/`, `dist/`), SQLite journals (`*.db-journal`, `*.db-wal`), and submission packaging sandboxes (`submission/.build/`).

### 3. `Health Insurance Fraud Claims.xlsx` (886,099 bytes)
- **Role:** Immutable single-source-of-truth clinical claims dataset powering all models.
- **Dimensions:** 4,500 claims, 19 columns, 0 duplicate rows, 0 missing values.
- **Prevalence:** 4,230 Legitimate (94.0%) vs 270 Fraudulent (6.0%).
- **Schema & Distributions:**
  1. `ClaimID` (`str`, 4,500 unique): Primary key; excluded from model inputs to prevent memorization.
  2. `PatientID` (`str`, 4,500 unique): Patient identifier; excluded from model inputs.
  3. `ProviderID` (`str`, 4,500 unique): Provider identifier; excluded from model inputs.
  4. `ClaimAmount` (`float64`, range `[100.12, 9997.20]`, mean `5014.20`): Financial billing amount. Fraud mean is `$8,733.57` vs Legit mean `$4,776.80`. Retained as primary numeric feature; ablated in `no_amount` regime.
  5. `ClaimDate` (`datetime64`, `[2022-07-09, 2024-07-08]`): Engineered into `ClaimYear`, `ClaimMonth`, and `ClaimDayOfWeek`. Used for chronological split in `temporal` regime.
  6. `DiagnosisCode` (`str`, 4,495 unique): ICD-like diagnosis code; excluded from tabular matrices, parsed in Agent K rules.
  7. `ProcedureCode` (`str`, 4,495 unique): CPT-like procedure code; excluded from tabular matrices, parsed in Agent K rules.
  8. `PatientAge` (`int64`, range `[0, 99]`, mean `49.84`): Retained as numeric feature.
  9. `PatientGender` (`str`, 2 values: `F` [2,282], `M` [2,218]): One-hot encoded into 2 binary columns.
  10. `ProviderSpecialty` (`str`, 5 categories: `Pediatrics` [955], `Cardiology` [907], `Orthopedics` [893], `General Practice` [880], `Neurology` [865]): One-hot encoded into 5 binary columns.
  11. `ClaimStatus` (`str`, 3 categories: `Approved` [1,522], `Denied` [1,512], `Pending` [1,466]): **Strictly excluded** from all models as post-adjudication target leakage.
  12. `PatientIncome` (`float64`, range `[20006.87, 149957.52]`, mean `84384.28`): Annual patient income.
  13. `PatientMaritalStatus` (`str`, 4 categories: `Married` [1,181], `Widowed` [1,127], `Divorced` [1,101], `Single` [1,091]): One-hot encoded.
  14. `PatientEmploymentStatus` (`str`, 4 categories: `Employed` [1,188], `Unemployed` [1,141], `Student` [1,110], `Retired` [1,061]): One-hot encoded.
  15. `ProviderLocation` (`str`, 3,876 unique): High-cardinality location text; excluded.
  16. `ClaimType` (`str`, 4 categories: `Outpatient` [1,152], `Routine` [1,149], `Inpatient` [1,128], `Emergency` [1,071]): One-hot encoded.
  17. `ClaimSubmissionMethod` (`str`, 3 categories: `Paper` [1,544], `Phone` [1,495], `Online` [1,461]): One-hot encoded.
  18. `Cluster` (`int64`, values `0, 1, 2, 3`): Data partition cluster. **Cluster 1 holds 267 of 270 (98.9%) fraud claims** vs 833 legit. Retained in 29-feature baseline; ablated out in 28-feature intake and temporal regimes.
  19. `ClaimLegitimacy` (`str`, `Legitimate` [4,230], `Fraud` [270]): Ground-truth binary target (`Fraud -> 1`, `Legitimate -> 0`).

### 4. `Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf` (6,672 bytes)
- Original IIIT Dharwad academic course problem statement defining requirements for class imbalance handling, explainability, multi-agent evaluation, and research paper publication.

### 5. `documentation/index.html` (31,110 bytes · 544 lines)
- Master standalone HTML documentation viewer featuring real-time client-side search filtering (`filterNav()`), dark theme CSS design tokens, and categorized navigation links across all subsystems.

---

## SECTION 2: Approach 1 — Classical Machine Learning & Unified Research Hub (`Approch-1/`)

### Core Python Modules (`Approch-1/src/`)

1. **`src/config.py` (6,771 B · 163 L):**
   - Resolves filesystem paths (`APPROACH_ROOT`, `PROJECT_ROOT`, `RAW_DATA_PATH`, `DATABASE_PATH`).
   - Defines strict feature lists: `ID_COLUMNS`, `HIGH_CARDINALITY_COLUMNS`, `DATE_COLUMN`, `LEAKY_COLUMNS = ['ClaimStatus']`, `TARGET_COLUMN = 'ClaimLegitimacy'`.
   - `_provider_keys(provider_name)`: Resolves primary API keys and parses comma-separated fallback key pools for OpenRouter, Groq, Gemini, and Fireworks.

2. **`src/data_loader.py` (2,000 B · 59 L):**
   - `compute_file_hash(path) -> str`: Calculates SHA-256 digest of raw workbook to verify immutability.
   - `load_raw_dataset(path=None) -> Tuple[pd.DataFrame, Dict[str, Any]]`: Ingests `Health Insurance Fraud Claims.xlsx`. Validates 4,500 rows, 19 columns, 0 nulls, and calculates class prevalence (6.0%).

3. **`src/preprocessor.py` (13,639 B · 338 L):**
   - `build_date_features(df)`: Decomposes `ClaimDate` into numeric `ClaimYear`, `ClaimMonth`, and `ClaimDayOfWeek`.
   - `clean_and_prepare_features(df, drop_leaky=True)`: Strips ID columns, separates binary target `y`, and removes `ClaimStatus`.
   - `create_preprocessor(numeric_cols, categorical_cols) -> ColumnTransformer`: Constructs pipeline:
     - Numeric: `SimpleImputer(strategy='median')` -> `StandardScaler()`.
     - Categorical: `SimpleImputer(strategy='most_frequent')` -> `OneHotEncoder(handle_unknown='ignore', sparse_output=False)`.
   - `run_preprocessing_pipeline(...)`: Fits preprocessor on 70% train split, transforms validation (15%) and test (15%) splits, saves `preprocessor.joblib`, and writes `X_train.npy`, `X_val.npy`, `X_test.npy`, `y_train.npy`, `y_val.npy`, `y_test.npy`.
   - `transform_single_claim(claim_dict, preprocessor=None)`: Normalizes a single claim dictionary into a 29-dimensional scaled vector for live API inference.
   - `transform_batch_claims(claims_df, preprocessor=None)`: High-throughput batch feature matrix transformation.

4. **`src/feature_engineering.py`:**
   - Constructs financial ratio features (`claim_to_income_ratio`), specialty-specific billing deviations, and temporal frequency counts.

5. **`src/pipeline.py` (14,861 B · 325 L):**
   - `instantiate_model(model_name, **kwargs)`: Instantiates estimator classes with default class-weighted balance parameters ($w = 15.67$).
   - `run_training_pipeline(...)`: Iterates across all 6 models, tracks training loss curves, evaluates validation PR-AUC, and serializes trained models to `models/<name>.joblib`.

6. **`src/evaluation.py` (7,924 B · 195 L):**
   - `calculate_metrics(y_true, y_pred, y_prob=None, threshold=0.5)`: Computes Accuracy, Precision, Recall, F1, ROC-AUC, Average Precision (PR-AUC), and confusion matrix quadrants (TN, FP, FN, TP).
   - `find_optimal_threshold(y_true, y_prob, metric='f1')`: Analyzes Precision-Recall trade-offs across 1,000 threshold candidates to find the threshold maximizing F1.
   - `run_stratified_cross_validation(model, X, y, n_splits=5)`: 5-fold cross-validation returning mean and standard deviation.
   - Diagnostic plotting functions: `plot_confusion_matrix`, `plot_roc_curve`, `plot_pr_curve`, `plot_calibration_curves`.

7. **`src/xai.py` (6,527 B · 160 L):**
   - `compute_permutation_importance(model, X_val, y_val, feature_names)`: Measures decrease in ROC-AUC upon shuffling each feature.
   - `explain_single_claim(model, claim_vector, feature_names)`: Generates localized feature attributions using TreeSHAP for tree models and linear weight deviations for linear models.
   - `plot_xai_waterfall(explanation, output_path)`: Generates waterfall bar plot ranking top positive and negative risk factors for a specific claim.

8. **`src/decision_model.py` (31,113 B · 539 L):**
   - `ClaimDecisionModel`: Tier-2 LLM Clinical Adjudication Engine.
   - Provider cascade: OpenRouter -> Groq -> Gemini -> Fireworks -> Clinical Heuristic Fallback.
   - `evaluate_claim(claim_data, ml_prediction, explanation)`: Formats structured prompt containing claim details, ML risk score, and top XAI drivers; queries provider; repairs/extracts JSON; and returns structured clinical verdict (`APPROVED`, `FLAGGED_FOR_INVESTIGATION`, `ESCALATED_TO_SIU`).
   - `_clinical_heuristic_adjudication(claim_data, ml_prediction)`: Deterministic fallback engine when external cloud APIs are unavailable.
   - `is_free_openrouter_model(model_name)`: Enforces free-tier model policy.

9. **`src/agentic_engine.py` (50,883 B · 1,026 L):**
   - Autonomous 7-tool Agent K multi-stage forensic engine:
     1. `evaluate_intake_suite`: Calculates consensus probability across Random Forest, XGBoost, and neural intake models.
     2. `find_similar_historical_claims`: Runs k-NN search over historical database to find 5 closest precedents.
     3. `run_deterministic_fraud_rules`: Evaluates domain fraud heuristics (unbundling, extreme amount, specialty mismatch).
     4. `run_counterfactual_amount_check`: Perturbs `ClaimAmount` by ±25% and ±50% to test whether fraud prediction is driven solely by monetary amount.
     5. `fuse_agentic_signals`: Combines multi-model probabilities, rule penalties, and historical precedent risk into a unified calibrated score.
     6. `get_dl_laboratory_summary`: Retrieves real-time Deep Learning benchmark performance.
     7. `read_documentation_item`: Retrieves documentation markdown to ground LLM reasoning with domain rules.
   - `run_agentic_investigation(claim_dict, user, db_conn)`: Orchestrates 4-stage forensic workflow with millisecond latency logging.

10. **`src/auth_and_chat.py` (27,993 B · 592 L):**
    - Security engine implementing PBKDF2-HMAC-SHA256 password hashing (100,000 iterations, 16-byte random salt).
    - Session management issuing 64-character SHA-256 tokens stored in SQLite and transmitted via secure `HttpOnly` cookies.
    - Brute-force rate limiting with exponential backoff delays.
    - Endpoints: `api_register`, `api_login`, `api_demo_login`, `api_logout`, `api_me`, `api_my_history`, `api_indian_benchmark`, `api_talk_with_all_models` (Copilot chat).

11. **`src/database.py` (29,419 B · 644 L):**
    - SQLite persistence manager for `database/claims_decision.db`.
    - 6 Tables: `users`, `claims`, `evaluations`, `adjudication_audits`, `user_chat_logs`, `bills`.
    - Thread-safe connection pooling configured with WAL (Write-Ahead Logging) mode and busy timeout handling.

12. **`src/document_verifier.py` (11,105 B · 223 L):**
    - `DocumentVerifier`: Extracts text from PDF bills using `pypdf`/`pdfplumber`, parses itemized billing entries via regular expressions, and cross-checks claim amounts, provider IDs, and service dates against physical invoices.

13. **`src/billing_pdf_generator.py` (13,565 B · 260 L):**
    - `MedicalBillingPDF`: Uses `fpdf2`/ReportLab to generate synthetic hospital billing invoices with letterheads, itemized charges, and synthetic attending physician signatures.

14. **`src/dossier_generator.py` (13,351 B · 262 L):**
    - `generate_claim_dossier_pdf`: Generates multi-page PDF forensic dossier compiling claim intake data, ML prediction confidence, XAI waterfall chart, Agent K audit steps, and Tier-2 adjudication notes.

15. **`src/indian_agentic_seeder.py` (22,994 B · 477 L):**
    - Seeds the 50-case Indian synthetic clinical validation benchmark cohort (25 Legitimate / 25 Fraud) into `claims_decision.db` with matching PDF hospital bills in `database/benchmark_bills/`.

16. **`src/logger.py` (3,881 B · 91 L):**
    - Configures rotating file handlers and structured console formatters (`get_logger`, `get_webapp_logger`, `get_decision_logger`).

### Estimator Zoo (`Approch-1/src/models/`)
- `base_model.py` (`BaseFraudClassifier` ABC): Unified interface (`fit`, `predict`, `predict_proba`, `evaluate`, `save`, `load`).
- `logistic_regression.py` (`FraudLogisticRegression`): Scikit-learn Logistic Regression (`C=1.0`, `penalty='l2'`, `class_weight='balanced'`).
- `random_forest.py` (`FraudRandomForest`): Random Forest (`n_estimators=300`, `max_depth=12`, `class_weight='balanced'`). Test F1: `0.9756`, PR-AUC: `0.9989`.
- `gradient_boosting.py` (`FraudGradientBoosting`): HistGradientBoostingClassifier (`max_iter=150`, `learning_rate=0.08`, `class_weight='balanced'`). Test F1: `0.9500`.
- `xgboost_model.py` (`FraudXGBoost`): Overall project champion (`n_estimators=200`, `max_depth=6`, `learning_rate=0.05`, `scale_pos_weight=15.67`). Test Precision: `0.9756`, Recall: `1.0000`, F1: `0.9877`, PR-AUC: `1.0000`, ROC-AUC: `0.9999`.
- `svm_model.py` (`FraudSVM`): RBF-kernel Support Vector Machine with Platt scaling (`probability=True`, `class_weight='balanced'`). Test F1: `0.9302`.
- `deep_learning.py` (`FraudDenseMLP`): PyTorch 3-layer MLP bridge in Approach 1.

### Web Portal Architecture (`Approch-1/webapp/`)
- `app.py` (75,928 B · 1,675 L): FastAPI portal on port `:8001` serving 34 endpoints covering health checks, real-time predictions (`/api/predict`), simultaneous multi-model comparisons (`/api/predict/all`), Tier-2 adjudication (`/api/adjudicate`), Agent K investigations (`/api/agentic/investigate`), authentication, Copilot chat, document viewing, and PDF downloads.
- `static/app.js` (1,845 L): Client-side application logic.
- `static/styles.css` (1,418 L): Dark/light mode design system.
- `templates/index.html` (367 L): Master Jinja2 template.

---

## SECTION 3: Approach 2 — Tabular Deep Learning (`Approch-2-DL/`)

### Neural Scripts (`Approch-2-DL/scripts/`)

1. **`dl_common.py` (6,474 B · 173 L):**
   - `FraudDataset(torch.utils.data.Dataset)`: Tensors wrapper.
   - `MLP(nn.Module)`: Baseline 3-layer MLP (`29 -> 64 -> Dropout(0.2) -> 32 -> Dropout(0.2) -> 1`). 4,033 parameters.
   - `set_seed(seed=42)`: Sets deterministic seeds for Python, NumPy, and PyTorch (CPU and CUDA).
   - `load_frozen_contract`: Ingests Approach 1 preprocessed 29-feature arrays.
   - `calculate_metrics`: Computes accuracy, precision, recall, F1, ROC-AUC, PR-AUC, and latency.
   - `predict_probabilities`: Inference mode sigmoid evaluation.

2. **`submission_models.py` (1,282 B · 30 L):**
   - `ResidualBlock(nn.Module)`: Two `64 -> 64` linear layers with skip connection ($x + \text{block}(x)$).
   - `ResidualMLP(nn.Module)`: Input projection (`29 -> 64`) + 2 `ResidualBlock` layers + linear head. 18,625 parameters. Test F1: `0.8608`, PR-AUC: `0.9567`.
   - `CNN1D(nn.Module)`: 1D sequence formulation (`batch, 1, 29`) -> `Conv1d(1->8, k=3)` -> `Conv1d(8->16, k=3)` -> Flatten (464 dims) -> Dense 32 -> 1. 15,345 parameters. Test Recall: `1.0000`, F1: `0.9091`, PR-AUC: `0.9882`.
   - `make_model(name, input_dim)`: Factory function.

3. **`dl_advanced_models.py` (4,705 B · 117 L):**
   - `TabTransformer(nn.Module)`: Tabular transformer architecture. Linearly projects all 29 features to `embed_dim=32`, passes through 2-layer `TransformerEncoder` (`d_model=32`, `nhead=4`, `dim_feedforward=128`), flattens (`29 * 32 = 928`), and passes through MLP head. 72,705 parameters. **DL Champion**: Test Accuracy: `0.9881`, Recall: `1.0000`, F1: `0.9091`, PR-AUC: `0.9903`, ROC-AUC: `0.9993`.
   - `Autoencoder(nn.Module)`: Unsupervised anomaly detector. Encoder (`29 -> 32 -> 10`), Decoder (`10 -> 32 -> 29`). 2,633 parameters. Evaluates mean squared reconstruction error against calibrated validation threshold.

4. **`train_mlp.py` (5,384 B · 145 L):**
   - Baseline MLP training using `BCEWithLogitsLoss(pos_weight=14.67)` and AdamW (`lr=1e-3`, `weight_decay=1e-4`). Early stopping patience of 15 epochs on validation PR-AUC.

5. **`train_supervised.py` (6,452 B · 173 L):**
   - CLI training orchestrator for `ResidualMLP` and `CNN1D`.

6. **`train_advanced.py` (12,292 B · 318 L):**
   - Training pipeline for `TabTransformer` and `Autoencoder`.

7. **`evaluate_mlp.py` (6,228 B · 165 L):**
   - Test evaluation script across all neural checkpoints exporting `results/mlp_metrics.csv`.

---

## SECTION 4: Backend API Gateway (`backend/node-api/`)

### Gateway Architecture (`backend/node-api/src/`)

1. **`env.ts` (979 B · 29 L):**
   - Deterministic environment loader reading `backend/node-api/.env` and parent root `.env`.

2. **`server.ts` (1,829 B · 35 L):**
   - Express server listening on `:3000`. Configures CORS for `:5173`, parses JSON (10MB limit), and mounts routes.

3. **`routes/auth.ts` (16,881 B · 492 L):**
   - Dual-mode authentication gateway:
     - Primary Mode: Proxies login/register to Port 8001 and forwards `Set-Cookie` (`hf_session`) so the React frontend and Port 8001 share identical sessions.
     - Fallback Mode: When Port 8001 is offline, switches to an in-memory & file-backed store at `os.tmpdir()/iiitdwd_fraud_node_auth.json`. Uses Node `crypto.scryptSync` (64-byte derived keys), constant-time `crypto.timingSafeEqual`, and HMAC-SHA256 session tokens with 12-hour TTL.
   - Endpoints: `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/demo`, `POST /api/auth/logout`, `GET /api/auth/me`, `POST /api/auth/save-evaluation`, `GET /api/claims/my-history`.

4. **`routes/ml.ts` (14,883 B · 134 L):**
   - Protected inference proxy forwarding claims to ML Service (`:8000`).
   - Automatically logs authenticated evaluations.
   - Directly reads and serves empirical metrics from `Approch-1/evaluation/model_results.json` and Approach 2 metric JSONs.

5. **`routes/chat.ts` (9,472 B · 200+ L):**
   - Multi-model Copilot chat orchestrator. Proxies queries to Port 8001 when online; executes `buildOfflineConsensus` when offline, synthesizing answers grounded in verified benchmark metrics.

6. **`routes/health.ts` (164 B · 7 L):**
   - Serves `GET /api/health` returning readiness JSON.

7. **`agentic/predict.ts` (6,587 B · 150 L):**
   - Proxies claims to standalone Agentic service (`:8020`) with fallback rule execution.

8. **`shared/schemas.ts` (529 B · 24 L):**
   - Shared TypeScript interfaces: `ClaimInput`, `AuditStep`, `AgentResponse`.

---

## SECTION 5: Frontend Web Dashboard (`frontend/`)

### Application Architecture (`frontend/src/`)

1. **`main.tsx` & `App.tsx` (3,758 B · 112 L):**
   - DOM entry and navigation shell. Manages top tab state (`activeTab`) across all 9 feature views and displays real-time health indicator badges for `:3000`, `:8000`, `:8020`, and `:8001`.

2. **`types.ts` (2,316 B · 68 L):**
   - TypeScript interfaces for `DLPredictionRequest`, `DLPredictionResponse`, `AgenticResponse`, `MLMetricsRow`, and `DLMetrics`.

3. **Pages (`frontend/src/pages/` — 9 Feature Views):**
   - `HomePage.tsx` (8,822 B): Executive system overview, KPI cards, and architectural diagrams.
   - `ClassicalMLPage.tsx` (20,852 B): Classical ML studio with model selector, claim intake form, live fraud gauge, XAI waterfall chart, and benchmark table.
   - `DLPage.tsx` (19,823 B): Deep Learning studio with 5 architecture selectors, neural probability gauges, and interactive ROC/PR curves.
   - `AgenticPage.tsx` (25,171 B): Agent K / 6-agent dashboard displaying agent status cards, stage latencies, risk gauge, and audit log.
   - `DecisionPage.tsx` (22,447 B): Tier-2 Clinical Adjudication dashboard displaying LLM clinical rationale and SIU review routing.
   - `ChatPage.tsx` (19,556 B): Multi-model Copilot chat interface with debate and consensus modes.
   - `AuthPage.tsx` (18,512 B): Investigator login, demo login shortcut, registration, and saved evaluation history.
   - `ResearchPage.tsx` (37,903 B): Interactive IEEE research paper viewer with vector figures, methodology, and BibTeX citation export.
   - `HowToUsePage.tsx` (38,249 B): Step-by-step end-user manual and API documentation.

4. **Components & Submodules:**
   - `components/`: `AuthPanel.tsx`, `ExecutionLog.tsx` (live terminal latency logger), `Icons.tsx` (SVG icon library), `PipelinePreview.tsx`, `ThemeToggle.tsx`.
   - `agentic/`: `AgentCard.tsx`, `AuditTrail.tsx`, `ChatBox.tsx`, `ScoreGauge.tsx`, `AgenticDashboard.tsx`, `ClaimInputForm.tsx`, `agents.ts`.
   - `lib/`: `api.ts` (fetch client with credentials), `auth.ts`, `useApiHealth.ts`, `useScrollReveal.ts`, `useTheme.ts`.
   - `styles/`: Modular design system (`base.css`, `layout.css`, `forms.css`, `chat.css`, `responsive.css`).

---

## SECTION 6: ML Inference Microservice (`ml-service/`)

### Microservice Architecture (`ml-service/app/`)

1. **`main.py` (1,071 B · 35 L):**
   - FastAPI application factory on port `:8000`. Configures localhost CORS and registers routes. Lifespan handler verifies model file existence at boot.

2. **`schemas/claims.py` (2,835 B · 61 L):**
   - Strict Pydantic contracts:
     - `ClaimInput`: Configured with `extra="forbid"` and `allow_inf_nan=False`. Strictly validates the 11 required intake fields while accepting 7 optional metadata attributes (which are explicitly excluded from model tensors).
     - `PredictionResponse`: Standardized response returning `prediction`, `fraud_score`, `score_is_calibrated`, `feature_count`, and latency.

3. **`api/predictions.py` (2,922 B · 80 L):**
   - Endpoints: `POST /predict/classical`, `POST /predict/dl`, `POST /predict/batch`.

4. **`services/classical_service.py` (4,755 B · 119 L):**
   - Serves 6 classical models. Uses `@lru_cache` to cache preprocessor (`preprocessor.joblib`) and model estimators in memory. Transforms claims and extracts calibrated probabilities.

5. **`services/dl_service.py` (7,299 B · 191 L):**
   - Serves 5 PyTorch models (`MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`). Normalizes inputs using Approach 1 fitted preprocessor, converts to tensors, and runs forward passes under `torch.inference_mode()`.

6. **`services/mlp_service.py` (5,733 B · 145 L):**
   - Low-latency serving path for the baseline MLP with Platt probability calibration.

7. **`smoke_test.py` (1,402 B · 45 L):**
   - Automated integration test submitting test claims to verify status and probability bounds.

---

## SECTION 7: Standalone Submission Package & Browser Laboratory (`submission/`)

### Submission Architecture & Scripts (`submission/scripts/`)

1. **`common.py` (2,156 B · 63 L):**
   - Shared contract across 4 experimental regimes (`baseline`, `intake`, `no_amount`, `temporal`). Implements `metrics()` cross-validating confusion counts with assertions, `select_threshold()` tuning thresholds on validation F1, and `scores()` probability extraction.

2. **`run_pipeline.py` (6,419 B · 161 L):**
   - Full evaluation runner training all 8 models across all 4 experimental regimes (32 models total). Implements `neural_fit()` with AdamW and validation PR-AUC early stopping.

3. **`verify.py` (6,077 B · 145 L):**
   - Parity verification engine. Evaluates Python models and JavaScript `engine.mjs` against identical test claims, proving floating-point difference satisfies $\max |P_{\text{py}} - P_{\text{js}}| \le 4.42 \times 10^{-7}$.

4. **`export_browser.py` (4,696 B · 120 L):**
   - Exports trained Scikit-learn, XGBoost, and PyTorch model weights to JSON format for direct browser execution.

5. **`make_figures.py` (13,568 B · 310 L):**
   - Generates publication charts (ROC curves, PR curves, confusion matrices, risk drift plots) saved in `figures/`.

6. **`package_submission.py` (5,487 B · 135 L):**
   - Verifies deliverable integrity and builds `Submission_Package.zip` with SHA-256 checksums.

7. **`serve.py` (1,120 B · 30 L):**
   - Lightweight zero-dependency HTTP server bound to port `8080` serving the standalone browser laboratory.

8. **`build_documents.py` (18,450 B · 390 L):**
   - Builds `Project_Report.docx` and `Research_Paper.docx`.

9. **`build_all_approaches_ppt.py` (22,140 B · 450 L):**
   - Programmatically compiles the 28-slide widescreen academic presentation deck `Presentation.pptx`.

### Client-Side Engine (`submission/website/engine.mjs` — 43 Lines)
- Pure-JavaScript inference engine implementing:
  - `sigmoid(x)`
  - `linear(x, w, b)` (Logistic Regression)
  - `forest(x)` (Random Forest walking decision trees with `Math.fround` float32 casting)
  - `svm(x)` (Support Vector Machine RBF kernel $K(x, x') = \exp(-\gamma \|x - x'\|^2)$)
  - `hist(x)` (HistGradientBoosting additive trees)
  - `xgboost(x)` (XGBoost JSON decision tree walker)
  - `MLP(x)`, `ResidualMLP(x)` (residual blocks $v = \text{ReLU}(v + u)$), `CNN1D(x)` (1D convolutions)
  - `transform(claim, contract)` (Data preprocessor reproducing date extraction, standard scaling, and one-hot encoding).

### Official Deliverables (`submission/deliverables/`)
- `PROJECT_REPORT.pdf` & `Project_Report.docx`: 45-page comprehensive project report.
- `IEEE_RESEARCH_PAPER.pdf` & `Research_Paper.docx`: 10-page camera-ready IEEE conference research paper.
- `TECHNICAL_REPORT.pdf`: Executive technical summary.
- `Presentation.pptx`: 28-slide academic presentation deck.
- `Submission_Package.zip`: Offline standalone submission archive.
