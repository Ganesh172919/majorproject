# 02 · Approach 1: Classical ML, Clinical Decision Engine, Webapp & Paper (`Approch-1/`)

> **Scope:** Exhaustive per-file engineering reference for the largest subsystem in the workspace (`Approch-1/`). Covers **all `355` non-`.md` files**, all **relocated directory `README.md` files** (now preserved under [`documentation/readmes/Approch-1/`](../readmes/Approch-1/README.md)), and all **relocated non-README `.md` documentation files** under [`documentation/modules/Approch-1/`](../modules/Approch-1/).
>
> **Note on Directory Spelling:** The directory intentionally retains the historical repository spelling `Approch-1/` across all imports, FastAPI route mounts, checkpoint paths, and build scripts.

---

## 1. Subsystem File Count & Component Directory Summary

| Subdirectory | Non-`.md` Files | Relocated `.md` Files | Subsystem Highlights & Responsibilities |
|---|---:|---:|---|
| `Approch-1/` root | 4 | 3 (`1` README + `2` legacy) | `.env`, `.env.example`, `.gitignore`, `requirements.txt`; relocated `README.md`, `KEY_RESULTS.md`, `results.md` |
| `Approch-1/src/` | 16 | 1 README | Core ML pipeline, preprocessing, database engine, auth/chat service, DecisionModel, Agent K, Indian cohort seeder, XAI, PDF verifiers |
| `Approch-1/src/models/` | 8 | 1 README | `BaseFraudClassifier` ABC + 7 estimator implementations (`LogisticRegression`, `RandomForest`, `XGBoost`, `GradientBoosting`, `SVM`, `DenseMLP`, `__init__`) |
| `Approch-1/webapp/` | 12 | 3 READMEs | FastAPI portal (`app.py`, `1,675` L), Jinja2 interface (`templates/index.html`, `367` L), offline Tailwind CSS, Chart.js, FontAwesome static bundle (`6` files) |
| `Approch-1/scripts/` | 25 | 1 README | End-to-end training pipelines, cross-paradigm validations, concurrency stress tests, automated PDF/paper compilers, notebook generation & validation |
| `Approch-1/notebooks/` | 12 | 1 README | Seven verified research notebooks (`01`–`07_*.ipynb`) plus 5 legacy template notebooks |
| `Approch-1/data/` | 15 | 3 READMEs | `Health Insurance Fraud Claims.xlsx` copy, `feature_names.txt` (29 cols), `preprocessor.joblib`, 6 CSV exports, 6 pre-split `.npy` NumPy matrices |
| `Approch-1/models/` | 6 | 1 README | Serialized `.joblib` estimators for all 6 classical/tabular classifiers (`logistic_regression.joblib`, `random_forest.joblib`, etc.) |
| `Approch-1/database/` | 152 | 3 READMEs | SQLite database `claims_decision.db` (`3,309,568` B, 6 tables) + `100` core synthetic bills + `50` Indian synthetic bills + sample dossier PDF |
| `Approch-1/evaluation/` | 65 | 3 READMEs | `model_results.{csv,json}`, `cross_paradigm_validation.json`, `benchmark_comparison.json`, test reports, `33` eval PNGs + `10` EDA PNGs |
| `Approch-1/logs/` | 11 | 1 README | Execution logs (`server.log`, `pipeline.log`, `concurrency.log`, `validation.log`, `training_metrics.json`) |
| `Approch-1/paper/` | 27 | 2 READMEs | `IEEE_RESEARCH_PAPER.tex` (`524` L), `references.bib` (`178` L), `generate_paper_figures.py`, compiled `IEEE_RESEARCH_PAPER.pdf` (`10` pages) + `23` vector figures |
| `Approch-1/docs/` | 7 | 3 READMEs | Legacy documentation snapshot `full_documentation.html`, `archify/interactive.html`, `5` high-resolution architecture diagrams |
| `Approch-1/documentation/` | 1 | 3 READMEs | Compiled `APPROACH_1_TECHNICAL_REPORT.pdf` (`8` pages, `584,392` B) |
| **Total Subsystem** | **355** | **26** | **381 total files accounted for** |

---

## 2. Configuration, Dependencies & Environment Specifications

