# Frontend Application Pages (`frontend/src/pages/`)

## 1. Directory Overview

This directory contains the four primary view components of the React dashboard. Each page corresponds to a main tab in the top navigation bar.

---

## 2. File-by-File Technical Reference

### [`HomePage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/HomePage.tsx)
- **Role:** Executive platform overview and interactive landing dashboard.
- **Components & Features:**
  - **KPI Hero Grid:** Displays `11` learned model checkpoints, held-out claims (`675`), Best Approach 1 F1 (`XGBoost`), and `29` baseline features via `/api/results/cross-paradigm` (`heldout_675` & `balanced_100` cohorts).
  - **Approach Cards:** Three feature cards summarizing:
    1. *Classical Machine Learning (Approach 1):* Bagging and boosting algorithms with cost-sensitive thresholding.
    2. *Deep Learning Architectures (Approach 2):* PyTorch neural networks optimized for PR-AUC.
    3. *Agentic AI Orchestration (Approach 3):* `v0.2.0` 6-agent forensic chain-of-custody pipeline (`:8020` / `:3000` `requireAuth` fallback; `AgenticPage.tsx` subtitle copy still reads four events).
  - **Programmatic Navigation:** Implements `onNavigate(tab: string)` callbacks allowing one-click transitions to any approach.
  - **Architecture Diagram:** Renders an interactive SVG/HTML diagram illustrating the React $\rightarrow$ Node.js Gateway $\rightarrow$ Python FastAPI ML microservice data flow.

### [`ClassicalMLPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/ClassicalMLPage.tsx)
- **Role:** Interactive laboratory for the 6 fitted classical/tabular machine learning classifiers.
- **Components & Features:**
  - **Model Selector Dropdown:** Selects between `LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, and `DenseMLP` (also displays `score_is_calibrated` status alongside probability outputs).
  - **Interactive Claim Form:** Accepts inputs for `ClaimAmount`, `ClaimDate`, `PatientAge`, `PatientGender`, `ProviderSpecialty`, `PatientIncome`, `PatientMaritalStatus`, `PatientEmploymentStatus`, `ClaimType`, `ClaimSubmissionMethod`, and `Cluster`.
  - **Ground-Truth Preset Loaders:** Quick-fill buttons populating verified legitimate or fraudulent claims.
  - **Live Inference:** Dispatches payload to `POST /api/ml/predict?model=...` via Node.js Gateway.
  - **Score Visualization:** Renders `ScoreGauge` with color-coded risk bands (Low, Moderate, High, Critical) and classification badge (`Fraud` / `Legitimate`).
  - **Verified Benchmark Table:** Fetches verified test set metrics from `GET /api/results/ml`, rendering accuracy, precision, recall, F1, ROC-AUC, and PR-AUC.

### [`DLPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/DLPage.tsx)
- **Role:** Interactive laboratory for the 5 PyTorch deep learning architectures.
- **Components & Features:**
  - **Architecture Selector:** Switches between `MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, and `Autoencoder`.
  - **Model Benchmark Strip:** Displays test Accuracy, Precision, Recall, F1, PR-AUC, and ROC-AUC fetched dynamically from `GET /api/results/dl/all` (plus the 95th percentile validation threshold `0.1286` callout for `Autoencoder`).
  - **Live Inference Form:** Dispatches payload to `POST /api/dl/predict?model=...`.
  - **Autoencoder Anomaly Guide:** Specialized visual card explaining why the Autoencoder outputs an MSE reconstruction error rather than a probability, and discussing why unsupervised anomaly detection yields low PR-AUC (5.23%) on imbalanced healthcare fraud.
  - **Consolidated Metrics Matrix:** Dynamically fetches and displays metrics from `GET /api/results/dl/all`.

### [`AgenticPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/AgenticPage.tsx)
- **Role:** Multi-agent forensic claim audit console.
- **Components & Features:**
  - **Claim Submission Trigger:** Sends structured claim data to `POST /agentic/predict`.
  - **Live Stage Pipeline:** Renders four interactive `AgentCard` components (`ingestion`, `validation`, `risk-scorer`, `xai-explainer`) with dynamic spinning indicators and completion badges.
  - **Audit Timeline (`AuditTrail`):** Renders an immutable vertical timeline documenting timestamps, agent identifiers, validation statuses, and feature attribution weights.
  - **Fraud Auditor Copilot (`ChatBox`):** Conversational chat interface connecting to `POST /api/chat`, allowing adjusters to query clinical policies and explain risk factors.

> [!NOTE]
> **Latest Page Implementation Sync (Verified 2026-11-11):**
> - [`HomePage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/HomePage.tsx) (`75` lines) renders 4 approach navigation/portal cards (including a direct external link to the `:8001` combined Decision Support portal) and an interactive cohort selector (`heldout_675` vs. `balanced_100`) backed by `GET /api/results/cross-paradigm`.
> - [`ClassicalMLPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/ClassicalMLPage.tsx) (`378` lines) removed the offline simulated fallback and shows an explicit service-unavailable banner when Node/FastAPI endpoints are offline.
> - [`DLPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/DLPage.tsx) (`349` lines) reads `Autoencoder` validation threshold dynamically from `modelMetrics?.threshold` (`step="any"` on `PatientIncome`).
> - [`AgenticPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/AgenticPage.tsx) (`247` lines) displays the header subtitle `"Multi-Agent Clinical Adjudication Pipeline • IIIT Dharwad"`.
