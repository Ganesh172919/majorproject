# 06 · Frontend Web Dashboard: React 19, TypeScript & Vite (`frontend/`)

> **Scope:** Exhaustive per-file engineering reference covering **all `46` non-`.md` files** (package manifests, configuration files, TypeScript components, hooks, utilities, SVG icon libraries, and modular CSS sheets) and linking to all **relocated directory `README.md` files** under [`documentation/readmes/frontend/`](../readmes/frontend/README.md).
>
> **Role & Architecture:** Port `:5173` Single Page Application (SPA) built with React 19, TypeScript, and Vite. Implements a responsive, accessibility-tested, dark/light themed investigative dashboard for fraud analysts, medical directors, and machine learning researchers. Connects directly to the Backend Gateway on `:3000` (or the FastAPI Hub on `:8001`) with cookie-based session persistence.

---

## 1. Subsystem File Inventory & Directory Structure

| Subdirectory | Non-`.md` Files | Relocated `.md` Files | Responsibilities & Contents |
|---|---:|---:|---|
| `frontend/` root | 5 | 1 README | `package.json`, `package-lock.json`, `tsconfig.json`, `vite.config.ts`, `index.html`; relocated `README.md` |
| `frontend/src/` root | 5 | 1 README | `main.tsx`, `App.tsx`, `types.ts`, `vite-env.d.ts`, `styles.css`; relocated `src/README.md` |
| `frontend/src/pages/` | 9 | 1 README | 9 feature views (`HomePage`, `ClassicalMLPage`, `DLPage`, `AgenticPage`, `DecisionPage`, `ChatPage`, `AuthPage`, `ResearchPage`, `HowToUsePage`) |
| `frontend/src/components/` | 5 | 1 README | Reusable UI components (`AuthPanel`, `ExecutionLog`, `Icons`, `PipelinePreview`, `ThemeToggle`) |
| `frontend/src/agentic/` | 7 | 4 READMEs | Agentic widgets (`AgentCard`, `AuditTrail`, `ChatBox`, `ScoreGauge`, `AgenticDashboard`, `ClaimInputForm`, `agents.ts`) |
| `frontend/src/lib/` | 5 | 1 README | API fetch client (`api.ts`), Auth context (`auth.ts`), custom hooks (`useApiHealth`, `useScrollReveal`, `useTheme`) |
| `frontend/src/styles/` | 5 | 1 README | Modular design system (`base.css`, `layout.css`, `forms.css`, `chat.css`, `responsive.css`) |
| **Total Subsystem** | **41** | **10** | **51 total files accounted for** |

---

## 2. Configuration, Tooling & Build Specifications

### `frontend/package.json` (`640` bytes · `27` lines)
- Defines React application `"health-fraud-frontend"` (`v0.1.0`):
  - Dependencies: `react` (`^19.0.0`), `react-dom` (`^19.0.0`), `lucide-react` (`^0.400.0`).
  - Dev Dependencies: `vite` (`^5.0.0`), `@vitejs/plugin-react` (`^4.0.0`), `typescript` (`^5.0.0`), `@types/react` (`^19.0.0`), `@types/react-dom` (`^19.0.0`).
  - Scripts:
    - `"dev"`: `"vite"` (starts development server on `http://localhost:5173`)
    - `"build"`: `"tsc && vite build"` (type-checks and bundles optimized static assets to `dist/`)
    - `"preview"`: `"vite preview"`

### `frontend/vite.config.ts` (`418` bytes · `16` lines)
- Configures Vite bundler:
  - React plugin enabled for JSX/TSX fast refresh.
  - Development server configured to bind to port `5173` on localhost.
  - Proxy configuration routing `/api` calls to Node gateway (`http://127.0.0.1:3000`).

### `frontend/tsconfig.json` (`520` bytes · `22` lines)
- Configures TypeScript compiler:
  - `"target": "ES2022"`
  - `"jsx": "react-jsx"`
  - `"module": "ESNext"`
  - `"moduleResolution": "Bundler"`
  - `"strict": true`
  - `"noUnusedLocals": true`
  - `"noUnusedParameters": true`

### `frontend/index.html` (`465` bytes · `14` lines)
- Master HTML entry document mounting `<div id="root"></div>`.
- Loads Inter and JetBrains Mono fonts, sets favicon, and loads module `/src/main.tsx`.

---

## 3. Core Application Setup (`frontend/src/`)

