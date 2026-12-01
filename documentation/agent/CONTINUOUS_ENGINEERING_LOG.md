# Continuous Engineering Log (Canonical)

> **Document Role:** Canonical engineering audit trail, environmental baseline, executed commands, verification logs, and active continuation points for the Health Insurance Fraud Intelligence Platform.  
> **Repository:** `https://github.com/Ganesh172919/mini-project`  
> **Academic Context:** IIIT Dharwad B.Tech Mini-Project 2 (DSAI) — 6th Semester  
> **Faculty Adviser:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`)  
> **Authors & Ownership:**
> - **J. Ganesh (`23BDS024`):** Approach 1 (Classical ML & Portal :8001), ML Inference co-owner (:8000)
> - **M. Jagadeshwar (`23BDS033`):** Frontend React 19 (:5173), Node.js BFF Gateway (:3000), Approach 2 (PyTorch DL), ML Inference co-owner (:8000)
> - **B. Varshith (`23BDS011`):** Approach 3 (Agentic AI Microservice :8020)
> - **Shared Project Infrastructure:** Submission Package (:8080), Production Docs (`docs/`), Baseline Docs (`documentation/`), CI Guards (`scripts/`)

---

## 1. Active Baseline Environmental Snapshot

| Attribute | State / Value | Audit Method & Evidence |
|---|---|---|
| **Audit Date (UTC)** | `2026-11-11T23:55:00Z` | System timestamp check |
| **Workspace Root** | `c:\Users\RAVIPRAKASH\mini-project` | Filesystem inspection |
| **Git Working Tree Status** | Local checked-out snapshot (`.git` directory absent) | `git status` reports `fatal: not a git repository` |
| **Baseline Reference SHA** | `initial-baseline-2026-11-11` | `docs/_meta/baseline-sha.txt` |
| **Total Tracked & Relevant Files** | 1,208 files (935 active workspace files + 273 submission build artifacts) | `documentation/agent/FILE_INVENTORY.md` |
| **Total Workspace Volume** | 259,507,943 bytes (~247.49 MB) | Filesystem size aggregation |
| **Total Text Volume** | 1,236,858 lines | Line count analyzer |
| **Baseline Documentation Guard** | **145/145 files preserved** (144 intact, 1 enhanced `documentation/README.md`, 0 missing) | `python scripts/docs/check-no-deletions.py` (Exit Code 0) |
| **Documentation Freshness** | **80/80 production pages compliant** (0 overdue, valid Diátaxis front matter) | `python scripts/docs/doc-freshness.py` (Exit Code 0) |
| **Configuration Coverage** | **41/41 environment variables documented** (0 undocumented) | `python scripts/docs/check-config-coverage.py` (Exit Code 0) |
| **Service Boundaries & Topology** | Decoupled 6-tier architecture (:5173, :3000, :8000, :8001, :8020, :8080) | Confirmed via entrypoint inspections |
| **Playwright Browser Test Suite** | **9/9 dashboard tabs passing** | `python Approch-1/scripts/browser_verify_complete_suite.py` |

---

## 2. Service Boundaries, Port Assignments, and Invariants

```
                               ┌──────────────────────────────────────────────┐
                               │       Browser Client / Evaluator             │
                               └──────────────────────┬───────────────────────┘
                                                      │
                        ┌──────────────────────────────┼──────────────────────────────┐
                        │ :5173                        │ :8001                        │ :8080
                        ▼                              ▼                              ▼
             ┌──────────────────────┐       ┌──────────────────────┐       ┌──────────────────────┐
             │ Frontend SPA (React) │       │ Approach 1 Portal    │       │ Standalone Demo Lab  │
             │ Owned: Jagadeshwar   │       │ Owned: Ganesh        │       │ (Vanilla JS, Zero-dep│
             └──────────┬───────────┘       └──────────────────────┘       └──────────────────────┘
                        │ HTTP / REST
                        ▼
             ┌──────────────────────┐
             │ Backend Gateway BFF  │
             │ Node.js Express:3000 │
             │ Owned: Jagadeshwar   │
             └──────────┬───────────┘
                        │
        ┌───────────────┴───────────────┐
        │ HTTP / REST                   │ HTTP / REST
        ▼                               ▼
 ┌──────────────────────────────┐ ┌──────────────────────────────┐
 │ ML Inference Microservice    │ │ Approach 3 Agentic AI        │
 │ FastAPI (:8000)              │ │ FastAPI (:8020)              │
 │ Owned: Ganesh & Jagadeshwar  │ │ Owned: Varshith              │
 └──────────────────────────────┘ └──────────────────────────────┘
```

### Subsystem and Port Inventory

| Subsystem / Service | Port | Primary Protocol | Student Owner | Technologies | Role & Boundaries |
|---|:---:|:---:|---|---|---|
| **Frontend SPA** | `:5173` | HTTP / REST | M. Jagadeshwar (`23BDS033`) | React 19, TypeScript, Vite, Tailwind | Interactive dashboard with 9 feature tabs; proxies `/api` and `/agentic` to Gateway |
| **Backend Gateway BFF** | `:3000` | HTTP / REST | M. Jagadeshwar (`23BDS033`) | Node.js Express, TypeScript | Single point of ingress, cookie/bearer auth, rate limiting, route proxying |
| **ML Inference Microservice** | `:8000` | HTTP / REST | J. Ganesh (`23BDS024`) & M. Jagadeshwar | FastAPI, Pydantic, Scikit-learn, PyTorch | 29/28-feature inference engine for Classical and Deep Learning models |
| **Approach 1 Research Portal** | `:8001` | HTTP / REST | J. Ganesh (`23BDS024`) | FastAPI, Jinja2, SQLite, Scikit-learn | Dedicated classical ML experimentation hub, live adjudication, and analytics |
| **Approach 3 Agentic AI** | `:8020` | HTTP / REST | B. Varshith (`23BDS011`) | FastAPI, LangChain/LangGraph, Pydantic | Multi-agent clinical reasoning engine (6 specialized agents + consensus graph) |
| **Submission Demo Lab** | `:8080` | HTTP / REST | Shared Project Infrastructure | FastAPI, Vanilla JS (zero-dep) | Standalone evaluation environment, viva voce preparation, automated verify script |

### Invariant Rules (Strictly Preserved)

1. **Rule R1 — Baseline Documentation Immutability:**  
   Baseline documentation files (145 files tracked in `docs/_meta/baseline-manifest.txt` and `SUBMISSION_VERIFICATION_REPORT.md`) must NEVER be deleted, moved, or truncated. All additions must be made additively (e.g. in `documentation/agent/`).
2. **Rule R2 — Anti-Target Leakage:**  
   `ClaimStatus` represents the post-adjudication decision (`Approved`, `Denied`, `Pending`) and must NEVER enter any training pipeline, model preprocessor, or predictive feature vector.
3. **Rule R3 — Identifier Stripping:**  
   Patient/Provider identifiers (`ClaimID`, `PatientID`, `ProviderID`) and high-cardinality administrative codes (`DiagnosisCode`, `ProcedureCode`, `ProviderLocation`) must be stripped from feature vectors to prevent memorization and maintain genuine generalizability.
4. **Rule R4 — Architectural Decoupling:**  
   Approaches 1, 2, and 3 remain independently operable and deployable without circular cross-tier imports. All cross-tier communication occurs strictly over documented HTTP/REST endpoints.
5. **Rule R5 — Zero-Secret Exposure & Deterministic Fallback:**  
   No plaintext API keys may be committed (`.env.example` placeholders only). If external LLM provider credentials are unavailable, the system deterministically falls back to the in-process heuristic rule circuit breaker (`evaluateClinicalRulesFallback()`, latency <1ms).
6. **Rule R6 — CPU-Only Inference & Thread Bounding:**  
   All ML/DL models must execute reliably on standard CPU hardware without GPU prerequisites. Strict thread bounding is enforced across all runtimes:
   - Environment bounds: `OMP_NUM_THREADS='2'`, `MKL_NUM_THREADS='2'`, `OPENBLAS_NUM_THREADS='2'` (configured in `submission/START_DEMO.ps1`).
   - PyTorch runtime thread limit: `torch.set_num_threads(2)` (configured in `Approch-2-DL/scripts/dl_common.py`).
   - PyTorch device mapping: `map_location="cpu"` (configured in `ml-service/app/services/dl_service.py`).

---

## 3. Engineering Work Log & Command Execution Trail

### Cycle 1: Baseline Survey & Repository Audit (2026-11-11)

| Timestamp (UTC) | Command / Action | Working Directory | Exit Code | Observed Output / Result | Continuation Artifact |
|---|---|---|:---:|---|---|
| `2026-11-11T23:30:45Z` | `git status` | `c:\Users\RAVIPRAKASH\mini-project` | `1` | `fatal: not a git repository (or any of the parent directories): .git` | Documented VCS baseline state |
| `2026-11-11T23:31:04Z` | `python scripts/docs/check-no-deletions.py` | `mini-project` | `0` | Baseline Manifest Check: 145 files tracked. 144 intact, 1 enhanced, 0 missing. SUCCESS. | `check-no-deletions.py` PASS |
| `2026-11-11T23:31:19Z` | `python scripts/docs/doc-freshness.py` | `mini-project` | `0` | Checked 80 pages across `docs/`. 0 problem(s). SUCCESS. | `doc-freshness.py` PASS |
| `2026-11-11T23:31:26Z` | `python scripts/docs/check-config-coverage.py` | `mini-project` | `0` | Scanned code and env files. 0 undocumented variable(s) of 41 found. SUCCESS. | `check-config-coverage.py` PASS |
| `2026-11-11T23:32:00Z` | Comprehensive File Inventory Audit | `mini-project` | `0` | Scanned all 1,199 initial files, classified by 10 domains, computed SHA-256 and byte sizes. | `proposed_FILE_INVENTORY.md` |
| `2026-11-11T23:35:00Z` | Continuous Engineering Log Survey | `mini-project` | `0` | Drafted initial environmental baseline and audit trail proposal. | `proposed_CONTINUOUS_ENGINEERING_LOG.md` |
| `2026-11-11T23:50:44Z` | Explorer 1 Full Workspace Audit Refresh | `mini-project` | `0` | Refreshed inventory generator (`generate_inventory_v2.py`) capturing exact 1,208 files, refined Data/Metric classification. | `.agents/teamwork/teamwork_explorer_m1_1/verified_FILE_INVENTORY.md` |

### Cycle 2: Milestone 1 Deployment & Guard Verification (2026-11-11 / 2026-11-12)

| Timestamp (UTC) | Command / Action | Working Directory | Exit Code | Observed Output / Result | Continuation Artifact |
|---|---|---|:---:|---|---|
| `2026-11-11T23:53:49Z` | `New-Item -ItemType Directory -Force "documentation/agent"` | `mini-project` | `0` | Directory `documentation/agent` successfully created without modifying any baseline documentation. | `documentation/agent/` |
| `2026-11-11T23:53:57Z` | Deploy Canonical File Inventory | `mini-project` | `0` | Deployed authoritative `documentation/agent/FILE_INVENTORY.md` (260,636 bytes, 1,292 lines, 1,208 files cataloged with SHA-256, student owners, VCS status). | `documentation/agent/FILE_INVENTORY.md` |
| `2026-11-11T23:55:00Z` | Deploy Canonical Engineering Log | `mini-project` | `0` | Deployed canonical `documentation/agent/CONTINUOUS_ENGINEERING_LOG.md` incorporating baseline environment, Git SHA, topology, invariants, and command trail. | `documentation/agent/CONTINUOUS_ENGINEERING_LOG.md` |
| `2026-11-11T23:55:15Z` | `python scripts/docs/check-no-deletions.py` | `mini-project` | `0` | Baseline Manifest Check: 145 files tracked. 144 intact, 1 enhanced, 0 missing. SUCCESS: All baseline documentation files are preserved. | Documentation Guard PASS |
| `2026-11-11T23:55:25Z` | `python scripts/docs/doc-freshness.py` | `mini-project` | `0` | 0 problem(s). Validated all 80 Diátaxis production pages. | Freshness Guard PASS |
| `2026-11-11T23:55:35Z` | `python scripts/docs/check-config-coverage.py` | `mini-project` | `0` | 0 undocumented variable(s) of 41 found. Complete environment variable parity verified. | Config Guard PASS |

---

## 4. Active Continuation Points & Action Plan

### Completed Milestones
- **[x] Milestone 1: Full Repository Audit & Baseline Documentation**
  - Canonical `documentation/agent/FILE_INVENTORY.md` deployed (1,208 files classified across 11 subsystems).
  - Canonical `documentation/agent/CONTINUOUS_ENGINEERING_LOG.md` deployed with full architecture, invariants, and audit trail.
  - All repository guard scripts passing with zero violations (145/145 baseline documentation files intact).

### Handoff to Milestone 2: Vertical Slice Hardening & Feature Contract Verification
1. **Feature Contract & Anti-Leakage Verification:**
   - Validate 29-feature baseline contract (`docs/reference/ai/29-feature-contract.md`) and 28-feature intake contract (ablation removing retrospective `Cluster`).
   - Confirm runtime exclusion of `ClaimStatus` and descriptive identifiers (`ClaimID`, `PatientID`, `ProviderID`, high-cardinality codes) across `ml-service/app/schemas/claims.py` and `Approch-1/src/config.py`.
2. **CPU-Only Inference & Portability Verification:**
   - Confirm CPU execution for classical model checkpoints (`.joblib` in Approach 1) and PyTorch checkpoints (`.pt` in Approach 2) with bounded thread configurations (`OMP_NUM_THREADS='2'`, `torch.set_num_threads(2)`).
   - Verify deterministic heuristic fallback (`evaluateClinicalRulesFallback()`) when external LLM credentials are absent.
3. **Submission Package Resolution:**
   - Restore/generate `submission/website/dist/examples.json` required by `submission/scripts/verify.py` and package deliverables.
