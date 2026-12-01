# Technical Surface Coverage Matrix

**Date:** 2026-11-11  
**Project:** Health Insurance Fraud Intelligence Platform  
**Status:** 100% Target Coverage

---

## 1. HTTP Operations and Microservice Endpoints

| Service / Port | Method | Endpoint | Handler Symbol | Input Contract | Documented In |
|---|---|---|---|---|---|
| Node Gateway (`:3000`) | `GET` | `/api/health` | `healthRouter` | None | `docs/reference/api/gateway.md` |
| Node Gateway (`:3000`) | `POST` | `/api/auth/login` | `authRouter` (scrypt / SQLite) | `username`, `password` | `docs/reference/api/gateway.md` |
| Node Gateway (`:3000`) | `POST` | `/api/auth/logout` | `authRouter` | Session Cookie | `docs/reference/api/gateway.md` |
| Node Gateway (`:3000`) | `GET` | `/api/auth/me` | `authRouter` | Session Cookie | `docs/reference/api/gateway.md` |
| Node Gateway (`:3000`) | `POST` | `/api/dl/predict` | `mlRouter` -> Proxy to `:8000` | `ClaimInput` + `?model=` | `docs/reference/api/gateway.md` |
| Node Gateway (`:3000`) | `POST` | `/api/ml/predict` | `mlRouter` -> Proxy to `:8000` | `ClaimInput` + `?model=` | `docs/reference/api/gateway.md` |
| Node Gateway (`:3000`) | `GET` | `/api/results/dl/all` | `mlRouter` | None | `docs/reference/api/gateway.md` |
| Node Gateway (`:3000`) | `GET` | `/api/results/ml` | `mlRouter` | None | `docs/reference/api/gateway.md` |
| Node Gateway (`:3000`) | `GET` | `/api/results/cross-paradigm` | `mlRouter` | None | `docs/reference/api/gateway.md` |
| Node Gateway (`:3000`) | `POST` | `/api/chat` | `chatRouter` | `message`, `model` | `docs/reference/api/gateway.md` |
| Node Gateway (`:3000`) | `POST` | `/agentic/predict` | `agenticRouter` -> Proxy to `:8020` | `ClaimInput` (dual-case) | `docs/reference/api/gateway.md` |
| ML Service (`:8000`) | `GET` | `/health` | `health_router` | None | `docs/reference/api/ml-service.md` |
| ML Service (`:8000`) | `POST` | `/predict/ml` | `predict_ml_endpoint` | `ClaimInput`, query `model` | `docs/reference/api/ml-service.md` |
| ML Service (`:8000`) | `POST` | `/predict/dl` | `predict_dl_endpoint` | `ClaimInput`, query `model` | `docs/reference/api/ml-service.md` |
| ML Service (`:8000`) | `POST` | `/predict` | `predict_default` | `ClaimInput`, query `model` | `docs/reference/api/ml-service.md` |
| Agentic Service (`:8020`) | `GET` | `/health` | `health_check` | None | `docs/reference/api/agentic.md` |
| Agentic Service (`:8020`) | `POST` | `/agentic/predict/` | `predict_fraud` | `ClaimInput` (dual-case) | `docs/reference/api/agentic.md` |
| Approach 1 Hub (`:8001`) | `GET` | `/` | `index_page` | Jinja2 Template | `docs/reference/api/approach1-hub.md` |
| Approach 1 Hub (`:8001`) | `POST` | `/api/predict` | `predict_claim` | Multi-model input | `docs/reference/api/approach1-hub.md` |
| Approach 1 Hub (`:8001`) | `POST` | `/api/decision/custom` | `custom_decision` | Adjudication payload | `docs/reference/api/approach1-hub.md` |
| Approach 1 Hub (`:8001`) | `POST` | `/api/batch/evaluate` | `batch_evaluate` | Synthetic portfolio | `docs/reference/api/approach1-hub.md` |
| Approach 1 Hub (`:8001`) | `POST` | `/api/agentic/investigate` | `agent_k_investigate` | Claim payload | `docs/reference/api/approach1-hub.md` |
| Submission Lab (`:8080`) | `GET` | `/api/health` | `health` | None | `docs/reference/api/submission-lab.md` |
| Submission Lab (`:8080`) | `POST` | `/api/predict` | `predict` | `Request` (`scenario`, `model`) | `docs/reference/api/submission-lab.md` |

