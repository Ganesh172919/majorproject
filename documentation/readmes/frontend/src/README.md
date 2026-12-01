# Frontend Source Code Architecture (`frontend/src/`)

## 1. Directory Purpose and Module Hierarchy

The `frontend/src/` directory contains the complete source code for the React 18 single-page web dashboard. Built using Vite and TypeScript, the application is strictly component-driven, responsive, and decoupled into discrete feature folders.

```mermaid
flowchart TD
    Main["main.tsx (DOM Bootstrapper)"] --> App["App.tsx (Navigation Shell & Tab Router)"]

    subgraph Views [Feature Pages]
        App --> Home["pages/HomePage.tsx"]
        App --> Classical["pages/ClassicalMLPage.tsx"]
        App --> DL["pages/DLPage.tsx"]
        App --> Agentic["pages/AgenticPage.tsx"]
    end

    subgraph Submodules [Supporting Modules]
        Agentic --> AgenticComponents["agentic/ (Cards, Gauge, Timeline, Copilot)"]
        Classical & DL & Agentic --> SharedComponents["components/ (Icons, Flowcharts, Theme)"]
        Classical & DL & Agentic --> Lib["lib/ (API Client, Health Polling, Theme Hook)"]
        App --> Styles["styles/ (Modular CSS Design System)"]
    end
```

---

## 2. File-by-File Technical Reference

### Root Source Files
- [`main.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/main.tsx):
  - Application entry point.
  - Queries `document.getElementById('root')` and calls `ReactDOM.createRoot()`.
  - Mounts `<React.StrictMode><App /></React.StrictMode>`.
- [`App.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/App.tsx):
  - Application shell component.
  - Manages active tab state: `type Tab = "home" | "classical" | "dl" | "agentic"`.
  - Header with branding ("🩺 Fraud Intelligence · Mini-Project 2 · 2026").
  - Dynamically switches main content between `<HomePage />`, `<ClassicalMLPage />`, `<DLPage />`, and `<AgenticPage />`.
- [`types.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/types.ts):
  - Data contracts for claims intake and inference:
    - `DLPredictionRequest`: Encapsulates 11 required claim features.
    - `DLPredictionResponse`: Model classification output and metadata.
    - `AgenticResponse`: Multi-agent prediction, fraud score, and audit trail list.
    - `MLMetricsRow`: Schema for classical benchmark table rows.
    - `DLMetrics`: Detailed validation and test metrics dictionary for deep learning architectures.
- [`vite-env.d.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/vite-env.d.ts):
  - TypeScript declaration file providing types for Vite environment variables (`import.meta.env`).
- [`styles.css`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/styles.css):
  - Global master stylesheet importing `styles/base.css`, `styles/layout.css`, `styles/forms.css`, `styles/chat.css`, and `styles/responsive.css`.

---

## 3. Subdirectories Reference

| Subfolder | Role & Documentation Link | Key Files |
|---|---|---|
| **`pages/`** | [**`pages/README.md`**](pages/README.md) | Feature views: `HomePage.tsx`, `ClassicalMLPage.tsx`, `DLPage.tsx`, `AgenticPage.tsx`. |
| **`agentic/`** | [**`agentic/README.md`**](agentic/README.md) | Agentic components: `AgentCard.tsx`, `AuditTrail.tsx`, `ScoreGauge.tsx`, `ChatBox.tsx`. |
| **`components/`** | [**`components/README.md`**](components/README.md) | Shared UI widgets: `Icons.tsx`, `PipelinePreview.tsx`, `ThemeToggle.tsx`. |
| **`lib/`** | [**`lib/README.md`**](lib/README.md) | API client and hooks: `api.ts`, `useApiHealth.ts`, `useTheme.ts`, `useScrollReveal.ts`. |
| **`styles/`** | [**`styles/README.md`**](styles/README.md) | Modular CSS design system: `base.css`, `layout.css`, `forms.css`, `chat.css`, `responsive.css`. |

> [!NOTE]
> **Current Source Sync (Verified 2026-11-11):**
> - [`App.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/App.tsx) (`61` lines) renders the brand banner **`Claim Fraud Lab · IIIT Dharwad`** and mounts [`ExecutionLog`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ExecutionLog.tsx) (`38` lines) beneath the active tab view.
> - Updated page implementations: [`HomePage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/HomePage.tsx) (`75` lines), [`ClassicalMLPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/ClassicalMLPage.tsx) (`378` lines), [`DLPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/DLPage.tsx) (`349` lines), and [`AgenticPage.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/pages/AgenticPage.tsx) (`247` lines). See [`pages/README.md`](pages/README.md) and [`components/README.md`](components/README.md).
