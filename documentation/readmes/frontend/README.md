# Health Insurance Fraud Intelligence Web Application (`frontend/`)

> **Application Type:** Enterprise Single-Page Web Dashboard  
> **Framework:** React 18 + Vite 5 + TypeScript 5  
> **Primary Purpose:** Interactive clinical claims fraud investigation, multi-model evaluation, and forensic chain-of-custody auditing  
> **Default Port:** `5173` (Proxies `/api` and `/agentic` to Node Gateway on `http://localhost:3000`)

---

## 1. Architectural Overview & Component Topology

The frontend application provides a unified user interface for exploring and evaluating all three fraud detection paradigms: Classical Machine Learning (Approach 1), Deep Learning (Approach 2), and Agentic AI (Approach 3).

```mermaid
flowchart TD
    Shell["src/App.tsx (Header Shell & Tab Navigation)"]

    subgraph Pages [Interactive Views]
        HomePage["src/pages/HomePage.tsx<br/>(Overview, Cross-Paradigm Table)"]
        ClassicalPage["src/pages/ClassicalMLPage.tsx<br/>(6 Models incl. DenseMLP, Benchmarks)"]
        DLPage["src/pages/DLPage.tsx<br/>(5 PyTorch Models, Calibration UI)"]
        AgenticPage["src/pages/AgenticPage.tsx<br/>(6-Stage Audit Chain, Copilot)"]
        ExecLog["src/components/ExecutionLog.tsx<br/>(Live IST Request Execution Log & 401 Sync)"]
        AuthUI["src/components/AuthPanel.tsx<br/>(Sign-In Dialog & SignInRequired Banner)"]
    end

    subgraph AgenticModule [Agentic Subcomponents]
        AgentCard["src/agentic/components/AgentCard.tsx"]
        AuditTrail["src/agentic/components/AuditTrail.tsx"]
        ScoreGauge["src/agentic/components/ScoreGauge.tsx"]
        ChatBox["src/agentic/components/ChatBox.tsx"]
        ClaimInputForm["src/agentic/pages/ClaimInputForm.tsx"]
    end

    subgraph SharedUtilities [Shared Hooks & Clients]
        APIClient["src/lib/api.ts (Fetch + AbortController)"]
        AuthStore["src/lib/auth.ts (useSyncExternalStore Session Store)"]
        HealthHook["src/lib/useApiHealth.ts (Live Gateway/ML Health)"]
        ThemeHook["src/lib/useTheme.ts (Dark/Light Persistence)"]
        Icons["src/components/Icons.tsx (SVG Icon Suite)"]
    end

    Shell --> HomePage
    Shell --> ClassicalPage
    Shell --> DLPage
    Shell --> AgenticPage
    Shell --> AuthUI

    ClassicalPage --> ScoreGauge
    DLPage --> ScoreGauge
    AgenticPage --> AgentCard
    AgenticPage --> AuditTrail
    AgenticPage --> ScoreGauge
    AgenticPage --> ChatBox
    AgenticPage --> ClaimInputForm

    ClassicalPage --> APIClient
    DLPage --> APIClient
    AgenticPage --> APIClient
    AuthUI --> AuthStore
    ExecLog --> AuthStore
    Shell --> HealthHook
    Shell --> ThemeHook
```

---

## 2. File-by-File Technical Directory Reference