### `Approch-1/.env` (`3,832` bytes · Git-Ignored)
- **Role:** Runtime configuration file storing LLM credentials, rotation pools, model routing tags, and SQLite/FastAPI server bindings.
- **Security Posture:** Kept strictly out of version control via `.gitignore`. Zero literal secrets are logged or checked into repository files.
- **Declared Environment Variables (25 Keys):**
  1. `OPENROUTER_API_KEY`: Primary API key for OpenRouter cloud LLMs.
  2. `OPENROUTER_FALLBACK_KEY`: Secondary OpenRouter key for HTTP 429/auth failures.
  3. `OPENROUTER_KEY_POOL`: Comma-delimited list of backup keys for automated key rotation.
  4. `OPENROUTER_MODEL`: Model identifier slug (default: `openrouter/free`).
  5. `OPENROUTER_FALLBACK_MODEL`: Secondary free model slug (e.g., `nvidia/nemotron-3.5-lightning:free`).
  6. `OPENROUTER_BASE_URL`: OpenAI-compatible endpoint (`https://openrouter.ai/api/v1`).
  7. `GROQ_API_KEY`: Primary credential for ultra-low-latency Groq inference.
  8. `GROQ_KEY_POOL`: Rotation key pool for Groq.
  9. `GROQ_MODEL`: Model slug (e.g., `qwen/qwen3.8-27b`).
  10. `GROQ_FALLBACK_MODEL`: Secondary Groq model slug (e.g., `openai/gpt-oss-120b`).
  11. `GROQ_BASE_URL`: Base URL for Groq API.
  12. `GEMINI_API_KEY`: Google Gemini API key used by `_call_gemini_adjudication`.
  13. `GEMINI_KEY_POOL`: Key rotation pool for Gemini API.
  14. `GEMINI_OAUTH_TOKEN`: Optional Google OAuth token.
  15. `GEMINI_MODEL`: Gemini model slug (`gemini-2.0-flash`).
  16. `FIREWORKS_API_KEY`: Primary key for Fireworks AI provider fallback.
  17. `FIREWORKS_KEY_POOL`: Fireworks key rotation list.
  18. `FIREWORKS_MODEL`: Fireworks model identifier.
  19. `FIREWORKS_BASE_URL`: Fireworks API base URL.
  20. `XAI_API_KEY`: Reserved credential slot for xAI Grok.
  21. `TOGETHER_API_KEY`: Reserved credential slot for Together AI.
  22. `DATABASE_PATH`: Relative SQLite database path (`database/claims_decision.db`).
  23. `WEBAPP_HOST`: Uvicorn bind interface (`127.0.0.1`).
  24. `WEBAPP_PORT`: Uvicorn bind port (`8001`).
  25. `WEBAPP_DEBUG`: Boolean debug toggle (`True`/`False`).

### `Approch-1/.env.example` (`1,345` bytes · `35` lines)
- Sanitized template tracked in version control, providing safe placeholders and documented default values for local setup.

### `Approch-1/.gitignore` (`266` bytes · `20` lines)
- Excludes `.env`, `.env.*`, Python virtual environment folders (`.venv/`), compiled bytecode (`__pycache__/`, `*.pyc`), SQLite database state (`*.db`, `*.db-journal`, `*.db-wal`), test caches, and temporary files.

### `Approch-1/requirements.txt` (`1,036` bytes · `26` lines)
- Explicitly pins package dependencies: `pandas>=2.0`, `numpy>=1.24`, `openpyxl>=3.1`, `PyYAML>=6.0`, `scikit-learn>=1.3`, `joblib>=1.3`, `xgboost>=2.0`, `matplotlib>=3.7`, `seaborn>=0.12`, `fpdf2>=2.7`, `python-pptx>=0.6.23`, `reportlab>=4.0`, `torch>=2.0`, `fastapi>=0.100`, `uvicorn>=0.23`, `python-dotenv>=1.0`.

---

## 3. Core Source Package Architecture (`Approch-1/src/` — `16` Modules)

### `Approch-1/src/__init__.py` (`84` bytes · `4` lines)
- Initializer package marker exporting Approach 1 metadata.

### `Approch-1/src/config.py` (`6,771` bytes · `163` lines)
- **Role:** Central configuration, filesystem path resolution, and feature contract definition.
- **Key Path Constants:**
  - `APPROACH_ROOT`: Resolves `Approch-1` directory.
  - `PROJECT_ROOT`: Resolves project workspace root `mini-project`.
  - `RAW_DATA_PATH`: Points to `data/raw/Health Insurance Fraud Claims.xlsx`.
  - `PROCESSED_DATA_DIR`: `data/processed/`.
  - `MODELS_DIR`: `models/`.
  - `EVALUATION_DIR`: `evaluation/`.
  - `DATABASE_PATH`: Points to `database/claims_decision.db`.
  - `WEBAPP_DIR`: `webapp/`.
- **Feature Exclusion Lists & Contracts:**
  - `ID_COLUMNS = ['ClaimID', 'PatientID', 'ProviderID']`: Identifiers excluded to prevent memorization and target leakage.
  - `HIGH_CARDINALITY_COLUMNS = ['DiagnosisCode', 'ProcedureCode', 'ProviderLocation']`: String columns with excessive cardinality excluded from tabular matrices.
  - `DATE_COLUMN = 'ClaimDate'`: Timestamp engineered into numeric components (`ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`).
  - `LEAKY_COLUMNS = ['ClaimStatus']`: Excluded because `ClaimStatus` (Approved, Denied, Pending) represents post-adjudication outcomes, causing catastrophic leakage if included during training.
  - `TARGET_COLUMN = 'ClaimLegitimacy'`: Target label (`Fraud` = 1, `Legitimate` = 0).
- **Environment Helper:**
  - `_provider_keys(provider_name)`: Resolves primary keys and parses comma-separated rotation pools into deterministic key iterators.

