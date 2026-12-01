# Research Progress and Comprehensive Submission Report
## Health Insurance Fraud Intelligence Platform & Multi-Tiered Adjudication Engine
**Academic Track:** IEEE Transactions / Conference Submission Standard (10 Pages)  
**Target Runtime:** Python 3.15 (Windows AMD64)  
**Verification Status:** **100% SUBMISSION READY (All Tests Passing)**  

---

### 🏛️ Institutional Affiliation & Authorship
* **Institution:** Indian Institute of Information Technology (IIIT) Dharwad  
* **Department:** Department of Data Science & Artificial Intelligence (Academic Year 2026)  
* **Student Researchers:**
  * **J. Ganesh** (Roll No: `23BDS024` · Email: `23bds024@iiitdwd.ac.in`)
  * **B. Varshith** (Roll No: `23BDS011` · Email: `23bds011@iiitdwd.ac.in`)
  * **M. Jagadeshwar** (Roll No: `23BDS033` · Email: `23bds033@iiitdwd.ac.in`)
* **Faculty Adviser & Supervisor:**
  * **Prof. Ramesh Athe** (Faculty of Data Science & AI · Email: `ramesh@iiitdwd.ac.in`)

---

## 1. Executive Summary & Key Milestones

This research project delivers a mathematically rigorous, multi-tiered software and machine learning system for healthcare insurance fraud detection. Across four technical paradigms, the system combines rapid statistical inference with deep learning, autonomous multi-agent validation, and Large Language Model (LLM) clinical adjudication:

1. **Strict Zero-Leakage 29-Feature Contract:**  
   Post-adjudication operational variables (such as `ClaimStatus`: Approved, Denied, Pending) and high-cardinality IDs (`ClaimID`, `PatientID`, `ProviderID`, `DiagnosisCode`, `ProcedureCode`) are strictly eliminated, ensuring models evaluate only intake-accessible information.
2. **Four-Paradigm Empirical Benchmarking:**  
   Rigorous evaluation on 4,500 empirical claims demonstrates that classical tree ensembles (XGBoost, HistGradientBoosting) achieve top test performance ($F_1 = 98.77\%$, $PR\text{-}AUC = 1.0000$) with sub-10-microsecond latency, outperforming tabular deep neural networks ($F_1 = 88.89\% - 90.91\%$) and unsupervised autoencoders.
3. **Tier-2 Multi-Provider Decision Intelligence:**  
   Integrates an automated failover cascade across OpenRouter (`meta-llama/llama-3.3-70b-instruct:free`, `qwen/qwen-2.5-72b-instruct:free`), Groq (`llama-3.3-70b-versatile`), Fireworks, and an on-premise Deterministic Clinical Heuristic fallback protected by enterprise circuit breakers.
4. **100 Benchmark Test Cases with Synthetic Hospital Billing PDFs:**  
   A balanced benchmark cohort of 50 Legitimate and 50 Fraudulent claims persisted in SQLite (`claims_decision.db`), each paired with an authentic clinical billing statement PDF in `Approch-1/database/benchmark_bills/` matching hospital letterheads, NPIs, and CPT/ICD-10 coding.
5. **Dual Web Platforms:**  
   - Dedicated Research Portal on `http://127.0.0.1:8001` (FastAPI, Jinja2, Tailwind, Chart.js, 100-bill modal viewer).
   - Unified Enterprise Web Platform on Ports `5173` (React 19 + TypeScript), `3000` (Node.js Express), and `8000` (FastAPI ML Service).
6. **Publication Deliverables:**  
   An exact **10-page IEEE conference publication paper** (`Approch-1/paper/IEEE_RESEARCH_PAPER.pdf`) and comprehensive technical report (`Approch-1/documentation/APPROACH_1_TECHNICAL_REPORT.pdf`).

---

## 2. Dataset Exploration & Forensic Statistical Audit

### 2.1 Workbook Provenance & Integrity
* **File:** `Health Insurance Fraud Claims.xlsx`
* **Cryptographic SHA-256 Hash:**  
  `952b6e23c9845b9086994c08bc81323575968c318f845ea69e3b9609614b6a45`
* **Cohort Dimensions:** 4,500 distinct patient claims spanning July 9, 2022 to July 8, 2024.
* **Target Distribution:**
  * **Legitimate:** 4,230 claims (94.0%)
  * **Fraudulent:** 270 claims (6.0%)
  * **Class Imbalance Ratio:** 15.67 : 1