### `frontend/src/main.tsx` (`241` bytes · `10` lines)
- DOM bootstrapper.
- Queries `document.getElementById('root')` and mounts `<React.StrictMode><App /></React.StrictMode>`.

### `frontend/src/App.tsx` (`3,758` bytes · `112` lines)
- Main application shell and tab router.
- State: `activeTab: Tab` where `type Tab = "home" | "classical" | "dl" | "agentic" | "decision" | "chat" | "auth" | "research" | "how-to-use"`.
- Features:
  - Header branding: "🩺 Fraud Intelligence · Mini-Project 2 · 2026".
  - Subsystem status indicator pills (Node API `:3000`, ML Service `:8000`, Agentic `:8020`, Portal `:8001`).
  - Tab navigation bar with active highlights and keyboard accessibility.
  - Dynamic content switching rendering the active feature view.
  - Footer with author credits, GitHub links, and documentation cross-links.

### `frontend/src/types.ts` (`2,316` bytes · `68` lines)
- Central TypeScript data contracts:
  - `DLPredictionRequest`: Encapsulates 11 clinical features required for inference.
  - `DLPredictionResponse`: Probability, prediction label, threshold, and latency.
  - `AgenticResponse`: Complete multi-agent trace, risk score, audit steps, and SIU triage route.
  - `MLMetricsRow`: Schema for classical model benchmark comparison tables.
  - `DLMetrics`: Validation and test metrics for deep learning models.
  - `User`: Authenticated investigator profile (`username`, `role`, `email`).

### `frontend/src/styles.css` (`33,449` bytes · `850` lines)
- Master stylesheet importing modular CSS stylesheets: `styles/base.css`, `styles/layout.css`, `styles/forms.css`, `styles/chat.css`, and `styles/responsive.css`.

---

## 4. Feature Pages (`frontend/src/pages/` — `9` Views)

### `HomePage.tsx` (`8,822` bytes · `215` lines)
- Executive project portal view.
- Displays platform architecture diagrams, real-time subsystem health status, quick links to test cases, and high-level summaries of Classical ML, Deep Learning, and Agentic AI results.

### `ClassicalMLPage.tsx` (`20,852` bytes · `490` lines)
- Classical Machine Learning inference laboratory.
- Features:
  - Dynamic model selector: Logistic Regression, Random Forest, XGBoost, HistGradientBoosting, Support Vector Machine.
  - Full claim intake form with real-time validation.
  - Pre-curated sample claim buttons ("Low-Risk Legitimate", "High-Risk Fraud", "Borderline Claim").
  - Live prediction gauge displaying calibrated probability of fraud.
  - XAI waterfall bar chart rendering top positive and negative risk drivers.
  - Full tabular benchmark comparison table reading metrics from `:8000` / `:3000`.

### `DLPage.tsx` (`19,823` bytes · `465` lines)
- Deep Learning inference laboratory.
- Features:
  - Model architecture selector: MLP (Baseline), ResidualMLP (Skip Connections), CNN1D (Convolutional Sequence), TabTransformer (Multi-Head Self-Attention), Autoencoder (Reconstruction Error).
  - Neural probability gauge and anomaly score indicators.
  - Side-by-side benchmark comparison cards displaying test accuracy, precision, recall, and PR-AUC.
  - Interactive ROC and Precision-Recall curve viewer.

### `AgenticPage.tsx` (`25,171` bytes · `580` lines)
- Standalone multi-agent investigation view.
- Features:
  - Sequences execution of the 6-agent deterministic chain.
  - Real-time agent status cards displaying per-agent latency and execution states.
  - Score gauge with colored risk brackets (Green `< 0.40`, Amber `0.40–0.70`, Red `>= 0.70`).
  - SIU triage badge: `APPROVED`, `FLAGGED_FOR_INVESTIGATION`, `ESCALATED_TO_SIU`.
  - Detailed audit trail log displaying timestamps, evaluated clinical rules, and proportional XAI attributions.

### `DecisionPage.tsx` (`22,447` bytes · `520` lines)
- Tier-2 Clinical Adjudication dashboard.
- Connects to Port 8001's LLM adjudication engine.
- Displays multi-provider failover status (OpenRouter, Groq, Gemini, Fireworks).
- Renders human-readable clinical rationale, medical necessity assessment, and fraud evidence summaries.

### `ChatPage.tsx` (`19,556` bytes · `440` lines)
- Multi-model Copilot chat interface.
- Allows clinicians and investigators to converse with the models.
- Features target scope selectors (`"all"`, `"ml"`, `"dl"`, `"agentic"`).
- Displays side-by-side model debates and consensus summaries formatted in Markdown.