### `Approch-1/src/data_loader.py` (`2,000` bytes · `59` lines)
- **Functions:**
  - `compute_file_hash(path) -> str`: Computes SHA-256 cryptographic digest of raw workbook to verify data immutability.
  - `load_raw_dataset(path=None) -> Tuple[pd.DataFrame, Dict[str, Any]]`: Reads `Health Insurance Fraud Claims.xlsx`. Validates row count (`4,500`), column count (`19`), zero null values, and target prevalence (`270` Fraud / `4,230` Legitimate = `6.0%`). Returns clean DataFrame and metadata dictionary.

### `Approch-1/src/preprocessor.py` (`13,639` bytes · `338` lines)
- **Role:** Implements data transformation, feature engineering, and Scikit-learn preprocessing pipelines.
- **Functions:**
  - `build_date_features(df: pd.DataFrame) -> pd.DataFrame`: Extracts `ClaimYear` (int), `ClaimMonth` (1–12), and `ClaimDayOfWeek` (0–6) from `ClaimDate`.
  - `clean_and_prepare_features(df: pd.DataFrame, drop_leaky: bool = True) -> Tuple[pd.DataFrame, pd.Series]`: Drops ID and high-cardinality columns, separates target `ClaimLegitimacy` into binary vector `y`, and optionally strips `LEAKY_COLUMNS`.
  - `create_preprocessor(numeric_cols, categorical_cols) -> ColumnTransformer`: Constructs a Scikit-learn `ColumnTransformer`:
    - Numeric features: `SimpleImputer(strategy='median')` -> `StandardScaler()`.
    - Categorical features: `SimpleImputer(strategy='most_frequent')` -> `OneHotEncoder(handle_unknown='ignore', sparse_output=False)`.
  - `run_preprocessing_pipeline(data_path=None, test_size=0.2, val_size=0.1, random_state=42) -> Dict[str, Any]`: Executes stratified 70/10/20 train/validation/test split, fits preprocessor on training data only, transforms splits into NumPy arrays, saves `preprocessor.joblib`, and writes `X_train.npy`, `X_val.npy`, `X_test.npy`, `y_train.npy`, `y_val.npy`, `y_test.npy`.
  - `transform_single_claim(claim_dict: Dict[str, Any], preprocessor=None) -> np.ndarray`: Converts a single claim JSON dictionary into a scaled, one-hot encoded 1D feature vector for real-time inference.
  - `transform_batch_claims(claims_df: pd.DataFrame, preprocessor=None) -> np.ndarray`: Batch transforms claims DataFrame.

### `Approch-1/src/feature_engineering.py`
- Generates interaction features, billing-to-income ratios, clinical risk indicators, and temporal frequency features for downstream tabular evaluation.

### `Approch-1/src/pipeline.py` (`14,861` bytes · `325` lines)
- **Role:** Orchestrates classical model instantiation, hyperparameter tuning, training, and model serialization.
- **Functions:**
  - `instantiate_model(model_name: str, **kwargs) -> BaseFraudClassifier`: Factory method instantiating classifier wrappers with default class-weighted balance parameters.
  - `run_training_pipeline(model_names=None, save_models=True) -> Dict[str, Any]`: Trains all 6 estimators across training splits, records validation losses and convergence metrics, saves trained estimators to `models/<name>.joblib`, and outputs `training_metrics.json`.

### `Approch-1/src/evaluation.py` (`7,924` bytes · `195` lines)
- **Role:** Rigorous model evaluation, threshold tuning, and diagnostic visualization plotting.
- **Functions:**
  - `calculate_metrics(y_true, y_pred, y_prob=None, threshold=0.5) -> Dict[str, float]`: Calculates Accuracy, Balanced Accuracy, Precision, Recall, F1-Score, Specificity, ROC-AUC, Average Precision (PR-AUC), Matthews Correlation Coefficient (MCC), and confusion matrix quadrants (TP, FP, TN, FN).
  - `find_optimal_threshold(y_true, y_prob, metric='f1') -> float`: Evaluates precision-recall trade-offs across 1,000 threshold candidates to locate optimal decision threshold maximizing F1 or custom clinical cost functions.
  - `run_stratified_cross_validation(model, X, y, n_splits=5) -> Dict[str, Any]`: Executes 5-fold stratified cross-validation reporting mean and standard deviation across all primary metrics.
  - `plot_confusion_matrix(cm, labels, output_path)`: Renders high-resolution confusion matrix heatmap.
  - `plot_roc_curve(y_true, y_prob, output_path)`: Plots ROC curve with diagonal reference.
  - `plot_pr_curve(y_true, y_prob, output_path)`: Plots Precision-Recall curve with no-skill baseline.
  - `plot_calibration_curves(models_dict, X_test, y_test, output_path)`: Generates reliability diagrams comparing predicted probabilities against empirical frequencies.