### Core Application & Build Setup
- [`index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/index.html): HTML entry point loading Google Inter and Roboto Mono webfonts; mounts `#root` DOM node.
- [`package.json`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/package.json): Defines npm scripts (`dev`, `build`, `preview`) and dependencies (`react`, `react-dom`, `lucide-react`, `vite`, `typescript`).
- [`vite.config.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/vite.config.ts): Configures development server on `http://127.0.0.1:5173`. Establishes reverse proxy routes forwarding `/api` and `/agentic` to `http://127.0.0.1:3000`.
- [`tsconfig.json`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/tsconfig.json), [`tsconfig.app.json`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/tsconfig.app.json), [`tsconfig.node.json`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/tsconfig.node.json): Strict TypeScript configurations enforcing type safety across DOM APIs and Vite modules.
- [`src/vite-env.d.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/vite-env.d.ts): TypeScript client type declarations for Vite environment variables and assets.
- [`src/main.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/main.tsx): Bootstrap module calling `ReactDOM.createRoot()` and attaching `<App />` to the DOM.
- [`src/App.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/App.tsx) (`63` lines): Main application shell managing tab navigation state (`home`, `classical`, `dl`, `agentic`), branding header (rendering `AuthPanel` and `<ExecutionLog />`), and active view rendering.
- [`src/types.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/types.ts) (`89` lines): Data contracts for `DLPredictionRequest`, `DLPredictionResponse` (`anomaly_threshold`), `AgenticResponse` (`served_by`), `MLMetricsRow`, and `DLMetrics`.

### Pages (`src/pages/`)
- [`src/pages/HomePage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/HomePage.tsx) (`108` lines):
  - Executive overview displaying `11` learned model checkpoints, `675` held-out claims, `29` baseline features, Best Approach 1 F1 (`XGBoost`), and interactive cohort switcher (`heldout_675` vs `balanced_100`) fetched from `/api/results/cross-paradigm` (plus global [`ExecutionLog`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ExecutionLog.tsx) IST request timing panel).
  - Interactive approach cards (`Classical ML`, `Deep Learning`, `Agentic AI`, plus `Decision model` portal link to `:8001`) with click handlers programmatically switching tabs.
  - Full-stack architecture flowchart showing data flow across React $\rightarrow$ Node $\rightarrow$ FastAPI.
- [`src/pages/ClassicalMLPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/ClassicalMLPage.tsx) (`394` lines):
  - Dropdown selector for all 6 classical/tabular classifiers: `LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, and `DenseMLP` (showing `score_is_calibrated` status and benchmark table).
  - Claim intake form with quick-fill sample presets (Legitimate Consultation vs. High-Risk Emergency Claim) and `SignInRequired` auth notice when unauthenticated.
  - Live prediction submission to `POST /api/ml/predict?model=...` (with `401` session-expiry handling).
  - Score display incorporating dynamic risk gauge (`ScoreGauge`) and decision badge (`Fraud` / `Legitimate`).
  - Verified benchmark table dynamically fetching empirical test metrics from `GET /api/results/ml`.
- [`src/pages/DLPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/DLPage.tsx) (`362` lines):
  - Architecture selector for all 5 neural models: `MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, `Autoencoder`.
  - Dynamic architecture banner detailing parameter counts, best training epochs, and validation PR-AUC.
  - Live prediction submission to `POST /api/dl/predict?model=...` gated via `useAuth()` / `SignInRequired` (`401` handling).
  - Specialized Autoencoder Anomaly Detection card explaining that its score is an uncalibrated MSE reconstruction error (threshold $\tau = 0.1286$) and detailing why unsupervised anomaly detection yields poor fraud PR-AUC (5.23%).
  - Live benchmark comparison matrix loaded from `GET /api/results/dl/all`.
- [`src/pages/AgenticPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/AgenticPage.tsx) (`267` lines):
  - Multi-agent forensic audit view gated by `useAuth()` / `SignInRequired`.
  - Orchestrates claim submission to `POST /agentic/predict` (surfaces `401` sign-in prompt if unauthenticated).
  - Renders 4 individual stage cards (`AgentCard`) with live execution spinners. *(Updated in `v0.2.0`: renders the interactive 6-stage `AGENTS` pipeline — `agent-001` Ingestion, `agent-002` Validation, `agent-003` Risk Scorer, `agent-004` XAI Explainer, `agent-005` Decision, `agent-006` Audit — lighting up completed statuses and `latency_ms` timings after each run.)*
  - Displays the chronological audit timeline (`AuditTrail`).
  - Embeds the fraud auditor copilot (`ChatBox`) for natural language inquiries.

### Agentic Components (`src/agentic/`)
- [`src/agentic/pages/AgenticDashboard.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/pages/AgenticDashboard.tsx): Structural container coordinating form entry, gauge rendering, and audit logging.
- [`src/agentic/pages/ClaimInputForm.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/pages/ClaimInputForm.tsx): Modular claim input component supporting numeric and categorical fields.
- [`src/agentic/components/AgentCard.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/AgentCard.tsx): Stage execution card representing an autonomous agent (`ingestion`, `validation`, `risk-scorer`, `xai-explainer`).
- [`src/agentic/components/AuditTrail.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/AuditTrail.tsx): Chronological timeline displaying timestamps, status badges, agent IDs, and feature attribution weights.
- [`src/agentic/components/ScoreGauge.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/ScoreGauge.tsx): Mathematical SVG semi-circular gauge displaying fraud probability $[0.0, 1.0]$ with four risk tier colors (Emerald, Amber, Orange, Crimson).
- [`src/agentic/components/ChatBox.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/ChatBox.tsx): Conversational chat interface connecting to `POST /api/chat`.
- [`src/agentic/data/agents.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/data/agents.ts): Static registry of agent definitions, descriptions, roles, and icon mappings.

### Shared Libraries & Custom Hooks (`src/lib/`, `src/components/`)
- [`src/lib/api.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/api.ts):
  - Types: `ClaimPayload`, `PredictionResult`, `AuditTrailEntry`, `ChatMessage`.
  - Methods: `predictClaim(payload)` and `sendChatMessage(message, history)`.
  - Implements `AbortController` enforcing a strict 20-second timeout budget.
  - Parses structured API error payloads `{ error: string, detail?: string }`.
