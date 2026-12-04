# Health Insurance Fraud Intelligence Platform

**Decision testing update: 5 December 2026.** [Public Case Audit and decision verification](docs/how-to/public-case-and-decision-testing.md) distinguish a documented public scheme from unavailable patient inputs. Portal inference and standalone agentic requests now require explicit consumed fields. Decision Model and Evidence Explorer validate request bindings and model/policy consistency before rendering results; full-scope decisions expose measured DL and Agent K evidence. Current website: eighteen pages.

**Website functionality update: 5 December 2026.** [Claim Intake and complete model sensitivity](docs/how-to/claim-intake-and-sensitivity.md) add a guided claim-entry page with exact paise reconciliation, explicit optional model context and verified saved-case links. Decision Model displays all thirteen historical sensitivity groups separately from twelve-group intake TreeSHAP. Model provenance now identifies the actual scoring forest rather than its template tree. Use the [current submission record](submission/CURRENT_SUBMISSION.md) for executed checks and limitations.

**Code functionality update: 4 December 2026.** The new [Fraud Review Workbench](docs/how-to/prepayment-review.md) screens account-scoped claim history with seven operational methods, immutable screening snapshots, bounded evidence-agent tools, model explanations and a versioned reviewer timeline. Open `?tab=prevention` in the platform. These software checks do not establish clinical fraud accuracy or state-of-the-art superiority. The existing submission ZIP and manuscript remain the previous verified research snapshot; the workbench source and its separate test receipts are in the working project.

The [chat and decision explanation workflow](docs/how-to/chat-decision-explanations.md) adds **Evidence Explorer** and **Model Status**, complete decision-policy traces, exact-claim-bound supporting TreeSHAP and counterfactual checks, and a zero-price ceiling on the fixed free Decisions models. Chat and the floating assistant expose measured audits instead of dropping them into a text-only answer.

The [review operations workflow](docs/how-to/review-queue-and-documents.md) adds **Review Queue** and **Document Checks**: latest-case filtering, amendment exclusions, links into versioned investigations, private local file inspection, exact decimal invoice checks and evidence-based document review plans. Duplicate-document lookup is now account-scoped, and optional retention is disclosed accurately.

The [claim amendment workflow](docs/how-to/claim-lineage.md) adds **Claim Lineage**, exact version deltas and links to current/historical cases. Full-ledger validation prevents competing replacements even with optional history comparison off. The operational agent rechecks amendment state and authentication after model work before returning a recommendation.

**Research snapshot: 3–4 December 2026.** Start with the [current submission and results](submission/CURRENT_SUBMISSION.md), [submission guide](submission/SUBMISSION_GUIDE.md),
[executed audit](submission/SUBMISSION_AUDIT.md), [revised paper](submission/deliverables/IEEE_RESEARCH_PAPER.pdf)
and [documentation prompt](submission/DOCUMENTATION_PROMPT.txt). The revised paper verifies 32 shared
checkpoints and 128 metric rows. The validation-selected intake Random Forest has test F1 0.9873
(39 TP, 0 FP, 1 FN). The historical 29-feature model suite is a separate experiment.
These are retrospective internal workbook results; external state-of-the-art performance is unproven.
Private data and secrets stay local and are excluded from the shareable submission archive.
The supplementary [TabM experiment](submission/results/modern_baseline.json) adds six modern
checkpoints across three fixed training seeds and two regimes. Its seed-ensemble F1 is 0.9639
for intake and 0.9863 for the temporal test; all seed outcomes and paired uncertainty are retained.
The [supplementary audit](submission/deliverables/RESEARCH_AUDIT.md) finds that a
post-hoc depth-two amount/income rule fits all 4,500 observed labels without error.
This is an in-sample shortcut diagnostic, not proof of how labels were generated
or of clinical validity. A separate 25-fold classical experiment reports 425 fits.

