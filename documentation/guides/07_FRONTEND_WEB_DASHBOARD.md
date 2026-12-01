# Frontend Web Dashboard Architecture (React + TypeScript)

## 1. Architectural Philosophy and Technology Stack

The frontend application provides a modern, responsive single-page dashboard for investigating healthcare insurance fraud claims across all three research approaches.
- **Technology Stack:** React 18, Vite 5, TypeScript 5, Custom Component & CSS Design System
- **Working Directory:** `frontend/`
- **Default Port:** `5173`
- **Vite Proxy:** Binds dev server to `127.0.0.1:5173` and configures transparent proxying of `/api` and `/agentic` to the Node.js API Gateway (`http://127.0.0.1:3000`).

```mermaid
flowchart TD
    App["App.tsx (Main Shell & 7-Tab Navigation Header)"]

    subgraph Pages
        HomePage["HomePage.tsx<br/>(Platform KPIs, Approach Cards, Cross-Paradigm Table)"]
        ClassicalPage["ClassicalMLPage.tsx<br/>(6 Models incl. DenseMLP, Presets, Form, Benchmarks)"]
        DLPage["DLPage.tsx<br/>(5 PyTorch Neural Architectures, Autoencoder Guide, Presets)"]
        AgenticPage["AgenticPage.tsx<br/>(6-Agent Chain & Agent K 7-Tool Autonomous Deep-Dive)"]
        DecisionPage["DecisionPage.tsx<br/>(Tier-2 LLM Reasoning, XAI Waterfall, 6-Model Telemetry)"]
        ResearchPage["ResearchPage.tsx<br/>(IEEE Paper PDF, 61 Viva Q&A, Logbook, Batch Triage, Bills)"]
        AuthPage["AuthPage.tsx<br/>(Session Management, User Switching, Persistent Audit Trail)"]
    end

    subgraph Shared Components
        Icons["Icons.tsx (SVG Icon Library)"]
        ScoreGauge["ScoreGauge.tsx (Risk Visualizer)"]
        AuditTrail["AuditTrail.tsx (Timeline Visualizer)"]
        AgentCard["AgentCard.tsx (Stage Card)"]
        ChatBox["ChatBox.tsx (Auditor AI Assistant)"]
        PipelinePreview["PipelinePreview.tsx (Flowchart)"]
        ThemeToggle["ThemeToggle.tsx (Light/Dark Toggle)"]
        ExecutionLog["ExecutionLog.tsx (Fetch IST Request Log)"]
        AuthPanel["AuthPanel.tsx (Header Auth Pill & Status)"]
    end

    App --> HomePage
    App --> ClassicalPage
    App --> DLPage
    App --> AgenticPage
    App --> DecisionPage
    App --> ResearchPage
    App --> AuthPage
    App --> ExecutionLog
    App --> ChatBox
```

---

## 2. Shell Layout and State Management (`src/App.tsx`)

The main application shell defines a persistent top navigation bar and unified 7-tab router:
```typescript
type Tab = "home" | "classical" | "dl" | "agentic" | "decision" | "research" | "auth"

const TABS: { id: Tab; label: string }[] = [
  { id: "home",      label: "Overview" },
  { id: "classical", label: "Classical ML" },
  { id: "dl",        label: "Deep Learning" },
  { id: "agentic",   label: "Agentic AI" },
  { id: "decision",  label: "Decision Model" },
  { id: "research",  label: "Research & Viva" },
  { id: "auth",      label: "Auth / History" },
]
```
- **Branding Header:** Displays `<img className="logo-icon" src={projectMark} alt="Claim Fraud Lab" width="40" height="40" />` (importing [`Approch-1/webapp/static/project-mark.svg`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/static/project-mark.svg)) alongside `"Fraud Intelligence · Mini-Project 2 · 2026"`, and mounts [`ExecutionLog`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ExecutionLog.tsx) below the active tab view.
- **Dynamic View Swapping:** Renders the active tab component dynamically without full page reloads, preserving client state.
- **Accessibility:** Implements proper ARIA tab navigation attributes (`role="tab"`, `aria-current="page"`).

---

## 3. Detailed Page Breakdown

