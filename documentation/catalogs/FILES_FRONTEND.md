# Frontend Detailed File-by-File Technical Specification (`frontend/`)

> **Directory Scope:** `frontend/` (`45` non-`node_modules` / non-`dist` workspace files across `frontend/`, `src/`, `src/pages/`, `src/agentic/`, `src/components/`, `src/lib/`, `src/styles/`)  
> **Runtime Stack:** React `18.3.1` + TypeScript `~5.6.2` + Vite `^5.4.11` (`http://127.0.0.1:5173`, proxying `/api` and `/agentic` to Express gateway `:3000`)  
> **Primary Website Role:** **Website 1 — Enterprise Unified Fraud Intelligence Dashboard** unifying Approach 1 (Classical ML), Approach 2 (PyTorch Deep Learning), and Approach 3 (Agentic AI + Auditor Copilot).

---

## 1. Root Manifests, Vite Bundler & TypeScript Configuration (`frontend/`)

### [`frontend/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/frontend/README.md)
- **Production & Research Role:** Component-level onboarding guide covering tab navigation, Vite dev proxy setup, CSS design tokens, and production build checks (`tsc -b && vite build`).

### [`frontend/index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/index.html) (`714` B)
- **Production Role:** Root HTML5 SPA shell declaring `<meta charset="UTF-8" />`, inline SVG stethoscope favicon (`data:image/svg+xml`), `<meta name="theme-color" content="#0a0e1a" />`, `#root` mount target, and ES module bootstrap `<script type="module" src="/src/main.tsx"></script>` (no external Google Fonts CDN links).

### [`frontend/package.json`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/package.json) (`480` B) & [`frontend/package-lock.json`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/package-lock.json) (`41,774` B)
- **Production Dependencies:** `react` (`^18.3.1`), `react-dom` (`^18.3.1`), `lucide-react` (`^0.468.0`).
- **Dev Dependencies:** `typescript` (`~5.6.2`), `vite` (`^5.4.11`), `@vitejs/plugin-react` (`^4.3.4`), `@types/react`, `@types/react-dom`.
- **Scripts & Determinism:** `dev` (`vite`), `build` (`tsc -b && vite build`), `preview` (`vite preview`). `package-lock.json` pins exact transitive dependencies so CI and local reviewers compile identical production bundles.

### [`frontend/vite.config.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/vite.config.ts) (`403` B)
- **Production Role:** Configures Vite server on `http://127.0.0.1:5173` and sets reverse-proxy rules forwarding `/api` and `/agentic` to `http://127.0.0.1:3000`, avoiding browser CORS preflight overhead in development. Also see [`src/components/ExecutionLog.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ExecutionLog.tsx) (`38` lines) for the shared IST request timing panel.

### [`frontend/tsconfig.json`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/tsconfig.json) (`126` B), [`frontend/tsconfig.app.json`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/tsconfig.app.json) (`599` B), [`frontend/tsconfig.node.json`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/tsconfig.node.json) (`429` B)
- **Production Role:** Composite TypeScript configuration separating browser application code (`tsconfig.app.json`: `target: "ES2020"`, `moduleResolution: "bundler"`, `jsx: "react-jsx"`, strict checks `strict: true`, `noUnusedLocals: true`, `noUnusedParameters: true`) from Vite Node tooling (`tsconfig.node.json`).

---

## 2. Core Application Shell & Contracts (`frontend/src/`)

### [`frontend/src/vite-env.d.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/vite-env.d.ts) (`39` B, `1` line)
- **Production Role:** Declares `/// <reference types="vite/client" />` so asset imports and Vite `import.meta.env` types resolve cleanly under `tsc -b`.

### [`frontend/src/main.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/main.tsx) (`241` B, `10` lines)
- **Production Role:** Client React 18 bootstrapper importing `createRoot` from `react-dom/client`, `./App`, and `./styles.css`, mounting `<App />` inside `<React.StrictMode>` onto `#root`.