### `Approch-1/src/xai.py` (`6,527` bytes · `160` lines)
- **Role:** Explainable AI engine generating localized and global feature attribution.
- **Functions:**
  - `compute_permutation_importance(model, X_val, y_val, feature_names) -> pd.DataFrame`: Calculates permutation feature importance by measuring decrease in ROC-AUC upon feature shuffling.
  - `explain_single_claim(model, claim_vector, feature_names, background_data=None) -> Dict[str, Any]`: Computes feature-level risk contributions. For tree models, invokes TreeSHAP; for linear models, uses weight-times-deviation; for black-box models, applies localized perturbation.
  - `_optional_tree_shap(model, X)`: TreeSHAP accelerator.
  - `plot_xai_waterfall(explanation: Dict[str, Any], output_path: str)`: Generates waterfall bar plot ranking top positive and negative risk factors driving a specific claim prediction.

### `Approch-1/src/decision_model.py` (`31,113` bytes · `539` lines)
- **Role:** Tier-2 LLM Clinical Adjudication Engine providing automated, human-like investigation rationale for flagged claims.
- **Class `ClaimDecisionModel`:**
  - `__init__(self, primary_provider="openrouter", fallback_providers=None)`: Configures provider failover cascade (OpenRouter -> Groq -> Gemini -> Fireworks -> Local Rules).
  - `configured_providers(self) -> List[str]`: Lists active providers with verified API keys.
  - `evaluate_claim(self, claim_data: Dict[str, Any], ml_prediction: Dict[str, Any], explanation: Dict[str, Any]) -> Dict[str, Any]`: Submits structured prompt containing claim details, ML risk score, and top XAI drivers to LLM. Parses and validates returned JSON schema.
  - `_call_provider(self, provider: str, prompt: str) -> Optional[str]`: Dispatches prompt to specific provider endpoint with timeout and exponential backoff retry.
  - `_call_openrouter_adjudication(self, prompt: str)`: Queries OpenRouter API with key rotation across `OPENROUTER_KEY_POOL`.
  - `_call_groq_adjudication(self, prompt: str)`: Queries Groq low-latency API.
  - `_call_gemini_adjudication(self, prompt: str)`: Calls Google Gemini flash endpoint.
  - `_call_fireworks_adjudication(self, prompt: str)`: Calls Fireworks serverless endpoint.
  - `_extract_json_from_response(self, text: str) -> Dict[str, Any]`: Extracts and repairs JSON blocks enclosed in markdown code fences.
  - `_clinical_heuristic_adjudication(self, claim_data, ml_prediction) -> Dict[str, Any]`: Deterministic fallback adjudication engine when all external cloud APIs are unavailable or rate-limited. Produces standardized verdicts: `APPROVED`, `FLAGGED_FOR_INVESTIGATION`, or `ESCALATED_TO_SIU`.
- **Helpers:**
  - `is_free_openrouter_model(model_name: str) -> bool`: Checks if requested model belongs to verified free tier.
  - `validate_model_override(model_name: str) -> str`: Validates user-requested model override strings.
  - `list_openrouter_free_models() -> List[str]`: Enumerates supported zero-cost model slugs.

### `Approch-1/src/agentic_engine.py` (`50,883` bytes · `1,026` lines)
- **Role:** Autonomous 7-tool multi-stage Agent K investigation engine.
- **Autonomous Tools:**
  1. `evaluate_intake_suite(claim_dict, *, tree_only=False)`: Computes intake consensus probability across Random Forest, XGBoost, and neural intake models.
  2. `find_similar_historical_claims(claim_dict, k=5)`: Queries nearest-neighbor index over 4,500 historical claims to find precedents with similar clinical profiles.
  3. `run_deterministic_fraud_rules(claim_dict)`: Evaluates rule-based heuristic checks (billing disproportion, age-procedure anomaly, weekend emergency surge, duplicate billing flags).
  4. `run_counterfactual_amount_check(claim_dict, intake_suite)`: Executes sensitivity analysis by perturbing `ClaimAmount` across ±25% and ±50% to determine if risk is driven solely by financial amount.
  5. `fuse_agentic_signals(signals)`: Fuses multi-model probabilities, rule penalties, and historical precedent risk into a unified calibrated score.
  6. `get_dl_laboratory_summary()`: Retrieves real-time Deep Learning benchmark performance.
  7. `read_documentation_item(doc_key, max_chars=18000)`: Reads documentation catalog markdown files to ground agent reasoning with project domain rules.
- **Orchestration Function:**
  - `run_agentic_investigation(claim_dict, user=None, db_conn=None) -> Dict[str, Any]`: Sequences the 4-stage forensic workflow (Ingestion -> Evidence Gathering -> Signal Fusion -> Adjudication & Audit Logging), generating full audit logs with millisecond latency measurements.

### `Approch-1/src/auth_and_chat.py` (`27,993` bytes · `592` lines)
- **Role:** Authentication engine, PBKDF2 credential management, session management, and multi-model Copilot chat backend.
- **Pydantic Schemas:** `RegisterRequest`, `LoginRequest`, `ModelChatRequest`.
- **Security & Password Hashing:**
  - Uses PBKDF2-HMAC-SHA256 with 100,000 iterations and 16-byte cryptographically secure random salt.
  - Generates 64-character SHA-256 session tokens stored in SQLite and transmitted via secure `HttpOnly` cookies.
  - Implements brute-force protection tracking failed login attempts with exponential backoff delays.