### 1. Platform Overview (`src/pages/HomePage.tsx`)
- **Executive KPIs & Benchmark Cohort Table:** Displays `11` learned model checkpoints, `675` held-out claims, Best Approach 1 F1 (`XGBoost`), and `29` baseline features, plus an interactive cohort selector (`heldout_675` vs `balanced_100`) fed by `GET /api/results/cross-paradigm`, a direct Decision Support link to `http://127.0.0.1:8001`, and the global [`ExecutionLog`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ExecutionLog.tsx) widget (`38` lines, wrapping `window.fetch` to display the last `8` of up to `30` IST `Asia/Kolkata` timing entries without storing request bodies, query strings, cookies, or credentials).
- **Interactive Approach Cards:** Feature cards providing high-level technical summaries of Classical ML, Deep Learning, and Agentic AI, with direct programmatic navigation to each respective tab.
- **Architecture Diagram:** Renders a high-level flowchart depicting the React $\rightarrow$ Node $\rightarrow$ FastAPI processing chain.

### 2. Classical Machine Learning Portal (`src/pages/ClassicalMLPage.tsx`)
- **Model Selector:** Dropdown menu supporting all 6 classical/tabular classifiers (`LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, `DenseMLP`) with `score_is_calibrated` indicator. Client-side simulated fallback scores were removed so offline/validation failures surface explicit error messages (`typeof data?.detail === 'string'` or service unavailable notice).
- **Interactive Claims Form:** Permits entry of claim amount, patient age, income, submission method, provider specialty, and claim type.
- **Preset Buttons:** Provides quick-fill buttons loading ground-truth samples:
  - *Sample A (Legitimate):* Routine office consultation, legitimate billing pattern.
  - *Sample B (Fraudulent):* Inpatient emergency claim with anomalous financial amount.
- **Live Inference:** Dispatches `POST /api/ml/predict?model=...`, rendering a dynamic risk gauge and classification badge (`Fraud` / `Legitimate`).
- **Verified Benchmark Table:** Fetches and displays empirical test metrics (Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC) from `/api/results/ml`.

### 3. Deep Learning Laboratory (`src/pages/DLPage.tsx`)
- **Architecture Selector:** Switches between `MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, and `Autoencoder`. Uses `step="any"` on `PatientIncome`, formats structured API validation `detail` objects clearly, and displays the dynamic fitted `Autoencoder` validation threshold alongside `score_is_calibrated`.
- **Dynamic Architecture Banner:** Shows parameter count, best training epoch, and primary metric (PR-AUC).
- **Autoencoder Educational Note:** Informs auditors that the Autoencoder is an unsupervised anomaly detector whose score represents mean squared reconstruction error rather than a calibrated probability.
- **Consolidated Metrics:** Dynamically fetches and renders metrics from `/api/results/dl/all`.

### 4. Agentic AI Adjudication Console (`src/pages/AgenticPage.tsx`)
- **Dual Pipeline Modes:**
  - *Mode 1 (Standard 6-Agent Chain):* Dispatches `POST /agentic/predict` to the Approach 3 FastAPI microservice (`:8020`), visualizing the 6 sequential specialist agents (`Ingestion` → `Validation` → `Risk Scorer` → `XAI Explainer` → `Decision Policy` → `Audit`) with exact additive rule points, millisecond latencies, and review route recommendations.
  - *Mode 2 (Agent K Autonomous Deep-Dive):* Dispatches `POST /api/agentic/investigate` to execute Agent K's 7-tool diagnostic graph (`validate_fields`, `score_baseline_models`, `score_intake_models`, `evaluate_clinical_rules`, `query_historical_training_knn`, `compare_models`, `counterfactual_amount_check`), generating reflective counterfactual sensitivity deltas, training-only $k$-nearest neighbor similar claims with ground truth labels, and formal SIU routing.
- **Clinical Intake Presets:** 1-click test buttons for routine cardiology checkups, high-value inpatient surgeries, pediatric adult discrepancies, and low-income emergency spikes.

### 5. Tier-2 Decision Intelligence Console (`src/pages/DecisionPage.tsx`)
- **Multi-Provider Reasoning Hub:** Connects to OpenRouter free models (`meta-llama/llama-3.3-70b-instruct:free`, `google/gemma-2-9b-it:free`, etc.), Google Gemini 3.5 Flash-Lite, Groq, and deterministic Clinical Heuristic Decision Rules.
- **Live Adjudication Verdict Badge:** Color-coded clinical verdicts (`APPROVED`, `INVESTIGATE`, `ESCALATED_TO_SIU`) accompanied by clinical reasoning justifications and recommended audit actions.
- **Directional XAI Attribution Waterfall:** Renders exact positive and negative feature contribution bars relative to the training cohort baseline.
- **Simultaneous 6-Model Verification Telemetry:** Side-by-side consensus matrix displaying individual risk scores and predictions across all 6 Approach 1 and Approach 2 checkpoints.

### 6. Academic Research & Technical Defense Hub (`src/pages/ResearchPage.tsx`)
- **Official Deliverables & Downloads:** Direct download buttons for the 10-page IEEE Conference Paper (`/api/paper/pdf`), IIIT Dharwad Project Report (`/api/report/pdf`), and Complete Verifiable Master Archive (`/api/package/zip`, 23.25 MB).
- **Viva-Voce Question Bank (61 Q&As):** Searchable, interactive technical defense accordion covering Data Engineering, Classical ML, PyTorch Deep Learning, Agentic AI, XAI, and Production Deployment.
- **Weekly Engineering Milestones:** 12-week logbook tracking academic progress from September to November 2026 under Prof. Ramesh Athe.
- **Live Batch Portfolio Triage:** 20-claim benchmark portfolio loader with one-click simultaneous evaluation, risk ranking, and fraud exposure calculations.
- **Hospital Invoicing & CMS-1500 / UB-04 Audit:** Interactive bill inspector displaying CPT codes, ICD-10 diagnostics, line-item totals, and SHA-256 anti-tamper verification.

### 7. Authentication & Audit History Console (`src/pages/AuthPage.tsx`)
- **Cryptographic Session Management:** Supports PBKDF2 credential validation, student author switching (`ganesh`, `jagadeshwar`, `varshith`), clinical reviewer personas (`dr_sarah_chen`, `marcus_vance`), and new user registration.
- **Persistent Adjudication Audit Log:** Renders chronological history of all saved claim evaluations, model scores, timestamps, and reviewer notes directly from the SQLite database.

---

## 4. Specialized Components & Visualizers

### 1. Risk Score Gauge (`src/agentic/components/ScoreGauge.tsx`)
An interactive circular SVG gauge visualizing fraud risk:
- **Angle Calculation:** Maps continuous scores $[0.0, 1.0]$ to a semi-circular arc ($0^{\circ}$ to $180^{\circ}$).
- **Dynamic Color Interpolation:**
  - Low Risk ($< 0.30$): Emerald Green (`#10B981`)
  - Moderate Risk ($0.30 - 0.60$): Amber Yellow (`#F59E0B`)
  - High Risk ($0.60 - 0.80$): Burnt Orange (`#EA580C`)
  - Critical Risk ($> 0.80$): Crimson Red (`#EF4444`)

### 2. Forensic Audit Trail (`src/agentic/components/AuditTrail.tsx`)
Renders an immutable vertical timeline of claim processing:
- **Node Statuses:** Completed, Processing, Pending, Error.
- **Metadata Expansion:** Clickable drawers displaying intermediate JSON payloads, validation checks, and feature weights.

### 3. Fraud Auditor Copilot (`src/agentic/components/ChatBox.tsx`)
A conversational assistant interface:
- **Stateful History:** Retains message chains between user and AI assistant.
- **Optimistic UI:** Displays incoming messages immediately with typing indicators while awaiting API responses.

---

## 5. API Client & Custom Hooks (`src/lib/`)

### 1. Robust API Client (`src/lib/api.ts`)
- **Timeout Management:** Implements `AbortController` with a strict 20-second timeout budget to prevent hanging requests.
- **Typed Error Parsing:** Intercepts non-200 HTTP responses, extracting structured `{ error: string, detail?: string }` JSON messages.
- **Exported Methods:** `predictClaim()`, `sendChatMessage()`.

### 2. Cookie-Backed Authentication Store & Header Panel (`src/lib/auth.ts`, `AuthPanel.tsx`)
- **Shared Store (`src/lib/auth.ts`):** Uses React's `useSyncExternalStore` (`useAuth`, `AuthUser`, `AuthState`) to track `{ user, demoAvailable, checked }` without persisting session tokens in `localStorage` or browser JS memory—sessions rely strictly on `HttpOnly` cookies issued by `:8001` and proxied with `credentials: "include"` across `/api/auth/me` (`refreshAuth`), `/api/auth/login` (`signIn`), `/api/auth/register` (`register`), `/api/auth/demo` (`demoSignIn`), and `/api/auth/logout` (`signOut`).
- **Auth Dialog & Gating Components (`src/components/AuthPanel.tsx`):** Exports `AuthPanel` (modal sign-in / registration dialog triggered via header button or custom `"open-sign-in"` window event; surfaces seeded reviewer accounts `dr_sarah_chen`, `marcus_vance`, `elena_rodriguez`, `dev_auditor` with 12-hour sessions and conditional localhost `demoSignIn`) and `SignInRequired` inline callout banner for gated submission forms.
- **`401` Session Expiry Hook (`src/components/ExecutionLog.tsx`):** Wraps `window.fetch` (guarded by `(window.fetch as any).__executionLog` against Vite HMR double-wrapping) to record per-request timing/result boxes for `/api/ml/predict`, `/api/dl/predict`, `/agentic/predict`, and `/api/chat` while calling `markSignedOut()` whenever any non-`/api/auth/` endpoint returns HTTP `401`.

### 2. Live Service Health Polling (`src/lib/useApiHealth.ts`)
A custom React hook (`useApiHealth`) that polls `checkApiHealth()` every `30_000` ms, returning typed state `ApiHealth = "checking" | "online" | "offline"` for the Node Gateway health badge.

### 3. Theme State Management (`src/lib/useTheme.ts`) & Reveal Observer (`src/lib/useScrollReveal.ts`)
- `useTheme`: Persists `"light" | "dark"` mode preferences in `localStorage` under `"hfi-theme"`, updates `document.documentElement.dataset.theme` and `colorScheme`, and syncs `<meta name="theme-color">` (`#f3f1e9` / `#0b1411`).
- `useScrollReveal`: Attaches an `IntersectionObserver` (`threshold: 0.12`, `rootMargin: "0px 0px -64px 0px"`) to toggle `.is-visible` on `[data-reveal]` sections.

---

## 6. CSS Design System Architecture (`src/styles.css` & `src/styles/`)

The application styles combine a standalone stylesheet (`src/styles.css`) and modular layers under `src/styles/`:
- `src/styles.css`: Consolidated dark-navy dashboard design system tokens, `.execution-log` styles, and component classes (with remote Google Fonts `@import` removed for offline consistency).
- `base.css`: Light/dark CSS custom properties (`:root` + `[data-theme="dark"]` color tokens, typography, shadows).
- `layout.css`: Header shell, grid systems, card containers, flexbox wrappers.
- `forms.css`: Standardized styling for text inputs, number fields, select dropdowns, and buttons.
- `chat.css`: Dedicated styles for conversation bubbles, avatars, timestamp typography, and input boxes.
- `responsive.css`: Media queries across `1040px`, `960px`, `820px`, `720px`, and `640px` breakpoints for desktop, tablet, and mobile viewports.

---

## 7. Build Verification & Development Commands

```powershell
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start development server with hot-module replacement
npm run dev

# Run TypeScript type check and compile production bundle
npm run build
```
The production bundle compiles into `frontend/dist/` with zero TypeScript errors.

**Evidence:** `frontend/src/App.tsx`, `frontend/src/pages/AgenticPage.tsx`, `frontend/src/pages/ClassicalMLPage.tsx`, `frontend/src/pages/DLPage.tsx`, `frontend/src/components/AuthPanel.tsx`, `frontend/src/components/ExecutionLog.tsx`, `frontend/src/lib/auth.ts`, `frontend/src/styles.css`, `frontend/src/styles/forms.css`, `frontend/src/styles/chat.css`.