---

## 2. Environment Variables Coverage

| Variable Name | Component | Required / Default | Purpose | Documented In |
|---|---|---|---|---|
| `OPENROUTER_API_KEY` | Approach 1 / Node API | Required for Cloud LLM | Primary OpenRouter key | `docs/reference/configuration.md` |
| `OPENROUTER_FALLBACK_KEY` | Approach 1 | Optional | Key rotation secondary | `docs/reference/configuration.md` |
| `OPENROUTER_KEY_POOL` | Approach 1 | Optional | Comma-separated key pool | `docs/reference/configuration.md` |
| `OPENROUTER_MODEL` | Approach 1 | `openrouter/free` | Primary LLM slug | `docs/reference/configuration.md` |
| `OPENROUTER_FALLBACK_MODEL` | Approach 1 | `nvidia/nemotron-3.5-lightning:free` | Fallback LLM slug | `docs/reference/configuration.md` |
| `OPENROUTER_BASE_URL` | Approach 1 | `https://openrouter.ai/api/v1` | OpenRouter endpoint | `docs/reference/configuration.md` |
| `GROQ_API_KEY` | Approach 1 | Optional | Groq LPU inference key | `docs/reference/configuration.md` |
| `GROQ_MODEL` | Approach 1 | `qwen/qwen3.8-27b` | Groq model slug | `docs/reference/configuration.md` |
| `GEMINI_API_KEY` | Approach 1 / Node API | Optional | Google Gemini key | `docs/reference/configuration.md` |
| `GEMINI_MODEL` | Approach 1 | `gemini-2.0-flash` | Gemini model slug | `docs/reference/configuration.md` |
| `FIREWORKS_API_KEY` | Approach 1 | Optional | Fireworks AI key | `docs/reference/configuration.md` |
| `FIREWORKS_MODEL` | Approach 1 | Optional | Fireworks model slug | `docs/reference/configuration.md` |
| `DATABASE_PATH` | Approach 1 | `database/claims_decision.db` | Relative SQLite path | `docs/reference/configuration.md` |
| `WEBAPP_HOST` | Approach 1 | `127.0.0.1` | Bind interface | `docs/reference/configuration.md` |
| `WEBAPP_PORT` | Approach 1 | `8001` | Bind port | `docs/reference/configuration.md` |
| `WEBAPP_DEBUG` | Approach 1 | `False` | Debug mode toggle | `docs/reference/configuration.md` |
| `ENABLE_DEMO_LOGIN` | Approach 1 | `true` | Allows instant demo logins | `docs/reference/configuration.md` |
| `PORT` | Node Gateway | `3000` | Gateway bind port | `docs/reference/configuration.md` |
| `ML_SERVICE_URL` | Node Gateway | `http://127.0.0.1:8000` | Upstream ML service URL | `docs/reference/configuration.md` |
| `UNIFIED_WEBAPP_URL` | Node Gateway | `http://127.0.0.1:8001` | Upstream Approach 1 URL | `docs/reference/configuration.md` |
| `AGENTIC_SERVICE_URL` | Node Gateway | `http://127.0.0.1:8020` | Upstream Agentic URL | `docs/reference/configuration.md` |
| `SESSION_SECRET` | Node Gateway | Dev default secret | Scrypt session HMAC key | `docs/reference/configuration.md` |
| `AGENTIC_HOST` | Approach 3 | `127.0.0.1` | Bind interface | `docs/reference/configuration.md` |
| `AGENTIC_PORT` | Approach 3 | `8020` | Bind port | `docs/reference/configuration.md` |

---

## 3. Database Schema and Persistence Entities