### [`frontend/src/App.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/App.tsx) (`61` lines)
- **Exports:** `App` (`function App()`).
- **Production Role:** Top-level stateful navigation shell managing `activeTab` (`"home" | "classical" | "dl" | "agentic"`, default `"home"`) via `.nav-tabs` buttons (`aria-current="page"`), importing [`Approch-1/webapp/static/project-mark.svg`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/static/project-mark.svg) into the sticky header alongside view switching across `<HomePage />`, `<ClassicalMLPage />`, `<DLPage />`, `<AgenticPage />`, and the persistent bottom `<ExecutionLog />` component.

### [`frontend/src/types.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/types.ts) (`2,109` B, `82` lines)
- **Exports:** `DLPredictionRequest`, `DLPredictionResponse`, `AgenticResponse`, `MLMetricsRow`, `DLMetrics`.
- **Production & Research Contract:** Enforces wire-level TypeScript parity with FastAPI `ClaimInput` / `PredictionResponse` (`model_name`, `model_version`, `prediction`, `fraud_score`, `score_is_calibrated`, `feature_count: 29`, `feature_contract`, `consumed_input_fields`, `excluded_input_fields`) and benchmark JSON schemas served by Node `:3000`.

### [`frontend/src/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/frontend/src/README.md) (`3,611` B, `62` lines)
- **Role:** Documents the `frontend/src/` module layout, routing shell, and state boundaries.

---

## 3. Multi-Approach View Pages (`frontend/src/pages/`)

### [`frontend/src/pages/HomePage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/HomePage.tsx) (`75` lines)
- **Exports:** `HomePage`.
- **Props:** `onNavigate: (tab: string) => void`.
- **Production & Research Role:** Executive overview landing page displaying `11` learned model checkpoints, held-out claims, Best Approach 1 F1, and `29` baseline features alongside four approach cards (`Classical ML`, `Deep Learning`, `Agentic AI`, plus an external Decision Support link to `http://127.0.0.1:8001`) and an interactive `heldout_675` / `balanced_100` cohort performance table fetched from `GET /api/results/cross-paradigm`.

### [`frontend/src/pages/ClassicalMLPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/ClassicalMLPage.tsx) (`378` lines)
- **Exports:** `ClassicalMLPage`.
- **Production Role:** Interactive classical/tabular ML evaluation workbench submitting `POST /api/ml/predict?model=...` across `LogisticRegression`, `RandomForest`, `XGBoost`, `SVM`, `GradientBoosting`, and `DenseMLP`, plus sample claim presets, `score_is_calibrated` indicator, `<ScoreGauge />`, and explicit validation/service-unavailable error reporting (offline simulated fallback removed).
- **Research Role:** Fetches and renders live validation/test metrics (`Accuracy`, `Precision`, `Recall`, `F1`, `ROC-AUC`, `PR-AUC`) from `GET /api/results/ml` (`Approch-1/evaluation/model_results.json`) so model selection aligns with empirical benchmarks.

### [`frontend/src/pages/DLPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/DLPage.tsx) (`349` lines)
- **Exports:** `DLPage`.
- **Production Role:** Interactive PyTorch Deep Learning evaluation lab querying `POST /api/dl/predict?model=...` across `MLP`, `ResidualMLP`, `CNN1D`, `TabTransformer`, and `Autoencoder` (`step="any"` on `PatientIncome`, JSON `detail` validation formatting), dynamically rendering per-architecture benchmark strips from `GET /api/results/dl/all`.
- **Research Role:** Surfaces explicit uncalibrated-score warnings (`score_is_calibrated === false`) and dynamically displays the fitted validation reconstruction threshold (`modelMetrics?.threshold`) for `Autoencoder` alongside its `5.23%` PR-AUC anomaly ranking note.

### [`frontend/src/pages/AgenticPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/AgenticPage.tsx)
- **Exports:** `AgenticPage`.
- **Production & Research Role:** Dual-mode forensic agent workspace supporting both Mode 1 (Standard 6-Agent sequential pipeline via `:8020` `POST /agentic/predict` or Node fallback) and Mode 2 (Agent K Autonomous Deep-Dive via `POST /api/agentic/investigate` executing 7 diagnostic tools, reflective counterfactual sensitivity checks, and training-only $k$-nearest neighbor similar claims with ground truth labels). Includes 1-click clinical intake presets and immutable audit trail.

