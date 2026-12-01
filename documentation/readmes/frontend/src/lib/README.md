# Frontend Utility Libraries & Custom Hooks (`frontend/src/lib/`)

## 1. Directory Overview

This directory provides API communication clients, custom React hooks, and browser state management utilities.

---

## 2. File-by-File Technical Reference

### [`api.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/api.ts)
- **Role:** Centralized HTTP API client for communication with the Node.js Gateway.
- **Interfaces:**
  - `ChatMessage`: Role (`"user" | "assistant"`) and string content.
  - `ClaimPayload`: 11 input attributes plus optional diagnostic and procedure codes.
  - `AuditTrailEntry`: Represents an immutable stage execution record.
  - `PredictionResult`: Model verdict, bounded fraud score, agent ID, and audit trail list.
- **Functions:**
  - `postJson<T>(url, body, timeoutMs)`: Generic fetch wrapper. Enforces an `AbortController` timeout budget (default: 20,000 ms). Intercepts HTTP non-200 responses and extracts structured `{ error: string, detail?: string }` JSON messages.
  - `predictClaim(payload: ClaimPayload)`: Dispatches POST request to `/agentic/predict`, validating response integrity and returning `PredictionResult`.
  - `sendChatMessage(message: string, history: ChatMessage[])`: Dispatches POST request to `/api/chat`, returning the assistant's string response.

### [`useApiHealth.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/useApiHealth.ts)
- **Role:** Custom React hook for live service availability monitoring.
- **Implementation:**
  - Periodically polls `GET /api/health` every 15 seconds.
  - Returns `{ isHealthy: boolean, uptime: number, loading: boolean }`.
  - Enables real-time UI indicator badges (Online, Degraded, Offline).

### [`useTheme.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/useTheme.ts)
- **Role:** Custom React hook managing application color theme.
- **Implementation:**
  - Reads theme preference from `localStorage.getItem("theme")` (defaulting to system preference via `window.matchMedia`).
  - Toggles between `'light'` and `'dark'`.
  - Synchronizes the `.dark` class on the root HTML `document.documentElement`.

### [`useScrollReveal.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/frontend/src/lib/useScrollReveal.ts)
- **Role:** Animation hook using `IntersectionObserver`.
- **Implementation:**
  - Detects when target DOM elements scroll into the viewport.
  - Adds CSS transition classes to trigger smooth fade-in and slide-up effects.