- [`src/lib/auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/auth.ts) (`100` lines):
  - Shared `useSyncExternalStore` authentication state (`useAuth`, `AuthUser`, `AuthState`) storing user identity without browser token persistence; relies on `HttpOnly` cookies via `credentials: "include"` across `/api/auth/me` (`refreshAuth`), `/api/auth/login` (`signIn`), `/api/auth/register` (`register`), `/api/auth/demo` (`demoSignIn`), and `/api/auth/logout` (`signOut`), plus `markSignedOut()`.
- [`src/components/AuthPanel.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/AuthPanel.tsx) (`105` lines):
  - Exports `AuthPanel` (header sign-in/register modal triggered via button or `"open-sign-in"` custom window event; displays seeded reviewer IDs `dr_sarah_chen`, `marcus_vance`, `elena_rodriguez`, `dev_auditor` with 12h sessions and conditional localhost `demoSignIn`) and `SignInRequired` banner for protected ML/DL/Agentic submission forms.
- [`src/components/ExecutionLog.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ExecutionLog.tsx) (`104` lines):
  - Wraps `window.fetch` (with `(window.fetch as any).__executionLog` HMR guard) to render live IST timing/result cards for `/api/ml/predict`, `/api/dl/predict`, `/agentic/predict`, and `/api/chat` without logging request bodies or credentials, while invoking `markSignedOut()` automatically when any non-`/api/auth/` call receives HTTP `401`.
- [`src/lib/useApiHealth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/useApiHealth.ts): Periodic polling hook querying `/api/health` every 15 seconds to monitor microservice availability.
- [`src/lib/useTheme.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/useTheme.ts): Hook managing dark/light theme state with `localStorage` persistence.
- [`src/lib/useScrollReveal.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/useScrollReveal.ts): IntersectionObserver hook triggering smooth scroll-in animations.
- [`src/components/Icons.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/Icons.tsx): Lightweight inline SVG icon components.
- [`src/components/PipelinePreview.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/PipelinePreview.tsx): Visual flowchart component illustrating the feature engineering and model scoring lifecycle.
- [`src/components/ThemeToggle.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ThemeToggle.tsx): Accessible UI button toggling light and dark themes.

### Design System & Modular Stylesheets (`src/styles/`)
- [`src/styles.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles.css): Root CSS importing sub-modules and defining global utility classes.
- [`src/styles/base.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/base.css): CSS variables for color palettes, spacing, typography scales, and CSS resets.
- [`src/styles/layout.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/layout.css): Grid systems, header shell, navigation tabs, cards, and panel structures.
- [`src/styles/forms.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/forms.css): Standardized styling for text inputs, number fields, select dropdowns, and submission buttons.
- [`src/styles/chat.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/chat.css): Styling for conversation bubbles, message avatars, timestamps, and chat inputs.
- [`src/styles/responsive.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/responsive.css): Media queries optimizing layouts across desktop ($\ge 1200\text{px}$), tablet ($768\text{px} - 1199\text{px}$), and mobile ($< 768\text{px}$).

---

## 3. Operational Guide & Production Build

### Running in Development Mode
```powershell
# Navigate to frontend directory
cd frontend

# Install dependencies (first time only)
npm install

# Start Vite dev server on port 5173
npm run dev
```

### Building for Production
```powershell
# Run TypeScript compilation and Vite production build
npm run build
```
- **Output:** Compiled static assets emit to `frontend/dist/`.
- **Integrity:** Zero TypeScript compilation errors or unresolved module references.
- **Preview:** Run `npm run preview` to locally test the production build bundle on port `4173`.

---

**Evidence (Verified 2026-11-11):** Inspected [`vite.config.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/vite.config.ts) (`127.0.0.1:5173` $\rightarrow$ `http://127.0.0.1:3000`), [`src/App.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/App.tsx) (`61` lines; `63` lines latest), [`src/types.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/types.ts) (`89` lines), [`src/components/AuthPanel.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/AuthPanel.tsx) (`105` lines), [`src/lib/auth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/auth.ts) (`100` lines), [`src/components/ExecutionLog.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ExecutionLog.tsx) (`38` lines; `104` lines latest), [`src/pages/HomePage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/HomePage.tsx) (`75` lines; `108` lines latest), [`src/pages/ClassicalMLPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/ClassicalMLPage.tsx) (`378` lines; `394` lines latest), [`src/pages/DLPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/DLPage.tsx) (`349` lines; `362` lines latest), and [`src/pages/AgenticPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/AgenticPage.tsx) (`247` lines; `267` lines latest).