### [`frontend/src/pages/DecisionPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/DecisionPage.tsx)
- **Exports:** `DecisionPage`.
- **Production & Research Role:** Tier-2 clinical decision intelligence console providing multi-provider model selection (OpenRouter free models, Gemini 3.5 Flash-Lite, Groq, deterministic heuristics), clinical intake presets, live adjudication verdict badge (`APPROVED`, `INVESTIGATE`, `ESCALATED_TO_SIU`), confidence meters, XAI feature attribution waterfall, and 6-model simultaneous verification telemetry.

### [`frontend/src/pages/ResearchPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/ResearchPage.tsx)
- **Exports:** `ResearchPage`.
- **Production & Research Role:** Academic deliverable and viva-voce technical defense hub featuring:
  - Direct downloads for official IEEE Transactions paper PDF (`/api/paper/pdf`), IIIT Dharwad Project Report (`/api/report/pdf`), and complete verifiable archive (`/api/package/zip`, 23.25 MB).
  - Searchable 61-question technical defense question bank covering ML, DL, Agentic AI, and production deployment.
  - Weekly engineering logbook (Weeks 1 to 12) with student author contribution matrix.
  - Live 20-claim batch portfolio triage with simultaneous evaluation and fraud exposure computation.
  - CMS-1500 / UB-04 hospital bill inspector with clinical line items, CPT/ICD-10 codes, and SHA-256 anti-tamper verification.

### [`frontend/src/pages/AuthPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/AuthPage.tsx)
- **Exports:** `AuthPage`.
- **Production & Research Role:** Cryptographic user authentication and audit history console. Provides PBKDF2 sign-in for student author personas (`ganesh`, `jagadeshwar`, `varshith`), clinical adjusters (`dr_sarah_chen`), registration, and persistent evaluation history with timestamps and review notes.

### [`frontend/src/pages/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/README.md) (`4,250` B, `47` lines)
- **Role:** Documents page responsibilities, API dependencies, and UI state transitions across `src/pages/`.

---

## 4. Agentic Submodule Components & Metadata (`frontend/src/agentic/`)

### [`frontend/src/agentic/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/README.md) (`3,134` B, `53` lines)
- **Role:** Explains how the modular `src/agentic/` UI suite integrates with Node `:3000/agentic/predict` and `POST /api/chat`.

### [`frontend/src/agentic/pages/AgenticDashboard.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/pages/AgenticDashboard.tsx) (`4,858` B, `142` lines) & [`README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/pages/README.md) (`1,084` B, `12` lines)
- **Exports:** `AgenticDashboard`.
- **Production Role:** Coordinated dashboard wrapper connecting `<ClaimInputForm />`, `<ScoreGauge />`, `<AuditTrail />`, `<ChatBox />`, and live `useApiHealth` status monitoring in standalone agentic deployments.

### [`frontend/src/agentic/pages/ClaimInputForm.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/pages/ClaimInputForm.tsx) (`9,931` B, `260` lines)
- **Exports:** `ClaimInputForm`.
- **Production Role:** Controlled clinical claim submission form with numeric/categorical input validation, built-in quick-fill test presets (legitimate routine vs high-risk inpatient profiles), and disabled-while-loading guardrails.

### [`frontend/src/agentic/components/AgentCard.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/AgentCard.tsx) (`1,281` B, `41` lines) & [`README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/README.md) (`1,685` B, `14` lines)
- **Exports:** `AgentCard`.
- **Production Role:** Renders an individual autonomous agent stage card with icon glyph (`AgentGlyph`), role subtitle, and live status badge (`active` animated spinner, `idle`, or `error`).

### [`frontend/src/agentic/components/AuditTrail.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/AuditTrail.tsx) (`5,173` B, `157` lines)
- **Exports:** `AuditTrail`.
- **Production & Research Role:** Renders the immutable vertical timeline of agentic execution steps (`entry.agent`, normalized status pill, formatted timestamp, optional normalized fraud percentage chip via `normalizeFraudScore(entry.score)`, and formatted metadata chips for clinical rule triggers and feature weights) with staggered `80ms` CSS reveal delays.

