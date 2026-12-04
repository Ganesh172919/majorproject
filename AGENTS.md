# AGENTS.md — Guidance for Autonomous AI Coding Agents

**Project:** Health Insurance Fraud Intelligence Platform  
**Target:** AI Coding Agents (Claude Code, Antigravity, Gemini CLI, Cursor, Copilot)  
**Strict Mandate:** Preserve documentation integrity, honor architectural boundaries, prevent target leakage.

---

## 1. Project Map & Service Boundaries

```
mini-project/
├── frontend/               # React 19 + TypeScript + Vite (:5173). Owned by Jagadeshwar.
├── backend/node-api/       # Node.js + Express BFF Gateway (:3000). Owned by Jagadeshwar.
├── ml-service/             # FastAPI ML Inference Microservice (:8000). Owned by Ganesh/Jagadeshwar.
├── Approch-1/              # Classical ML & Dedicated Webapp (:8001). Owned by Ganesh.
├── Approch-2-DL/           # PyTorch Deep Learning Models. Owned by Jagadeshwar.
├── Approach-3-Agentic-AI/  # Standalone Agentic FastAPI Microservice (:8020). Owned by Varshith.
├── submission/             # Standalone Laboratory & Viva Package (:8080).
├── documentation/          # Baseline Documentation Root (145 files — IMMUTABLE).
└── docs/                   # Production Documentation Tree (Diátaxis Architecture).
```

---

## 2. Exact Commands to Build, Test, and Run

### Production platform (localhost by default)

```powershell
.\submission\START_PLATFORM.ps1
# Explicit opt-ins: -Demo enables seeded local demo accounts; -Lan exposes only
# the gateway to the private LAN. -SkipBuild requires existing compiled output.
```

This new launcher starts the gateway (serving the compiled SPA), ML, portal and
agentic services. `START_DEMO.ps1` below actually starts only the Approach-1
portal on :8001; its `-IncludeLegacyStack` option prints additional commands.
The older full-stack comment is retained as historical guidance, not a claim
about that script's current behavior.

### Run Full Stack Local Demo
```powershell
# Unified student launcher (binds :5173, :3000, :8000, :8001)
.\submission\START_DEMO.ps1
```

### Run Microservices Independently
```powershell
# Terminal 1: ML Inference Microservice
python -m uvicorn app.main:app --app-dir ml-service --host 127.0.0.1 --port 8000

# Terminal 2: Agentic Microservice
python -m uvicorn app.main:app --app-dir Approach-3-Agentic-AI --host 127.0.0.1 --port 8020

# Terminal 3: Node API Gateway
npm --prefix backend/node-api run dev

# Terminal 4: React Frontend
npm --prefix frontend run dev
```

### Run Automated Verification Suites
```powershell
# 1. Documentation Preservation Guard (MUST PASS before any commit)
python scripts/docs/check-no-deletions.py

# 2. Browser 9-Tab Test Suite (Playwright Chrome)
python Approch-1/scripts/browser_verify_complete_suite.py

# 3. Documentation Freshness and Coverage Checkers
python scripts/docs/doc-freshness.py
python scripts/docs/check-config-coverage.py
```

---

## 3. Strict "NEVER DO" List for AI Agents

1. **NEVER DELETE OR REWRITE BASELINE DOCUMENTATION:** All 145 files in `documentation/` and `SUBMISSION_VERIFICATION_REPORT.md` must remain intact. Always add new documentation additively.
2. **NEVER INTRODUCE TARGET LEAKAGE:** `ClaimStatus` represents post-adjudication status (`Approved`, `Denied`, `Pending`). It must NEVER enter any training pipeline or model preprocessor.
3. **NEVER PASS DESCRIPTIVE IDENTIFIERS TO MODELS:** `ClaimID`, `PatientID`, and `ProviderID` must be stripped from feature vectors to prevent memorization.
4. **NEVER COMMIT REAL API KEYS:** Placeholders only (`.env.example`).
5. **NEVER MODIFY BINARY MODEL CHECKPOINTS DIRECTLY:** Retrain models via documented scripts; do not hex-edit `.joblib` or `.pt` files.
6. **NEVER ASSUME A SINGLE MODEL MONOLITH:** Respect the multi-paradigm decoupling (Approach 1 != Approach 2 != Approach 3).

---

## 4. Documentation References

- [System Profile](docs/_meta/system-profile.md)
- [System Architecture](docs/explanation/architecture/overview.md)
- [29-Feature Contract Reference](docs/reference/ai/29-feature-contract.md)
- [API Gateway Reference](docs/reference/api/gateway.md)
- [Incident Runbooks](docs/runbooks/index.md)

**Evidence:** `submission/START_DEMO.ps1`, `Approch-1/scripts/browser_verify_complete_suite.py`, `scripts/docs/check-no-deletions.py`