### `AuthPage.tsx` (`18,512` bytes · `410` lines)
- User authentication and investigation history portal.
- Single-click demo login button for instant evaluator access.
- Registration and login forms with real-time error handling.
- Table of previously saved claim evaluations and adjudication notes.

### `ResearchPage.tsx` (`37,903` bytes · `780` lines)
- Interactive academic research paper portal.
- Renders the complete IEEE research paper with interactive vector figures, tables, methodology sections, and BibTeX citation export.

### `HowToUsePage.tsx` (`38,249` bytes · `820` lines)
- Interactive end-user manual and operational guide.
- Step-by-step walkthroughs for running inferences, understanding XAI waterfall plots, interpreting Agent K audit logs, and configuring API credentials.

---

## 5. UI Components & Agentic Submodules

### Shared Components (`frontend/src/components/`)
- `AuthPanel.tsx` (`6,175` B · `150` L): Mini authentication status widget in the header displaying user avatar, active role, and logout trigger.
- `ExecutionLog.tsx` (`6,077` B · `160` L): Live terminal-style execution log component displaying real-time API latency and request logs.
- `Icons.tsx` (`7,284` B · `190` L): SVG icon library (Brain, ShieldAlert, CheckCircle, FileText, Cpu, AlertTriangle, ChevronRight, Activity).
- `PipelinePreview.tsx` (`1,800` B · `50` L): Interactive SVG flowchart previewing data flow from raw claims to final adjudication.
- `ThemeToggle.tsx` (`735` B · `25` L): Smooth toggle switch alternating between dark and light themes.

### Agentic Components (`frontend/src/agentic/`)
- `AgentCard.tsx` (`1,281` B · `40` L): Card rendering individual agent state (Idle, Running, Completed, Warning) with latency badge.
- `AuditTrail.tsx` (`5,173` B · `130` L): Interactive timeline displaying sequential agent execution steps and evidence payloads.
- `ChatBox.tsx` (`9,378` B · `220` L): Chat interface with message streaming, code syntax highlighting, and quick prompt chips.
- `ScoreGauge.tsx` (`2,726` B · `75` L): SVG semi-circular gauge displaying calibrated fraud probability with animated needle.
- `AgenticDashboard.tsx` (`4,858` B · `120` L): Container component orchestrating agentic form inputs and output visualization.
- `ClaimInputForm.tsx` (`9,931` B · `240` L): Modular clinical intake form with field validation and pre-fill presets.
- `agents.ts` (`1,316` B · `35` L): Static metadata and descriptive cards for each of the 6 agents.

---

## 6. Client Libraries & Custom Hooks (`frontend/src/lib/`)

- `api.ts` (`4,279` bytes · `115` lines): HTTP client wrapper around `fetch()`. Configured with `credentials: "include"`, base URL resolution, and standardized JSON error decoding.
- `auth.ts` (`3,226` bytes · `90` lines): Authentication context and session state manager.
- `useApiHealth.ts` (`716` bytes · `25` lines): Custom hook polling `/api/health` across services with automatic reconnect logic.
- `useScrollReveal.ts` (`971` bytes · `30` lines): IntersectionObserver hook adding smooth reveal animations to page elements as they scroll into view.
- `useTheme.ts` (`1,269` bytes · `40` lines): Manages theme persistence in `localStorage` and synchronizes `data-theme` attribute on `document.documentElement`.

---

## 7. Modular Design System (`frontend/src/styles/`)

- `base.css` (`9,808` B · `260` L): Design tokens (colors, font scales, spacing, shadows, radius), dark/light CSS variables, reset rules.
- `layout.css` (`20,042` B · `520` L): Flexbox and CSS Grid scaffolding, sidebar navigation, container breakpoints, header layout.
- `forms.css` (`17,077` B · `440` L): Input fields, select dropdowns, toggles, buttons, error states, and slider styling.
- `chat.css` (`9,160` B · `240` L): Message bubbles, typing indicators, avatar styling, and Markdown block styling.
- `responsive.css` (`3,947` B · `110` L): Media queries optimizing layouts for mobile (`< 640px`), tablet (`640px–1024px`), and desktop (`> 1024px`).

---

**Navigation:** [← 05 Backend Gateway](05_BACKEND_FILES.md) · [00 File Index](00_FILE_INDEX.md) · [07 ML Service →](07_ML_SERVICE_FILES.md)