- **FastAPI Endpoints:**
  - `api_register(req: RegisterRequest)`: Creates new clinician or fraud investigator accounts.
  - `api_login(req: LoginRequest)`: Authenticates user, sets `hf_session` cookie.
  - `api_demo_login()`: Instant single-click authentication for evaluation demonstrations.
  - `api_logout()`: Invalidates active session token.
  - `api_me()`: Returns current user profile and role permissions.
  - `api_my_history()`: Retrieves authenticated user's claim investigation audit history.
  - `api_indian_benchmark()`: Serves the 50-case Indian synthetic clinical validation benchmark.
  - `api_talk_with_all_models(req: ModelChatRequest)`: Multi-model Copilot chat endpoint querying multiple LLMs in parallel and assembling a structured consensus response.

### `Approch-1/src/database.py` (`29,419` bytes · `644` lines)
- **Role:** SQLite persistence layer managing `database/claims_decision.db`.
- **Database Tables Managed:**
  1. `users`: Stores investigator credentials (`id`, `username`, `email`, `password_hash`, `role`, `created_at`).
  2. `claims`: Stores parsed claims records with clinical metadata.
  3. `evaluations`: Stores model inference predictions, probabilities, and XAI feature attributions.
  4. `adjudication_audits`: Forensic audit trail of Tier-2 LLM adjudications and Agent K investigations.
  5. `user_chat_logs`: Conversation history from interactive Copilot chat sessions.
  6. `bills`: Itemized hospital invoices linked to claims for document verification.
- **Key Functions:**
  - `get_connection(db_path=None) -> sqlite3.Connection`: Returns thread-safe SQLite connection configured with WAL (Write-Ahead Logging) mode and busy timeouts.
  - `init_db(db_path=None)`: Idempotently creates database schema, triggers, and indices.
  - User management: `create_user`, `get_user_by_username`, `get_user_by_id`, `verify_password`.
  - Claims & Adjudication queries: `insert_claim`, `get_claim_by_id`, `log_adjudication`, `get_recent_claims`.

### `Approch-1/src/document_verifier.py` (`11,105` bytes · `223` lines)
- **Role:** Document intelligence and PDF bill verification engine.
- **Class `DocumentVerifier`:**
  - `extract_statement_text(pdf_path: str) -> str`: Extracts raw text and metadata from PDF bills using `pypdf`/`pdfplumber`.
  - `parse_statement_fields(raw_text: str) -> Dict[str, Any]`: Parses itemized hospital billing entries, patient names, dates of service, diagnosis codes, and line-item totals using regular expressions.
  - `verify_claim_against_document(claim_dict: Dict[str, Any], pdf_path: str) -> Dict[str, Any]`: Cross-checks claim amounts, provider IDs, and service dates between the electronic claim and the physical PDF invoice, flagging discrepancies (unbundling, upcoding, amount mismatch).

### `Approch-1/src/billing_pdf_generator.py` (`13,565` bytes · `260` lines)
- **Role:** Generates synthetic itemized hospital billing PDFs matching claims in the database.
- **Class `MedicalBillingPDF`:** Extends `fpdf2.FPDF`/ReportLab to produce institutional billing invoices with hospital letterheads, tax registration IDs, itemized diagnosis and procedure charges, and synthetic attending physician signatures.
- **Function `generate_billing_pdf(claim_dict, output_path)`**: Builds realistic PDF documents used to populate `database/benchmark_bills/`.

### `Approch-1/src/dossier_generator.py` (`13,351` bytes · `262` lines)
- **Function `generate_claim_dossier_pdf(claim_id, output_path)`**: Generates a comprehensive multi-page PDF forensic dossier compiling claim intake data, ML prediction confidence, XAI waterfall chart, Agent K audit steps, and Tier-2 adjudication notes into an executive summary report for Special Investigation Units (SIU).

### `Approch-1/src/indian_agentic_seeder.py` (`22,994` bytes · `477` lines)
- **Role:** Generates and seeds the 50-case Indian synthetic clinical validation benchmark cohort into `claims_decision.db`.
- **Functions:**
  - `_pick_indian_persona()`: Generates realistic Indian patient profiles, hospital names (e.g., Apollo, Fortis, Manipal), and regional clinical fee schedules.
  - `run_four_stage_agentic_audit(claim_dict)`: Runs Agent K multi-stage forensic audit on each case.
  - `seed_indian_agentic_cases()`: Seeds 25 legitimate and 25 fraudulent claims into the database, generating corresponding itemized PDF bills in `database/benchmark_bills/`.

### `Approch-1/src/logger.py` (`3,881` bytes · `91` lines)
- **Functions:**
  - `get_logger(name)`: Configures rotating file handlers and structured console formatters.
  - `get_webapp_logger()`: Dedicated logger for FastAPI webapp traffic.
  - `get_decision_logger()`: Audit logger for Tier-2 LLM decision traces.

