# Shared UI Components (`frontend/src/components/`)

## 1. Directory Overview

This directory houses modular, reusable UI components shared across the application.

---

## 2. File-by-File Technical Reference

### [`Icons.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/Icons.tsx)
- **Role:** Centralized inline SVG icon suite.
- **Components:**
  - `ShieldIcon`: Represents fraud prevention, security, and verification.
  - `StethoscopeIcon`: Represents healthcare, clinical context, and medical procedures.
  - `BrainIcon`: Represents deep learning and neural network architectures.
  - `RobotIcon`: Represents autonomous agentic AI and multi-agent workflows.
  - `ActivityIcon`: Represents operational metrics, health checks, and telemetry.
  - `CheckIcon` & `AlertIcon`: Status indicators for valid claims, validation warnings, and fraud alerts.
- **Design Philosophy:** Uses clean, zero-dependency inline SVG vectors that automatically scale with parent CSS typography and inherit theme colors (`currentColor`).

### [`PipelinePreview.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/PipelinePreview.tsx)
- **Role:** Interactive visualization of the data ingestion and transformation pipeline.
- **Visual Nodes:**
  1. *Raw Claim Ingestion:* 11 required fields extracted from incoming filings.
  2. *Pre-Processing Contract:* Date decomposition (`ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`), standard scaling of numerical predictors, and one-hot encoding of categorical variables.
  3. *Model Evaluation:* Parallel evaluation across tree ensembles, support vector machines, and neural networks.
  4. *Clinical Adjudication:* Cost-sensitive threshold evaluation and LLM reasoning.

### [`ThemeToggle.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ThemeToggle.tsx)
- **Role:** Accessible dark/light mode toggle button.
- **Implementation:**
  - Consumes `useTheme()` hook.
  - Toggles between `'dark'` and `'light'` modes.
  - Smoothly updates CSS custom properties defined in `styles/base.css`.

### [`ExecutionLog.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/components/ExecutionLog.tsx)
- **Role:** Live client-side API request execution log (`38` lines), mounted in [`App.tsx`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/App.tsx).
- **Implementation:**
  - Wraps `window.fetch` in memory to record IST (`Asia/Kolkata`) timestamps, HTTP method + pathname, status codes (`NETWORK ERROR` on failure), and round-trip latency in milliseconds (`performance.now()`), retaining up to 30 entries and rendering the latest 8 rows.
  - Explicitly excludes request bodies, query strings, cookies, and credentials from the logged telemetry.