[![Build Status](https://img.shields.io/badge/build-passing-brightgreen.svg)]()
[![Python](https://img.shields.io/badge/python-3.15_tested-blue.svg)]()
[![Node](https://img.shields.io/badge/node-24.16_tested-green.svg)]()
[![React](https://img.shields.io/badge/react-19.3-61dafb.svg)]()
[![License](https://img.shields.io/badge/license-Academic%20Evaluation-orange.svg)](LICENSE)

> **A research portal for human claim review that combines classical ML, PyTorch, Agent K and structured OpenRouter Decisions.**

---

## 1. Executive Summary & Capabilities

Expanded as a **B.Tech Major Project in Data Science & AI** at the owner's request on 3 December 2026. Existing team attribution lists **Prof. Ramesh Athe** (`ramesh@iiitdwd.ac.in`) as faculty adviser. The expanded scope does not assert institutional approval, a semester allocation or completed meetings.

- **Approach 1 (Classical ML & Portal):** 6 classifiers (`XGBoost`, `RandomForest`, `GradientBoosting`, `SVM`, `LogisticRegression`, `DenseMLP`) use a 29-feature contract excluding outcomes and identifiers. Cluster provenance is unverified. Legacy XGBoost replay: **F1 = 0.9877, ROC AUC = 1.0000** at threshold 0.5.
- **Approach 2 (Deep Learning):** Five original PyTorch architectures (`TabTransformer`, `CNN1D`, `ResidualMLP`, `MLP`, `Autoencoder`). Legacy CNN1D and TabTransformer both have F1 0.9091, with AP 0.9882 and 0.9903 respectively. The six new TabM checkpoints are a separate supplementary experiment.
- **Approach 3 (Agentic AI System):** Agent K validates input, executes bounded model/rule/retrieval tools and records provenance. Its legacy scalar score has F1 0.9756; its broader referral policy is evaluated separately. Feature-deviation bars do not automatically constitute SHAP.
- **Approach 4 (Decision Model).** Respan Span-01 Lite and Parallel Decisions Fast supply typed review evidence. Local screening rules provide a recommendation when the cloud is unavailable.
- **Fraud Review Workbench:** Reused invoices, repeated services, overlapping admissions, line-item discrepancies, invoice ceilings, supplied coverage dates and bounded peer-amount comparisons produce evidence for human review. Saved runs support explicit amendments, fresh-history rescreening, notes and version-checked case transitions. The agent can execute the frozen classifier, twelve grouped SHAP explanations and actual counterfactual rechecks when complete model context is supplied. Missing context never produces a guessed score.

---

## 2. Tested 5-Minute Quickstart

### Complete local platform

After the documented dependency setup, run:

```powershell
.\submission\START_PLATFORM.ps1
# Open http://127.0.0.1:3000
```

The gateway serves the compiled React application and supervises two ML
instances, four portal instances and the independent agentic service: eight
service processes in total. All bind to loopback by default. `-Demo` explicitly
enables public synthetic demo accounts. `-Lan` is a separate exposure opt-in;
the agreed default for this project is this PC only. `-SkipBuild` requires
existing compiled output. Port conflicts are reported rather than stopping
unrelated applications.

The interface is English (en-IN), INR and IST. The fixed factor 83 preserves
model-unit inputs; it is a demo mapping, not a verified exchange rate. Public
Data & Validation presents 23 attributed national observations from four
official sources. They provide context and no individual fraud labels.
Cloud summaries require current optional consent and configured credentials;
local inference and labelled local review remain available without cloud use.

### Local account-only demonstration

See the [local research portal tutorial](docs/tutorials/run-local-portal-demo.md) for setup, a health check, and a synthetic claim walkthrough.

Run `.\submission\START_DEMO.ps1 -Production` and open [the portal](http://127.0.0.1:8001/). Create an account and sign in. The service binds to loopback and disables seeded sign-ins. The four-approach evaluator uses local rules by default.

Open the [Gemini Model Lab](http://127.0.0.1:8001/?workspace=gemini) to compare all eleven checkpoints with Agent K and the Decision Model. The Submission Library previews the IEEE paper, slides, and [Major Project Report](http://127.0.0.1:8001/?workspace=library&doc=report). Historical mini-project artifacts remain in the library with their original context.

Choose **Investigate with Gemini** in the Agent K workspace for synthetic examples. With current optional cloud consent and an available configured provider, it summarizes measured evidence and preserves the local review route. Provider failure or absent consent selects a labelled local summary. Use [Decision Studio](http://127.0.0.1:8001/?workspace=decision) for configured provider evidence or local review rules. Current cloud availability has not been measured by the offline verification.

The Model Lab shows the fitted checkpoint and feature count for each live score. Expand **Workbook holdout results** for the measured comparison. In Decision Studio, select a named model and enable **Try the other cloud model if the selected model fails** to use a second cloud model before local rules.

Run `python Approch-1/scripts/backup_ledger.py --restore-drill` for an online SQLite snapshot and a restore test against a disposable copy. Backups stay in the local `Approch-1/database/backups/` directory.

The evaluation uses the project workbook and synthetic claims. A company pilot needs an independent labelled sample, a human-review workflow, and agreed data handling and access controls before using customer claims.

### Prerequisites
- Verification runtime: Python 3.15.0 and Node.js v24.16.0. The historical shared-model training manifest records Python 3.12.14 separately.
- The installed Vite 8.4.0 package requires Node.js `^20.19.0 || >=22.12.0`; Node 18 is insufficient for this frontend. Other Python/runtime combinations require their own compatibility check.
- Use the supplied dependency files and Node lockfiles. Full workbook reproduction requires the authorized private source separately; the data-free laboratory runs at :8080.

### Quick Launch (PowerShell)

```powershell
# 1. Clone repository and navigate to root
cd c:\Users\RAVIPRAKASH\mini-project

# 2. Launch the research portal on port 8001
.\submission\START_DEMO.ps1
```

```powershell
# For full multi-service development, launch microservices in separate terminals:
# Terminal 1: Python ML Microservice
python -m uvicorn app.main:app --app-dir ml-service --host 127.0.0.1 --port 8000

# Terminal 2: Agentic AI Microservice
python -m uvicorn app.main:app --app-dir Approach-3-Agentic-AI --host 127.0.0.1 --port 8020

# Terminal 3: Node API Gateway
npm --prefix backend/node-api run dev

# Terminal 4: React 19 Frontend Dashboard
npm --prefix frontend run dev
```

Open your browser to:
- **Unified Single-Website Platform (9 Tabs):** [http://127.0.0.1:5173](http://127.0.0.1:5173)
- **Approach 1 Research Portal:** [http://127.0.0.1:8001](http://127.0.0.1:8001)

---

## 3. Architecture at a Glance

```mermaid
flowchart TB
    classDef client fill:#3b82f6,stroke:#1d4ed8,stroke-width:2px,color:#fff;
    classDef gateway fill:#6366f1,stroke:#4338ca,stroke-width:2px,color:#fff;
    classDef compute fill:#10b981,stroke:#047857,stroke-width:2px,color:#fff;
    classDef persistence fill:#f59e0b,stroke:#b45309,stroke-width:2px,color:#fff;
    classDef external fill:#ec4899,stroke:#be185d,stroke-width:2px,color:#fff;

    User([Research Reviewer]):::client -->|Loopback HTTP :3000 / optional configured HTTPS| Web[Compiled React 19 SPA\n9 Views plus Privacy]:::client
    Web -->|Same-origin REST / JSON| Gateway[Express BFF Gateway :3000\nPortal Auth + Bounded Admission]:::gateway
    Gateway -->|HTTP Proxy| ML[FastAPI ML Service :8000\nXGBoost + TabTransformer]:::compute
    Gateway -->|HTTP Proxy| Agentic[Agentic Service :8020\n6-Agent Forensic Chain]:::compute
    Gateway -->|Auth Proxy| Hub[Approach 1 Research Hub :8001\nAgent K 7-Tool Consensus]:::compute
    Hub --> DB[(SQLite WAL\nusers / claims / evaluations / audits / sessions)]:::persistence
    Hub -.->|Current optional consent| LLM{{Configured Cloud Evidence\nLabelled Local Fallback}}:::external
```

See [Architecture Overview](docs/explanation/architecture/overview.md) for detailed C4 diagrams and [Data Flow](docs/explanation/architecture/data-flow.md) for sequence traces.

---

## 4. Documentation Map by Persona

| Persona | "I want to..." | Recommended Starting Point |
|---|---|---|
| **New Developer** | Set up the entire platform locally in 15 minutes | [Getting Started Tutorial](docs/tutorials/getting-started.md) |
| **Contributor** | Run unit, integration, and browser verification tests | [Run Tests How-To](docs/how-to/develop/run-tests.md) |
| **API Consumer** | Integrate with Express Gateway and ML endpoints | [API Gateway Reference](docs/reference/api/gateway.md) |
| **On-Call Operator** | Troubleshoot an outage or port conflict at 3 a.m. | [Incident Runbooks](docs/runbooks/index.md) |
| **Security Reviewer** | Inspect data flow, trust boundaries, and STRIDE model | [Threat Model (STRIDE)](docs/records/threat-models/system-stride.md) |
| **AI / ML Auditor** | Review model evaluation, feature contracts, and datasheets | [System Card](docs/records/model-cards/system-card.md) |

---

## 5. Technology Stack & Key Results

| Component | Technology | Role | Default port | Measured scope |
|---|---|---|---|---|
| Frontend | React 19.3, Vite 8.4, TypeScript | Compiled SPA; Vite for development | `:3000` (`:5173` dev) | Nine-tab and 360-pixel English browser checks |
| API Gateway | Node.js, Express, TypeScript | Portal authentication, INR boundary, bounded proxying | `:3000` | Current route timings in `submission/results/capacity_final.json`; development fallback is off in the production launcher |
| Classical ML | Scikit-learn, XGBoost | Tabular Classifiers & XAI | `:8001` | **XGBoost ($F_1 = 0.9877$, AP $= 1.0$)** |
| Deep Learning | PyTorch 2.0+ | Tabular Neural Networks | `:8000` | **TabTransformer ($F_1 = 0.9091$)** |
| Agentic AI | FastAPI, Pydantic, NetworkX | 7-Tool Consensus & 6-Agent Chain | `:8020` | **Agent K ($F_1 = 0.9756$)** |
| Decision support | OpenRouter Decisions and local rules | Respan Span-01 Lite and Parallel Decisions Fast | `:8001` | Audited local fallback |

---

## 6. Community & Project Governance

- [CONTRIBUTING.md](CONTRIBUTING.md) — How to contribute, branching, and pull request checklist.
- [SECURITY.md](SECURITY.md) — Vulnerability reporting, scope, and AI safety disclosure.
- [SUPPORT.md](SUPPORT.md) — Getting help, FAQ, and academic viva assistance.
- [CHANGELOG.md](CHANGELOG.md) — Version history following Keep a Changelog.
- [Master Documentation Hub](documentation/README.md) & [Production Docs](docs/index.md) — Complete documentation index.

**Evidence:** `submission/START_DEMO.ps1`, `SUBMISSION_VERIFICATION_REPORT.md`, `Approch-1/webapp/app.py`

## 7. Research and verification boundaries

The current paper, report, defense and evidence registry distinguish the legacy
29-feature suite, the 32-checkpoint shared-regime experiment, six supplementary
TabM checkpoints, 425 repeated-CV fits, paired currency/metadata experiments and
the public-source sensitivity replay. Their cohorts and operating policies are
different. Agreement, anomaly scores, referral accuracy and cloud prose are not
interchangeable fraud-detection results.

The current AI audit matches 792 authenticated scores against frozen checkpoints. The major-project extension adds a bounded evidence investigator with verified TreeSHAP, uncertainty, source references and counterfactual rechecks. Its 675-case study and 275 rechecks pass; the 256 referrals include 216 legitimate-labelled cases (policy F1 0.27027). This retained workload result is separate from classifier accuracy. Sixteen new unit checks, ten investigator browser scenarios and all 173 E2E checks pass.

The current v4 capacity observation returned 7,564 responses with 0 errors at 100 active users / 1,000 accounts and met its measured hold targets. Latest three 50-login bursts all succeeded; 0/3 missed 5,000 ms p95, worst 2593.79 ms. Prior misses remain recorded. No causal speedup, production readiness, clinical accuracy or state-of-the-art superiority is established. Read [the current submission](submission/CURRENT_SUBMISSION.md).

The privacy notice remains draft pending grievance contact and faculty review.
Deployment identity and external labelled claims remain unverified. Raw sources,
row-level derivatives, accounts, uploads, credentials and local backups stay
private and release-excluded. All protected baseline documentation and original
model/bill artifacts remain intact. See the [current verification receipt](submission/results/work_order_verification.json)
for executed checks and [exact reproduction commands](submission/SUBMISSION_GUIDE.md).

## IEEE conference methods study

The current manuscript focuses on matched routing policies and evidence-integrity limits: 1,350 reused validation/test cases, eight fixed policies and fifteen controlled fault families. The website displays all twelve attribution groups and the checked study, including 72 accepted coherent corruptions. Nine research units, nineteen frontend tests and four publication-browser scenarios pass. Read [the measured study](docs/records/evaluations/2026-12-publication-study.md), [current submission](submission/CURRENT_SUBMISSION.md) and [IEEE author checklist](submission/IEEE_SUBMISSION_CHECKLIST.md). External clinical accuracy and SOTA superiority remain unestablished.