---

## 4. Model Architecture Zoo (`Approch-1/src/models/` — `8` Modules)

### `Approch-1/src/models/__init__.py` (`815` bytes · `30` lines)
- Exports model classes and factory instantiation mappings.

### `Approch-1/src/models/base_model.py` (`21,844` bytes · `437` lines)
- **Role:** Abstract Base Class (`BaseFraudClassifier`) establishing a unified interface across all classifiers.
- **Abstract Methods:**
  - `fit(self, X, y)`: Fits estimator on training matrix `X` and binary label vector `y`.
  - `predict(self, X) -> np.ndarray`: Returns binary class predictions (0 or 1).
  - `predict_proba(self, X) -> np.ndarray`: Returns calibrated class probabilities `[P(Legitimate), P(Fraud)]`.
  - `save(self, filepath: str)`: Serializes trained estimator and metadata via `joblib`.
  - `load(self, filepath: str)`: Deserializes trained model checkpoint.
- **Concrete Utilities:**
  - `evaluate(self, X, y, threshold=0.5) -> Dict[str, float]`: Computes comprehensive validation metrics.
  - `get_params()`: Returns hyperparameter dictionary.

### `Approch-1/src/models/logistic_regression.py` (`9,708` bytes · `207` lines)
- **Class `FraudLogisticRegression(BaseFraudClassifier)`:**
  - Wraps `sklearn.linear_model.LogisticRegression`.
  - Default parameters: `C=1.0`, `penalty='l2'`, `solver='lbfgs'`, `class_weight='balanced'`, `max_iter=2000`, `random_state=42`.
  - Provides linear feature coefficients for explainability.

### `Approch-1/src/models/random_forest.py` (`10,541` bytes · `219` lines)
- **Class `FraudRandomForest(BaseFraudClassifier)`:**
  - Wraps `sklearn.ensemble.RandomForestClassifier`.
  - Default parameters: `n_estimators=300`, `max_depth=12`, `min_samples_split=5`, `class_weight='balanced'`, `n_jobs=-1`, `random_state=42`.
  - Provides MDI (Mean Decrease in Impurity) feature importances.

### `Approch-1/src/models/gradient_boosting.py` (`7,962` bytes · `173` lines)
- **Class `FraudGradientBoosting(BaseFraudClassifier)`:**
  - Wraps `sklearn.ensemble.HistGradientBoostingClassifier`.
  - Default parameters: `max_iter=150`, `learning_rate=0.08`, `class_weight='balanced'`, `random_state=42`.
  - Optimized for fast bin-based histogram splitting.

### `Approch-1/src/models/xgboost_model.py` (`10,228` bytes · `215` lines)
- **Class `FraudXGBoost(BaseFraudClassifier)`:**
  - Wraps `xgboost.XGBClassifier`.
  - Default parameters: `n_estimators=200`, `max_depth=6`, `learning_rate=0.05`, `scale_pos_weight=15.67` (calculated as `(4230/270)` to counter class imbalance), `eval_metric='logloss'`, `random_state=42`.

### `Approch-1/src/models/svm_model.py` (`7,695` bytes · `166` lines)
- **Class `FraudSVM(BaseFraudClassifier)`:**
  - Wraps `sklearn.svm.SVC`.
  - Default parameters: `C=1.0`, `kernel='rbf'`, `gamma='scale'`, `probability=True` (Platt scaling enabled for probability estimation), `class_weight='balanced'`, `random_state=42`.

### `Approch-1/src/models/deep_learning.py` (`10,337` bytes · `222` lines)
- **Class `FraudDenseMLP(BaseFraudClassifier)`:**
  - PyTorch multi-layer perceptron integrated directly into Approach 1.
  - Architecture: Input (29) -> Linear(128) -> BatchNorm -> ReLU -> Dropout(0.3) -> Linear(64) -> ReLU -> Dropout(0.2) -> Linear(1) -> Sigmoid.
  - Trained using `BCEWithLogitsLoss` with positive class weighting and Adam optimizer.

---

## 5. Web Portal Architecture (`Approch-1/webapp/` — `12` Files)