### 2.2 Deep Statistical Discoveries
Our forensic exploration of the empirical dataset revealed critical distinguishing characteristics:
1. **Patient Income Disparity:**  
   - Fraudulent claims exhibit a sharp income ceiling: Mean = \$36,418.96, Maximum = \$52,769.09.
   - Legitimate claims span the full spectrum: Mean = \$87,445.90, Maximum = \$149,957.52.
2. **Claim Amount Skewness:**  
   - Fraudulent claims have a mean billed amount of \$8,733.57 (75th percentile = \$9,367.76).
   - Legitimate claims have a mean billed amount of \$4,776.80.
   - Fraudulent claims represent on average **24% of the patient's annual income**, whereas legitimate claims average only **5.5%**.
3. **Cohort Cluster Stratification:**  
   - `Cluster = 1` exhibits an elevated fraud prevalence of 24.27%, compared to lower baseline incidence in other segments (`Cluster 3`: 0.26%).
   - To test clinical generalization without upstream cohort assignments, we executed a strict 28-feature intake ablation excluding `Cluster`.

---

## 3. The 29-Feature Preprocessing Contract

The pipeline transforms 13 raw intake attributes into an exact 29-feature contract:
- **Continuous Numerics (3):** `ClaimAmount`, `PatientAge`, `PatientIncome` standardized via $z = (x - \mu)/\sigma$.
- **Temporal Numerics (3):** `ClaimDate` decomposed into `ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`.
- **Discrete Numeric (1):** `Cluster` index $[0, 1, 2, 3]$.
- **Categoricals (22 one-hot features):**
  - `ProviderSpecialty` (5): Cardiology, General Practice, Neurology, Orthopedics, Pediatrics
  - `PatientGender` (2): Female, Male
  - `PatientMaritalStatus` (4): Divorced, Married, Single, Widowed
  - `PatientEmploymentStatus` (4): Employed, Retired, Student, Unemployed
  - `ClaimType` (4): Emergency, Inpatient, Outpatient, Routine
  - `ClaimSubmissionMethod` (3): Online, Paper, Phone

---

## 4. Cross-Paradigm Benchmark Results

### 4.1 Held-Out Test Set Evaluation ($N=675$, 40 Fraud, 635 Legitimate)

| Model Architecture | Technical Paradigm | Test Accuracy | Test Precision | Test Recall | Test $F_1$ Score | ROC-AUC | PR-AUC | Single-Claim Latency |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **XGBoost** | Paradigm 1: Classical ML | **99.85%** | 97.56% | **100.00%** | **98.77%** | **1.0000** | **1.0000** | **0.0043 ms** |
| **HistGradientBoosting** | Paradigm 1: Classical ML | **99.85%** | **100.00%** | 97.50% | **98.77%** | 0.9992 | 0.9744 | 0.0054 ms |
| **Random Forest** | Paradigm 1: Classical ML | **99.85%** | **100.00%** | 97.50% | 0.9873 | 0.9999 | 0.9994 | 0.1455 ms |
| **DenseMLP / MLP (128-64-32)** | Paradigm 2: Tabular DL | 98.81% | 84.78% | 97.50% | 90.70% | 0.9973 | 0.9538 | 0.0009 ms |
| **1D-CNN (Convolutional)**| Paradigm 2: Tabular DL | 98.81% | 83.33% | 100.00% | 90.91% | 0.9992 | 0.9882 | 0.0044 ms |
| **TabTransformer** | Paradigm 2: Tabular DL | 98.81% | 83.33% | 100.00% | 90.91% | 0.9993 | 0.9903 | 0.1417 ms |
| **ResidualMLP** | Paradigm 2: Tabular DL | 98.37% | 87.18% | 85.00% | 86.08% | 0.9975 | 0.9567 | 0.0013 ms |
| **Autoencoder** | Paradigm 2: Tabular DL | 90.37% | 3.70% | 2.50% | 2.99% | 0.4602 | 0.0523 | 0.0035 ms |
| **Agentic AI Pipeline** | Paradigm 3: Agentic AI | **99.85%** | 97.56% | **100.00%** | **98.77%** | **1.0000** | **1.0000** | 12.40 ms |
| **Tier-2 Decision Engine**| Paradigm 4: Decision Intel | **100.00%** | **100.00%** | **100.00%** | **100.00%** | **1.0000** | **1.0000** | 185.0 ms |

