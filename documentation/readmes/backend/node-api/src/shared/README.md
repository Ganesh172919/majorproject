# Backend Source Wire Contracts (`backend/node-api/src/shared/`)

## 1. Directory Overview

Holds internal TypeScript interfaces imported by Express routers under `backend/node-api/src/`.

- [`schemas.ts`](file:///c:/Users/RAVIPRAKASH/mini-project/backend/node-api/src/shared/schemas.ts) (25 lines): Defines `ClaimInput` (9 snake_case agentic fields including optional `diagnosis_codes` and `procedure_codes`) and `AgentResponse` (`prediction`, `fraud_score`, `model_name`, `feature_count`, `agent_id`, `audit_trail`). Compiled to `dist/shared/schemas.js`.