### [`frontend/src/agentic/components/ScoreGauge.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/ScoreGauge.tsx) (`2,726` B, `97` lines)
- **Exports:** `ScoreGauge`.
- **Production & Research Role:** Mathematical SVG semi-circular arc visualizer mapping normalized fraud risk score $s \in [0, 1]$ to sweep angle $\theta = s \cdot 180^\circ$ across four risk color bands: Emerald ($<0.30$), Amber ($0.30\text{–}0.60$), Orange ($0.60\text{–}0.80$), and Crimson ($>0.80$).

### [`frontend/src/agentic/components/ChatBox.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/components/ChatBox.tsx) (`9,378` B, `309` lines)
- **Exports:** `ChatBox`.
- **Production Role:** Accessible floating action button (`chat-fab`) opening a dialog drawer (`role="dialog"`, `aria-live="polite"`) connected to `sendChatMessage()` (`POST /api/chat`). Includes clickable starter `SUGGESTIONS`, Shift+Enter newline vs Enter submit handling, animated typing indicator, error alert with one-click retry (`lastPrompt`), and auto-scroll.

### [`frontend/src/agentic/data/agents.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/data/agents.ts) (`1,316` B, `56` lines) & [`README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/frontend/src/agentic/data/README.md) (`593` B, `7` lines)
- **Exports:** `AgentStatus` (`"active" | "idle" | "error"`), `AgentDefinition`, `AGENTS` (`agent-001` Ingestion, `agent-002` Validation, `agent-003` Risk Scorer, `agent-004` XAI Explainer, `agent-005` Decision, `agent-006` Audit).
- **Design Note:** `PipelinePreview` and `AgenticPage` render the `6` conceptual agent cards, while the Python `:8020` service emits `4` concrete execution steps (`ingestion`, `validation`, `risk-scorer`, `xai-explainer`) and `backend/node-api/src/agentic/predict.ts` emits `6` steps (`decision-policy` & `audit` added) when running its deterministic parity fallback.

---

## 5. Shared UI Primitives, API Client, Hooks & Design System (`components/`, `lib/`, `styles/`)

### [`frontend/src/components/ExecutionLog.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ExecutionLog.tsx) (`38` lines)
- **Exports:** `ExecutionLog`.
- **Production Role:** Wraps `window.fetch` to record live IST (`Asia/Kolkata`) request timestamps, HTTP method + pathname, response status (`NETWORK ERROR` on transport failure), and round-trip duration in milliseconds (`performance.now()`), retaining up to 30 entries and rendering the latest 8 rows while excluding bodies, query strings, cookies, and credentials.

### [`frontend/src/components/Icons.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/Icons.tsx) (`7,284` B, `285` lines) & [`README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/frontend/src/components/README.md) (`2,071` B, `35` lines)
- **Exports:** `IconProps`, `AgentGlyphName`, `AgentGlyph`, `ShieldIcon`, `SunIcon`, `MoonIcon`, `ArrowRightIcon`, `MessageIcon`, `CloseIcon`, `SendIcon`, `InboxIcon`, `ClipboardCheckIcon`, `GaugeIcon`, `SparklesIcon`, `ScaleIcon`, `ScrollTextIcon`, `AlertTriangleIcon`, `CheckCircleIcon`, `DownloadIcon`, `ActivityIcon`, `ServerIcon`, `BotIcon`, `FlaskIcon`, `ClockIcon`, `ChevronDownIcon`, `LoaderIcon`, `FileCheckIcon`, `ScanIcon`, and `LockIcon`.
- **Production Role:** Zero-bundle-bloat inline SVG icon system eliminating network latency and Flash of Unstyled Icons across buttons, alerts, and agent stages.

### [`frontend/src/components/PipelinePreview.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/PipelinePreview.tsx) (`1,800` B, `55` lines)
- **Exports:** `PipelinePreview`.
- **Production Role:** Hero visualization card displaying the `6` `AGENTS` steps with staggered CSS reveal animation and audit-trail indicator pill.

### [`frontend/src/components/ThemeToggle.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ThemeToggle.tsx) (`735` B, `25` lines)
- **Exports:** `ThemeToggle`.
- **Production Role:** Accessible `<button>` toggling `"light"` / `"dark"` UI theme with `aria-pressed`, swapping `SunIcon` and `MoonIcon`.