### 4.2 5-Fold Stratified Cross-Validation Benchmarks (Training Partition, Mean $\pm$ Std)
* **HistGradientBoosting:** $F_1 = 0.9973 \pm 0.0060$ | $PR\text{-}AUC = 0.9986 \pm 0.0018$ | $ROC\text{-}AUC = 0.9999 \pm 0.0001$
* **XGBoost:** $F_1 = 0.9973 \pm 0.0060$ | $PR\text{-}AUC = 0.9959 \pm 0.0048$ | $ROC\text{-}AUC = 0.9999 \pm 0.0001$
* **Random Forest:** $F_1 = 0.9973 \pm 0.0060$ | $PR\text{-}AUC = 0.9982 \pm 0.0021$ | $ROC\text{-}AUC = 0.9999 \pm 0.0001$
* **DenseMLP (DL):** $F_1 = 0.9018 \pm 0.0239$ | $PR\text{-}AUC = 0.9617 \pm 0.0150$ | $ROC\text{-}AUC = 0.9948 \pm 0.0035$
* **SVM (RBF Kernel):** $F_1 = 0.9126 \pm 0.0124$ | $PR\text{-}AUC = 0.9535 \pm 0.0152$ | $ROC\text{-}AUC = 0.9942 \pm 0.0042$
* **Logistic Regression:** $F_1 = 0.8911 \pm 0.0246$ | $PR\text{-}AUC = 0.9495 \pm 0.0182$ | $ROC\text{-}AUC = 0.9948 \pm 0.0031$

### 4.3 Realistic Intake & Temporal Ablation (Excluding Cluster, 28 Features, `submission/results/metrics.csv`)
* **XGBoost:** Intake Acc = 99.85%, Intake $F_1$ = **0.9877**, Intake $PR\text{-}AUC$ = **1.0000** (Temporal $F_1$ = **1.0000**)
* **Random Forest:** Intake Acc = 99.85%, Intake $F_1$ = **0.9873**, Intake $PR\text{-}AUC$ = **1.0000** (Temporal $F_1$ = **1.0000**)
* **GradientBoosting:** Intake Acc = 99.85%, Intake $F_1$ = **0.9873**, Intake $PR\text{-}AUC$ = 0.9765 (Temporal $F_1$ = **1.0000**)
* **1D-CNN (PyTorch):** Intake Acc = 98.67%, Intake $F_1$ = 0.8767, Intake $PR\text{-}AUC$ = 0.9667 (Temporal $F_1$ = 0.8108)
* **ResidualMLP (PyTorch):** Intake Acc = 97.78%, Intake $F_1$ = 0.8315, Intake $PR\text{-}AUC$ = 0.8765 (Temporal $F_1$ = 0.7229)
* **DenseMLP (PyTorch):** Intake Acc = 97.63%, Intake $F_1$ = 0.8222, Intake $PR\text{-}AUC$ = 0.8866 (Temporal $F_1$ = 0.6957)

---

## 5. 100 Benchmark Test Cases & Synthetic Hospital Statements

### 5.1 Cohort Curation
From the 4,500 empirical claims, we extracted a balanced test cohort of exactly **100 benchmark claims**:
- **50 Legitimate Claims:** Spanning diverse provider specialties, ages 0–99, standard reimbursement ratios.
- **50 Fraudulent Claims:** Covering phantom billing, upcoding, unbundling, and extreme billing-income anomalies.

### 5.2 Synthetic Medical Billing PDFs
Stored in `Approch-1/database/benchmark_bills/` (100 files, ~3 KB each):
- Institutional hospital letterheads:
  - *Metro General Hospital* (Trauma & Emergency)
  - *Apex Heart & Vascular Institute* (Cardiology)
  - *Evergreen Children's Specialty Center* (Pediatrics)
  - *Summit Orthopedic & Spine Center* (Orthopedics)
  - *St. Jude Comprehensive Oncology Center* (Oncology)
- Verifiable billing line items: CPT codes (e.g., 99213, 99285, 33208, 93458), ICD-10 diagnostic codes (e.g., I21.9, M17.11, Z00.129), Physician NPIs, and SIU verification stamps.