| Entity / Table | Datastore | File Reference | Primary Columns / Fields | Documented In |
|---|---|---|---|---|
| `claims_audit` | SQLite (`claims_decision.db`) | `Approch-1/src/database.py` | `id`, `claim_id`, `patient_id`, `provider_id`, `claim_amount`, `verdict`, `fraud_score`, `llm_reasoning`, `created_at` | `docs/reference/database.md` |
| `user_accounts` | SQLite (`claims_decision.db`) | `Approch-1/src/database.py` | `id`, `username`, `password_hash`, `salt`, `role`, `created_at` | `docs/reference/database.md` |
| `benchmark_cases` | SQLite (`claims_decision.db`) | `Approch-1/src/database.py` | `id`, `case_code`, `claim_data_json`, `ground_truth_label`, `specialty`, `bill_pdf_path` | `docs/reference/database.md` |
| `users` | Node JSON Fallback Store | `backend/node-api/src/routes/auth.ts` | `id`, `username`, `email`, `full_name`, `role`, `password_hash`, `created_at` | `docs/reference/database.md` |
| `evaluations` | Node JSON Fallback Store | `backend/node-api/src/routes/auth.ts` | `id`, `username`, `paradigm`, `model_name`, `prediction`, `fraud_score`, `created_at` | `docs/reference/database.md` |

---

## 4. Models and Estimators

| Paradigm | Model Name | Framework | Checkpoint Location | Key Metrics ($F_1$ / ROC-AUC) | Documented In |
|---|---|---|---|---|---|
| Classical ML | XGBoost | Scikit-learn / XGBoost | `Approch-1/models/xgboost.joblib` | $F_1 = 0.9877$ / $0.9999$ | `docs/records/model-cards/classical-xgboost.md` |
| Classical ML | Random Forest | Scikit-learn | `Approch-1/models/random_forest.joblib` | $F_1 = 0.9756$ / $0.9998$ | `docs/records/model-cards/classical-randomforest.md` |
| Classical ML | HistGradientBoosting | Scikit-learn | `Approch-1/models/hist_gradient_boosting.joblib` | $F_1 = 0.9500$ / $0.9976$ | `docs/records/model-cards/classical-histgradientboosting.md` |
| Classical ML | DenseMLP | Scikit-learn | `Approch-1/models/dense_mlp.joblib` | $F_1 = 0.9412$ / $0.9965$ | `docs/records/model-cards/classical-densemlp.md` |
| Classical ML | Support Vector Machine | Scikit-learn | `Approch-1/models/svm.joblib` | $F_1 = 0.9302$ / $0.9950$ | `docs/records/model-cards/classical-svm.md` |
| Classical ML | Logistic Regression | Scikit-learn | `Approch-1/models/logistic_regression.joblib` | $F_1 = 0.9091$ / $0.9912$ | `docs/records/model-cards/classical-logisticregression.md` |
| Deep Learning | TabTransformer | PyTorch 2.0+ | `Approch-2-DL/models/tabtransformer.pt` | $F_1 = 0.9091$ / $0.9934$ | `docs/records/model-cards/dl-tabtransformer.md` |
| Deep Learning | CNN1D | PyTorch 2.0+ | `Approch-2-DL/models/cnn1d.pt` | $F_1 = 0.9091$ / $0.9921$ | `docs/records/model-cards/dl-cnn1d.md` |
| Deep Learning | ResidualMLP | PyTorch 2.0+ | `Approch-2-DL/models/residualmlp.pt` | $F_1 = 0.8889$ / $0.9890$ | `docs/records/model-cards/dl-residualmlp.md` |
| Deep Learning | PyTorch MLP | PyTorch 2.0+ | `Approch-2-DL/models/mlp.pt` | $F_1 = 0.8696$ / $0.9855$ | `docs/records/model-cards/dl-mlp.md` |
| Deep Learning | Autoencoder | PyTorch 2.0+ | `Approch-2-DL/models/autoencoder.pt` | Unsupervised anomaly ($F_1 = 0.0299$) | `docs/records/model-cards/dl-autoencoder.md` |
| Agentic AI | Agent K (7-Tool Consensus) | Python / NetworkX | `Approch-1/src/agent_k/` | $F_1 = 0.9756$ / $0.9995$ | `docs/records/model-cards/agent-k.md` |
| Agentic AI | 6-Agent Deterministic Chain | Python / FastAPI | `Approach-3-Agentic-AI/` | Exact clinical XAI bounds | `docs/records/model-cards/approach3-chain.md` |
| Decision Model | OpenRouter Nemotron / Fallback | OpenRouter / Gemini | Cloud API + Embedded Rules | Clinical triage & consensus | `docs/records/model-cards/decision-model.md` |