### `Approch-1/webapp/app.py` (`75,928` bytes · `1,675` lines)
- **Role:** High-performance FastAPI server providing the unified web portal on port `:8001`.
- **FastAPI Endpoints (34 Routes Exhaustively Documented):**
  1. `GET /`: Serves Jinja2 template `templates/index.html`.
  2. `GET /api/health`: Health status, database connection state, and loaded models check.
  3. `GET /api/diagnostics/requests`: Returns live rolling buffer of HTTP request diagnostics.
  4. `GET /api/decision/models`: Returns list of available Tier-2 LLM decision models.
  5. `GET /api/validation/latest`: Retrieves latest cross-paradigm evaluation summary.
  6. `GET /api/validation/evidence`: Downloads cross-paradigm validation evidence ZIP archive.
  7. `GET /api/deliverables/{artifact}`: Downloads specific project deliverables (reports, slides, papers).
  8. `GET /api/users`: Returns registered user list (admin/auditor view).
  9. `GET /api/claims/samples`: Returns pre-curated sample claims for instant UI testing.
  10. `GET /api/claims/recent`: Returns recently investigated claims from SQLite database.
  11. `GET /api/claims/{claim_id}`: Fetches complete claim record, features, and historical adjudication.
  12. `GET /api/claims/{claim_id}/log`: Fetches execution and audit log for a specific claim.
  13. `GET /api/benchmarks`: Returns tabular benchmark metrics across all 6 classical models.
  14. `GET /api/paper/pdf`: Downloads compiled `IEEE_RESEARCH_PAPER.pdf`.
  15. `GET /api/report/pdf`: Downloads compiled `APPROACH_1_TECHNICAL_REPORT.pdf`.
  16. `GET /api/paper/tex`: Downloads raw LaTeX source `IEEE_RESEARCH_PAPER.tex`.
  17. `GET /api/figures/{fig_name}`: Serves evaluation and EDA PNG figures.
  18. `GET /api/deep-learning/summary`: Returns Approach 2 Deep Learning evaluation summary.
  19. `GET /api/figures/dl/{fig_name}`: Serves Approach 2 neural loss and ROC figures.
  20. `GET /api/experiments/matrix`: Returns 4-regime comparison matrix (`baseline`, `intake`, `no_amount`, `temporal`).
  21. `POST /api/predict`: Real-time classical model inference endpoint (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`).
  22. `POST /api/predict/all`: Simultaneous multi-model inference comparing all estimators in parallel.
  23. `POST /api/adjudicate`: Triggers Tier-2 LLM clinical adjudication for a flagged claim.
  24. `POST /api/agentic/investigate`: Runs full 4-stage Agent K investigation.
  25. `POST /api/auth/register`: Investigator account creation.
  26. `POST /api/auth/login`: Account login with session cookie assignment.
  27. `POST /api/auth/demo`: Instant demo authentication.
  28. `POST /api/auth/logout`: Session termination.
  29. `GET /api/auth/me`: Current authenticated user profile.
  30. `GET /api/claims/my-history`: Personal investigation history for logged-in user.
  31. `POST /api/chat`: Multi-model Copilot chat interface endpoint.
  32. `GET /api/docs/catalog`: Lists project documentation catalog items.
  33. `GET /api/docs/{doc_key}`: Reads markdown documentation content dynamically.
  34. `GET /api/bills/{filename}`: Downloads or previews synthetic PDF bills from `database/benchmark_bills/`.

### Webapp Static Bundle (`Approch-1/webapp/static/`)
- `app.js` (`1,845` lines): Vanilla JavaScript client-side application handling tabs, real-time API fetches, Chart.js renderings, and interactive investigation flows.
- `styles.css` (`1,418` lines): Complete responsive stylesheet with dark/light mode CSS variables.
- Offline libraries: `chart.min.js`, `chartjs-plugin-datalabels.min.js`, `fontawesome.min.js`, `tailwind.min.css`.

### Webapp Templates (`Approch-1/webapp/templates/index.html` — `367` lines)
- Master Jinja2 single-page layout featuring navigation sidebar, live KPI cards, claims intake forms, XAI waterfall canvas, Agent K timeline, and Copilot chat modal.

---

## 6. Automation, Training & Verification Scripts (`Approch-1/scripts/` — `25` Scripts)

1. `run_full_pipeline.py` (`2,482` B · `52` lines): Executes full end-to-end pipeline: data loading, preprocessing, model training, evaluation, and report generation.
2. `train_all_models.py` (`5,762` B · `98` lines): Trains all 6 classical estimators and serializes `.joblib` checkpoints into `models/`.
3. `preprocess.py` (`4,444` B · `98` lines): CLI interface to run data splitting and save preprocessing artifacts.
4. `seed_database.py` (`6,625` B · `120` lines): Initializes `claims_decision.db`, creates tables, seeds users, and loads claims records.
5. `cross_paradigm_validation.py` (`25,520` B · `414` lines): Executes rigorous multi-paradigm validation comparing Classical ML, Deep Learning, and Agentic AI against identical test splits. Outputs `evaluation/cross_paradigm_validation.json`.
6. `stress_test_concurrency.py` (`11,717` B · `279` lines): Multi-threaded load test simulating concurrent clinicians querying inference and adjudication endpoints.
7. `test_webapp_comprehensive.py` (`26,287` B · `312` lines): Comprehensive Pytest suite covering all 34 FastAPI endpoints with mock database sessions.
8. `test_auth_and_chat.py` (`9,603` B · `181` lines): Unit and integration tests for PBKDF2 authentication, cookie handling, and chat endpoints.
9. `test_openrouter.py` (`17,402` B · `307` lines): Live smoke test testing OpenRouter key rotation, rate-limit recovery, and fallback models.
10. `test_enterprise_suite.py` (`3,782` B · `90` lines): Production readiness test suite verifying database integrity, file permissions, and API SLAs.
11. `test_live_server.py` (`20,605` B · `244` lines): Integration test executing live HTTP requests against running server on `:8001`.
12. `test_login_debug.py` (`852` B · `23` lines): Diagnostic utility testing password derivation and hash verification.
13. `run_webapp.py` (`733` B · `23` lines): Standalone launcher starting Uvicorn server targeting `webapp.app:app`.
14. `generate_paper_pdf.py` (`77,628` B · `1,318` lines): Automated Python script compiling IEEE research paper into PDF format using ReportLab/fpdf2 when LaTeX compilers are absent.
15. `generate_technical_report_pdf.py` (`5,519` B · `74` lines): Builds `documentation/APPROACH_1_TECHNICAL_REPORT.pdf`.
16. `generate_additional_visualizations.py` (`16,415` B · `341` lines): Renders supplementary high-resolution evaluation figures and calibration curves.
17. `eda_plots.py` (`3,761` B · `109` lines): Generates exploratory data analysis plots: class distribution, correlation heatmap, age vs amount scatter, specialty boxplots.
18. `comparison_plots.py` (`1,550` B · `36` lines): Generates comparative bar charts benchmarking models across Accuracy, F1, and ROC-AUC.
19. `error_analysis.py` (`2,931` B · `55` lines): Analyzes false positive and false negative claim profiles to identify model failure modes.
20. `create_notebooks.py` (`2,088` B · `42` lines): Programmatically constructs verified research Jupyter notebooks in `notebooks/`.
21. `verify_notebooks.py` (`2,926` B · `69` lines): Executes and validates all research notebooks using `nbconvert`/`ipykernel`.
22. `browser_verify_8001_hub.py` (`3,242` B · `76` lines): Headless browser smoke test validating web portal rendering on `:8001`.
23. `browser_verify_all_approaches.py` (`4,939` B · `109` lines): Automated browser test navigating across Classical, DL, and Agentic tabs.
24. `browser_verify_auth.py` (`6,766` B · `142` lines): Headless browser test verifying investigator login, session persistence, and logout.
25. `browser_verify_complete_suite.py` (`9,845` B · `181` lines): Full end-to-end browser regression test suite.

---

## 7. Research Notebooks (`Approch-1/notebooks/` — `12` Notebooks)

1. `01_data_loading_and_eda.ipynb`: Raw Excel data ingestion, schema inspection, missing value verification, target distribution visualization.
2. `02_feature_preprocessing.ipynb`: Date decomposition, ColumnTransformer verification, standard scaling, and one-hot encoding analysis.
3. `03_baseline_models.ipynb`: Training and baseline evaluation of Logistic Regression, Decision Tree, and Naive Bayes models.
4. `04_advanced_models.ipynb`: Hyperparameter optimization for Random Forest, XGBoost, and HistGradientBoosting classifiers.
5. `05_model_evaluation.ipynb`: ROC curves, Precision-Recall curves, confusion matrices, and optimal threshold tuning.
6. `06_xai_explainability.ipynb`: TreeSHAP computation, waterfall plots, and localized feature contribution analysis.
7. `07_decision_model.ipynb`: LLM Tier-2 clinical adjudication testing across OpenRouter, Groq, and Gemini.
8. `08_unexecuted_template_1.ipynb` through `12_unexecuted_template_5.ipynb`: Legacy exploration templates preserved for archival lineage.

---

## 8. Academic Deliverables, Paper & Technical Reports (`Approch-1/paper/`)

- `IEEE_RESEARCH_PAPER.tex` (`524` lines): Complete IEEE-format LaTeX conference research paper detailing fraud detection methodology, class imbalance mitigation, XAI integration, and multi-tier decision architectures.
- `references.bib` (`178` lines): Comprehensive BibTeX bibliography with citations covering healthcare fraud detection, machine learning, SHAP, and clinical AI.
- `IEEE_RESEARCH_PAPER.pdf` (`10` pages): Formatted, publication-ready compiled PDF.
- Figures in `paper/figures/`: 23 publication-quality vector charts (ROC curves, calibration plots, PR curves, architecture schematics).
- Technical Report: `documentation/APPROACH_1_TECHNICAL_REPORT.pdf` (`8` pages, `584,392` bytes) providing an executive technical summary.

---

## 9. Evaluation Artifacts & Benchmark Results (`Approch-1/evaluation/`)

- `model_results.json` & `model_results.csv`: Test set metrics across all 6 estimators.
- `cross_paradigm_validation.json`: Side-by-side benchmark comparison of Classical ML (XGBoost, RF), Deep Learning (ResidualMLP, CNN1D), and Agentic AI.
- Visualizations: 33 evaluation plots (`roc_curves.png`, `pr_curves.png`, `confusion_matrices.png`, `calibration_curves.png`, `feature_importance.png`, etc.) and 10 exploratory data analysis plots.

---

**Navigation:** [← 01 Root & Docs](01_ROOT_AND_DOCS_FILES.md) · [00 File Index](00_FILE_INDEX.md) · [03 Approach 2 DL →](03_APPROACH_2_FILES.md)