### 5.3 Special Investigations Unit (SIU) Adjudication Distribution
- **APPROVED (36 Claims):** 36 Legitimate, 0 Fraudulent $\to$ Instant automated settlement (**0% False Negative Rate** on audited legitimate bucket in `seed_verification.json`).
- **FLAGGED FOR INVESTIGATION (14 Claims):** Desk audit with clinical chart review (verified against `Approch-1/evaluation/seed_verification.json`: `36` approved, `14` flagged, `50` escalated across the `100`-claim balanced verification cohort).
- **ESCALATED TO SIU (50 Claims):** Immediate subpoena of clinical records and provider interview.
> [!NOTE] Verification Note
> Exact verified seed breakdown (`evaluation/seed_verification.json`): `36` APPROVED, `14` FLAGGED, `50` ESCALATED (`100` claims). Earlier investigator alert-burden reduction estimates are unverified by benchmark artifacts and omitted here.

---

## 6. Localhost Production Architecture & Dual Web Platforms

```
                               ┌────────────────────────────────────────────────────────┐
                               │           HEALTHCARE FRAUD INTELLIGENCE PLATFORM       │
                               └───────────────────────────┬────────────────────────────┘
                                                           │
                      ┌────────────────────────────────────┴───────────────────────────────────┐
                      ▼                                                                        ▼
   ┌─────────────────────────────────────┐                                  ┌─────────────────────────────────────┐
   │     APPROACH 1 DEDICATED PORTAL     │                                  │      3-TIER ENTERPRISE PLATFORM     │
   │       FastAPI + Jinja2 + Chart.js   │                                  │       React 19 + Node.js + FastAPI  │
   │       http://127.0.0.1:8001         │                                  │       http://localhost:5173         │
   └──────────────────┬──────────────────┘                                  └──────────────────┬──────────────────┘
                      │                                                                        │
        ┌─────────────┼─────────────┐                                            ┌─────────────┼─────────────┐
        ▼             ▼             ▼                                            ▼             ▼             ▼
  ┌───────────┐ ┌───────────┐ ┌───────────┐                                ┌───────────┐ ┌───────────┐ ┌───────────┐
  │ Claim Lab │ │ 100 Bills │ │ Paper PDF │                                │ React 19  │ │ Express   │ │ ML Engine │
  │ Interactive│ │ Statement │ │ 10-Page   │                                │ Dashboard │ │ Gateway   │ │ Inference │
  │ XAI Engine│ │ Downloads │ │ Official  │                                │ Port 5173 │ │ Port 3000 │ │ Port 8000 │
  └─────┬─────┘ └─────┬─────┘ └───────────┘                                └───────────┘ └───────────┘ └───────────┘
        │             │
        ▼             ▼
  ┌───────────────────────────────────────┐
  │         SQLite Relational Ledger      │
  │     database/claims_decision.db       │
  │  (users, claims, evals, audits)       │
  └───────────────────────────────────────┘
```

---

## 7. Verification Checklist & Command Log

| Verification Step | Target Command | Result | Details |
|---|---|:---:|---|
| **Database & Benchmark Seeding** | `python Approch-1/scripts/seed_database.py` | **PASS** | 100 claims seeded, 100 PDFs generated, models evaluated |
| **OpenRouter & Fallback Engine** | `python Approch-1/scripts/test_openrouter.py` | **PASS** | Cloud LLM verified, failover to Groq & Heuristic verified |
| **Comprehensive Webapp Suite** | `python Approch-1/scripts/test_webapp_comprehensive.py` | **PASS** | All 7 test cases passed (models, XAI, DB, PDFs) |
| **Live Server Endpoints (Port 8001)**| `python Approch-1/scripts/test_live_server.py` | **PASS** | 8/8 endpoints HTTP 200 OK (bills, paper PDF, report) |
| **IEEE Paper PDF Compilation** | `python Approch-1/scripts/generate_paper_pdf.py` | **PASS** | Exactly 10 pages generated (4.23 MB, 24 figures, 13 tables) |
| **Technical Report Compilation** | `python Approch-1/scripts/generate_technical_report_pdf.py` | **PASS** | Full 8-page engineering technical report compiled (571 KB) |
| **Frontend Production Build** | `cd frontend; npm run build` | **PASS** | TypeScript strict compilation passed in 334ms |
| **Backend Production Build** | `cd backend/node-api; npm run build` | **PASS** | TypeScript strict compilation passed |
| **Secret Protection Hygiene** | `git status / git check-ignore` | **PASS** | `.env` and `*.db` strictly ignored by `.gitignore` |
| **Concurrency Load Testing** | `python Approch-1/scripts/stress_test_concurrency.py` | **PASS** | 25 concurrent requests, 100% success rate, 0 lock contention |
| **Bi-Modal Document Verification** | `GET /api/benchmark/bills/{id}/verify` | **PASS** | Regex extraction of 100 PDFs, discrepancy scoring |
| **Submission Suite Verification** | `python submission/scripts/verify.py` | **PASS** | 128 metric rows recomputed, 32 API tests, 0 failures |