**Evidence:**
- `Approch-1/src/`
- `Approch-2-DL/scripts/`
- `Approach-3-Agentic-AI/app/`
- `backend/node-api/src/`
- `ml-service/app/`

---

## 5. Technical Surface Documentation Ledger (Enhanced 2026-11-11)

This section catalogs all technical documentation files created or enhanced during the production documentation pass, ensuring 100% specification coverage without deleting or altering any baseline documents.

| File Path | Quadrant | Technical Area Covered | Status |
|---|---|---|---|
| `docs/records/model-cards/classical-randomforest.md` | record | Bagging ensemble (300 trees), OOB score, epistemic uncertainty | Complete |
| `docs/records/model-cards/classical-histgradientboosting.md` | record | Histogram-binned gradient boosted decision trees | Complete |
| `docs/records/model-cards/classical-densemlp.md` | record | Multi-layer perceptron (scikit-learn implementation) | Complete |
| `docs/records/model-cards/classical-svm.md` | record | Support Vector Classifier with RBF kernel and Platt scaling | Complete |
| `docs/records/model-cards/classical-logisticregression.md` | record | L2-regularized logistic regression baseline with odds ratios | Complete |
| `docs/records/model-cards/dl-cnn1d.md` | record | 1D Convolutional Neural Network tabular sequence classifier | Complete |
| `docs/records/model-cards/dl-residualmlp.md` | record | Deep residual Multi-Layer Perceptron with skip connections | Complete |
| `docs/records/model-cards/dl-mlp.md` | record | PyTorch 2-layer tabular feed-forward neural baseline | Complete |
| `docs/records/model-cards/approach3-chain.md` | record | Approach 3 6-agent sequential forensic pipeline & rulebook | Complete |
| `docs/records/model-cards/decision-model.md` | record | Dual-mode LLM adjudication and heuristic circuit-breaker | Complete |
| `docs/records/decisions/0007-llm-provider-cascade-with-local-fallback.md` | record | ADR: Multi-provider LLM failover and deterministic fallback | Complete |
| `docs/records/decisions/0008-react19-vite-spa-frontend.md` | record | ADR: React 19 + Vite + TypeScript zero-error dashboard | Complete |
| `docs/records/decisions/0009-scrypt-dual-auth-no-jwt.md` | record | ADR: Scrypt session cookies and SQLite/JSON dual-store | Complete |
| `docs/records/decisions/0010-smote-class-imbalance-strategy.md` | record | ADR: Cost-sensitive loss weighting ($w = 15.67$) | Complete |
| `docs/reference/api/submission-lab.md` | reference | API reference for standalone submission lab on port :8080 | Complete |
| `docs/reference/ai/prompts.md` | reference | Formal prompt registry, allowlisted variables, injection defenses | Complete |
| `docs/reference/ai/evaluation-metrics.md` | reference | Definitions of Precision, Recall, F1, PR-AUC, ROC-AUC, Brier score | Complete |
| `docs/records/evaluations/evaluation-plan.md` | record | Golden dataset specification, test partitioning, red-team checks | Complete |
| `docs/reference/slo.md` | reference | Proposed SLIs, SLO targets, error budget policies, burn alerts | Complete |
| `docs/reference/environments.md` | reference | Dev, demonstration (viva), and submission environment maps | Complete |
| `docs/reference/permissions.md` | reference | RBAC matrix (`admin`, `claims_adjuster`, `demo_user`) | Complete |
| `docs/explanation/concepts/domain-model.md` | explanation | Healthcare claims lifecycle, fraud typologies, rule mathematics | Complete |
| `docs/explanation/security/trust-boundaries.md` | explanation | Network trust boundaries, CORS lockdown, secrets isolation | Complete |
| `docs/reference/glossary-supplement.md` | reference | Terminology supplement for advanced ML and fraud concepts | Complete |
