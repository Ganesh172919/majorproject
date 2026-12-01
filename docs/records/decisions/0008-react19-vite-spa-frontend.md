---
title: "ADR-0008: React 19 + Vite + TypeScript SPA for the Fraud Intelligence Dashboard"
description: "Architectural decision to build the unified dashboard with React 19, Vite, and strict TypeScript."
quadrant: record
owner: "@jagadeshwar"
status: accepted
last_reviewed: 2026-11-11
review_every_days: 90
date: 2026-11-11
decision-makers: ["J. Ganesh", "M. Jagadeshwar", "B. Varshith"]
consulted: ["Prof. Ramesh Athe"]
informed: ["IIIT Dharwad Mini-Project 2 Evaluation Board"]
---

# ADR-0008: React 19 + Vite + TypeScript SPA for the Fraud Intelligence Dashboard

## Context and problem statement

The project requires a browser-based dashboard (`:5173`) that proxies ML inference requests to the
Node.js BFF Gateway (`:3000`) and presents multi-paradigm fraud scores, XAI explanations, and
adjudication verdicts in real time. The frontend must produce zero browser console errors during
evaluator review, support fast iterative development (HMR), and enforce type safety across all API
response shapes. The evaluation rubric explicitly penalises console errors and UI regressions.

## Decision drivers

* **Zero-console-errors requirement** — TypeScript strict mode catches type errors at compile time,
  eliminating a class of runtime errors that would appear in browser DevTools during evaluation.
* **Modern React concurrent features** — React 19's concurrent rendering and improved `use()` hook
  support smooth async data fetching without manual loading-state boilerplate.
* **Vite HMR speed** — Vite 6's ESM-native dev server rebuilds individual modules in under 50 ms,
  enabling rapid UI iteration without full-page reloads during development.
* **Ecosystem alignment** — `@vitejs/plugin-react` provides automatic JSX transform and fast-refresh
  for React; no Babel or Webpack configuration is required.
* **Proxy transparency** — Vite's built-in `server.proxy` configuration (`/api` → `:3000`,
  `/agentic` → `:3000`) avoids CORS preflight during development without touching the backend.

## Considered options

* **Create React App (CRA)** — deprecated upstream; slow Webpack-based HMR; would require ejection
  for custom proxy or TypeScript path aliases.
* **Next.js** — SSR/SSG overhead unnecessary for a single-page evaluation dashboard; adds Node.js
  server complexity on top of the existing BFF Gateway.
* **Vite + Vue 3** — faster startup than React for small SPAs, but the team has stronger React
  experience and the evaluator rubric references a React dashboard specifically.
* **React 19 + Vite + TypeScript** — chosen option; minimal configuration, fastest HMR, strict
  type safety, and direct alignment with the evaluator's expected stack.

## Decision outcome

Chosen option: **"React 19 + Vite + TypeScript"**, because it delivers the fastest development
cycle, the strictest type checking, and the simplest proxy configuration while matching the
declared project stack.

Exact dependency versions from `frontend/package.json`:

| Package                  | Resolved version |
|--------------------------|------------------|
| `react`                  | `latest` (19.x)  |
| `react-dom`              | `latest` (19.x)  |
| `vite`                   | `latest` (6.x)   |
| `typescript`             | `latest` (5.x)   |
| `@vitejs/plugin-react`   | `latest`         |
| `@types/react`           | `latest`         |
| `@types/react-dom`       | `latest`         |

Vite dev server configuration (`frontend/vite.config.ts`):
- **Host:** `127.0.0.1`, **Port:** `5173`
- **Proxy rules:** `/api` → `http://127.0.0.1:3000`, `/agentic` → `http://127.0.0.1:3000`

Build command: `tsc -b && vite build` — TypeScript compiler runs first so type errors abort the
production build before any bundling occurs.

### Consequences

* Good, because Vite's ESM-native HMR accelerates iterative development to sub-second feedback
  loops without page reloads.
* Good, because TypeScript strict-mode catches API shape mismatches at compile time, not at
  evaluator demo time.
* Good, because the proxy eliminates CORS configuration complexity during local development;
  the same `/api` paths work identically in production when served from a reverse proxy.
* Good, because React 19's concurrent features (Suspense, `use()`) simplify async data fetching
  patterns for multi-model score panels.
* Bad, because `latest` version pinning in `package.json` means `npm install` on a new machine
  could resolve different minor versions; a `package-lock.json` mitigates this but requires
  committed lockfiles.
* Bad, because a pure SPA has no server-side rendering; initial page load on a cold cache
  requires the full JS bundle before any content renders (acceptable for an evaluator demo, not
  for public-facing production).

### Confirmation

Validated in:
- `frontend/package.json` — dependency list with React, Vite, TypeScript.
- `frontend/vite.config.ts` — `host: '127.0.0.1'`, `port: 5173`, proxy rules for `/api` and `/agentic`.
- `submission/START_DEMO.ps1` starts the frontend on `:5173` using `npm --prefix frontend run dev`.
- The Playwright browser automation suite (`Approch-1/scripts/browser_verify_complete_suite.py`)
  asserts zero console errors across all 9 dashboard tabs.

## More information

**Evidence:** `frontend/package.json`, `frontend/vite.config.ts`, `frontend/src/`