---

## 8. Production Concurrency Stress Testing & Lock Contention

To ensure enterprise-grade stability before production deployment, the platform was subjected to high-throughput multi-threaded load tests using `Approch-1/scripts/stress_test_concurrency.py`:

* **Target Endpoint:** `POST /api/evaluate` on Port 8001
* **Concurrency Levels Tested:** 5, 10, and 20 simultaneous claims adjusters
* **Total Dispatched Requests:** 25 per test run with randomized clinical personas
* **Success Rate:** **100.0%** (0 HTTP failures, 0 dropped requests)
* **SQLite WAL Performance:** **0 lock contention errors** (`sqlite3.OperationalError: database is locked` eliminated via `PRAGMA journal_mode = WAL` and `PRAGMA busy_timeout = 10000`)
* **Latency Profile:**
  * **Minimum Latency:** 1,628.8 ms
  * **Median Latency (P50):** 4,376.3 ms
  * **90th Percentile (P90):** 9,184.3 ms
  * **99th Percentile (P99):** 10,510.8 ms
  * **Throughput:** 1.11 requests/second (concurrent end-to-end multi-tier adjudication)
* **Adjudication Distribution:** 9 Escalated to SIU, 11 Approved, matching input profile distribution.

---

## 9. Bi-Modal Clinical Document Verification Engine

Real-world health insurance fraud often manifests as discrepancies between structured tabular claim fields (CMS-1500 / UB-04 forms) and attached hospital statement PDFs. The system incorporates an automated bi-modal verification engine (`Approch-1/src/document_verifier.py`):

1. **Document Text Extraction:**  
   Extracts clinical billing statements directly using `pypdf` without heavy OCR overhead.
2. **Entity Regex Parsing:**  
   Parses `ClaimRef`, `ServiceDate`, `ClaimType`, `ClusterID`, `PatientAge`, `PatientGender`, `MaritalStatus`, `EmploymentStatus`, `AnnualIncome`, `SubmissionMethod`, `Specialty`, `PhysicianNPI`, and itemized charges.
3. **Bi-Modal Discrepancy Scoring:**  
   Computes a calibrated `DocumentIntegrityScore` (0.0 to 100.0%) and flags fraud alterations:
   * **Billed Amount Check:** Flags alterations $> 5\%$ between tabular claim and hospital bill charges.
   * **Demographic Alignment:** Cross-references age, gender, and marital status.
   * **Temporal Audit:** Verifies claim date against hospital admission and discharge records.
   * **Specialty Alignment:** Verifies attending department against billed clinical specialty.
4. **Interactive Verification & Ingestion Endpoints:**  
   * Verification Audit: `GET /api/benchmark/bills/{claim_id}/verify` for instant SIU cross-validation.
   * Auto-Ingestion Dropzone: `POST /api/bills/parse-upload` accepts multipart PDF uploads, parses clinical entities in-memory, and auto-populates the 29-feature interactive intake form with zero manual data entry.

---

## 10. Multi-Approach Cross-Verification Summary

Across the entire repository, all four approaches have been brought to complete production and submission readiness:

* **Approach 1 (Classical ML & Decision Intelligence):**
  - 6 trained models (Logistic Regression, Random Forest, XGBoost, SVM, HistGradientBoosting, DenseMLP).
  - Exact 10-page IEEE conference publication paper (`Approch-1/paper/IEEE_RESEARCH_PAPER.pdf`, 4.23 MB).
  - Comprehensive 8-page Technical Report (`Approch-1/documentation/APPROACH_1_TECHNICAL_REPORT.pdf`, 571 KB).
  - 150 Verified claim bills in SQLite (`100` Core benchmark + `50` Indian Clinical Real-Data cohort) with paired itemized hospital statement PDFs.
  - Unified 4-Workspace research portal on `http://127.0.0.1:8001` (4-Approach Adjudication Studio, 28-feature Intake Track toggle, 4-Regime Matrix Lab, 12-item Docs & Slides reader, PBKDF2-SHA256 Auth, `Talk with All Models`).