### [`frontend/src/lib/api.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/api.ts) (`4,279` B, `172` lines) & [`README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/README.md) (`2,463` B, `41` lines)
- **Exports:** `ChatRole`, `ChatMessage`, `ClaimPayload`, `AuditTrailEntry`, `PredictionResult`, `predictClaim()`, `sendChatMessage()`, `checkApiHealth()`, `normalizeFraudScore()`, `getErrorMessage()`.
- **Production Contract:** Enforces a strict `20,000` ms `AbortController` network timeout on fetch calls, extracts structured FastAPI `detail` or Express `{ error }` messages cleanly, and normalizes `[0, 1]` vs `[0, 100]` scores.

### [`frontend/src/lib/useApiHealth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/useApiHealth.ts) (`716` B, `29` lines)
- **Exports:** `ApiHealth` (`"checking" | "online" | "offline"`), `useApiHealth()`.
- **Production Role:** Polls `checkApiHealth()` (`GET /api/health`) immediately on mount and every `30_000` ms (`30` seconds) with cleanup on unmount.

### [`frontend/src/lib/useTheme.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/useTheme.ts) (`1,269` B, `45` lines)
- **Exports:** `Theme` (`"light" | "dark"`), `useTheme()`.
- **Production Role:** Persists UI theme preference to `localStorage` under `"hfi-theme"`, updates `document.documentElement.dataset.theme`, `colorScheme`, and `<meta name="theme-color">`.

### [`frontend/src/lib/useScrollReveal.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/useScrollReveal.ts) (`971` B, `32` lines)
- **Exports:** `useScrollReveal()`.
- **Production Role:** Attaches an `IntersectionObserver` (`threshold: 0.12`, `rootMargin: "0px 0px -64px 0px"`) toggling `.is-visible` when `[data-reveal]` cards scroll into viewport.

### Stylesheets (`frontend/src/styles.css` & `frontend/src/styles/`)
| File Path | Size / Lines | Scope & Key Technical Details |
|---|---|---|
| [`frontend/src/styles.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles.css) | `29,010` B, `1,087` lines | Consolidated active application stylesheet imported by `main.tsx`, defining layout grids, tab chrome, KPI cards, benchmark tables, forms, score gauge, audit trail, and dark-theme surfaces. |
| [`frontend/src/styles/base.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/base.css) | `9,808` B, `473` lines | Modular foundation tokens (`--font-sans`, `--font-display` Fraunces, `--font-mono`, warm light palette `:root` + `[data-theme="dark"]`, semantic agent color vars `--agent-1`..`--agent-6`, motion easings). |
| [`frontend/src/styles/layout.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/layout.css) | `20,042` B, `965` lines | Modular ambient orb backdrop (`.ambient__orb`), sticky `.site-header`, hero grid, pipeline preview cards, and agent grid rules. |
| [`frontend/src/styles/forms.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/forms.css) | `17,077` B, `845` lines | Modular `.analysis-grid`, sticky `.analysis-aside`, `.aside-card` warning/quiet variants, `.flow-list`, form controls, and gauge panel styling. |
| [`frontend/src/styles/chat.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/chat.css) | `9,160` B, `413` lines | Modular `.chat-fab` (`58x58px`), `.chat-panel` (`min(400px, calc(100vw - 2rem))`), message bubbles, typing bounce dots, and error/retry states. |
| [`frontend/src/styles/responsive.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/responsive.css) | `3,947` B, `242` lines | Responsive media queries adapting multi-column grids, sticky headers, and forms at `1040px`, `960px`, `820px`, `720px`, and `640px` breakpoints. |
| [`frontend/src/styles/README.md`](file:///C:/Users/RAVIPRAKASH/mini-project/frontend/src/styles/README.md) | `2,849` B, `54` lines | Design-system guide documenting token semantics, dark/light contrast pairs, and CSS module boundaries. |

**Evidence:** `frontend/src/App.tsx`, `frontend/src/pages/AgenticPage.tsx`, `frontend/src/pages/ClassicalMLPage.tsx`, `frontend/src/pages/DLPage.tsx`, `frontend/src/styles.css`, `frontend/src/styles/forms.css`, `frontend/src/styles/chat.css`, `frontend/src/styles/responsive.css`.