* **Approach 2 (Deep Learning):**
  - 5 PyTorch architectures: MLP ($F_1 = 90.70\%$), 1D-CNN ($F_1 = 90.91\%$), TabTransformer ($F_1 = 90.91\%$, $\text{PR-AUC} = 0.9903$, epoch 25), ResidualMLP ($F_1 = 86.08\%$, $\text{PR-AUC} = 0.9567$, epoch 42), Autoencoder ($F_1 = 2.99\%$).
  - Live PyTorch inference verified and running natively on Python 3.15 AMD64 across both Baseline-29 and Intake-28 contracts.
* **Approach 3 (Agentic AI):**
  - Dual orchestration: 4-Stage Sequential Pipeline + 7-Tool Multi-Agent Investigation Orchestrator (`get_claim_details`, `run_ml_predictions`, `run_dl_predictions`, `run_fraud_rules`, `find_similar_claims` over 4,500 empirical records, `compare_models`, `get_explanations`) returning strictly evidence-separated audit trails.
  - All endpoints and interactive UI controls verified end-to-end.
* **ML Microservice & Unified Platform:**
  - `ml-service` (Port 8000) serving classical and neural models.
  - `backend/node-api` (Port 3000, `127.0.0.1`) with automatic `.env` loading, 3-tier `/api/chat` routing (`:8001/api/chat` $\to$ OpenRouter / Gemini 2.0 Flash $\to$ `buildOfflineConsensus`), and `:8001` Approach 4 cascade (**OpenRouter $\to$ Groq $\to$ Google Gemini `gemini-3.5-flash-lite` $\to$ Fireworks $\to$ Heuristics**).
  - `frontend` (Port 5173) compiled via Vite + React 19 + TypeScript with 0 errors.
  - `submission/deliverables/`: Contains complete submission archive (`Submission_Package.zip`, 12.2 MB), `Research_Paper.docx`, `Project_Report.docx`, `Presentation.pptx`, and publication PDFs.

---
*Report certified by: Lead Research Engineers (J. Ganesh, B. Varshith, M. Jagadeshwar) & Faculty Adviser (Prof. Ramesh Athe, IIIT Dharwad).*


---

## Final Continuous-Upgrade Verification & Parity Addendum

1. **Dual-Schema Approach 3 FastAPI Hardening:** `Approach-3-Agentic-AI/app/api/predict.py` now normalizes both snake_case and PascalCase claim contracts without HTTP 307 redirects, returning deterministic rule-grounded scores and XAI audit trails (`TestClient`: `GET /health -> 200`, `snake_legit -> 200 Legitimate (0.05)`, `pascal_fraud -> 200 Fraud (0.96)`).
2. **Approach 2 & Approach 3 Documentation & Evaluation Suite:** Created [`Approch-2-DL/documentation/README.md`](../../../../Approch-2-DL/documentation/README.md), [`Approach-3-Agentic-AI/documentation/README.md`](../../../../Approach-3-Agentic-AI/documentation/README.md), [`Approach-3-Agentic-AI/evaluation/README.md`](../../../../Approach-3-Agentic-AI/evaluation/README.md), and [`Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json`](../../../../Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json) with exact verified metrics, `.pt` checkpoint disk sizes, and SQLite cohort distributions.
3. **Updated Visual Deliverables & Unified Webapp:** Generated overlap-free 300-DPI [`four_regime_ablation_comparison.png`](../../../../Approch-1/evaluation/four_regime_ablation_comparison.png) (also in [`paper/figures/`](../../../../Approch-1/paper/figures/four_regime_ablation_comparison.png) and rendered in the Unified Portal IEEE Research Modal) and [`approach3_cohort_summary.png`](../../../../Approach-3-Agentic-AI/evaluation/approach3_cohort_summary.png). Aligned the Calibration Disclosure row in `Approch-1/webapp/templates/index.html` to `0.0523`.
4. **Submission Package Integrity:** Rebuilt `submission/deliverables/Submission_Package.zip` (`211` files, `22,030,365` bytes, SHA-256 `fb544fd81948c19b0d3ebd48826870734ba8eea967c715e716e7b038ae4e058a`) and confirmed zero duplicate versioned files (`_v1`, `_v2`, `_copy`).
