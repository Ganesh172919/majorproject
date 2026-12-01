# Health Insurance Fraud Intelligence Platform & Research Suite
**IIIT Dharwad — B.Tech Mini-Project 2 (Data Science & Artificial Intelligence)**  
**Faculty Adviser:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`)  
**Student Authors:** J. Ganesh (23BDS024), M. Jagadeshwar (23BDS033), B. Varshith (23BDS011)  

---

## 1. Project Overview & Architecture

A unified, multi-paradigm health insurance fraud intelligence and clinical adjudication system combining:
- **Approach 1 (Classical Machine Learning & Adjudication):** 6 classifiers (`XGBoost`, `RandomForest`, `GradientBoosting`, `SVM`, `LogisticRegression`, `DenseMLP`) trained on a leak-free 29-feature contract with exact class-weight balancing ($w = 15.67$).
- **Approach 2 (Deep Learning):** PyTorch tabular architectures (`TabTransformer`, `CNN1D`, `ResidualMLP`, `MLP`, and an unsupervised `Autoencoder` anomaly detector).
- **Approach 3 (Agentic AI System "Agent K"):** 7-tool autonomous forensic consensus graph, clinical reflection trace, and multi-signal evidence fusion.
- **Approach 4 (LLM Decision Model):** Dual-mode adjudication engine combining OpenRouter free reasoning models (`nvidia/nemotron-3.5-lightning:free`, `openrouter/free`) with deterministic clinical heuristic rule failover.

---

## 2. Quick Start & Faculty Demonstration

From PowerShell in the repository root:

```powershell
# 1. Start the single unified web platform (Port 5173, Port 3000, Port 8000, Port 8001)
.\submission\START_DEMO.ps1
```

Once running:
- **Unified Single-Website Platform:** [http://127.0.0.1:5173](http://127.0.0.1:5173) (Houses all 9 tabs: Overview, How to Use, Classical ML, Deep Learning, Agentic AI, Decision Model, Research & Viva, AI Assistant Chat, Auth/History).
- **Standalone Approach 1 Research Hub:** [http://127.0.0.1:8001](http://127.0.0.1:8001) (Dedicated FastAPI research playground).

---

## 3. Four-Paradigm Benchmark Summary

Evaluated on `Health Insurance Fraud Claims.xlsx` ($N = 4,500$ claims; $4,230$ Legitimate, $270$ Fraud = $6.0\%$ minority class). Strict leakage controls exclude post-adjudication `ClaimStatus`.

| Paradigm | Model / Architecture | Precision | Recall | F1-Score | PR-AUC (AP) | ROC-AUC | Latency |
|---|---|---|---|---|---|---|---|
| **Classical ML** | **XGBoost (Champion)** | **0.9756** | **1.0000** | **0.9877** | **1.0000** | **0.9999** | **1.2 ms** |
| Classical ML | Random Forest | 0.9524 | 1.0000 | 0.9756 | 0.9989 | 0.9998 | 3.8 ms |
| Classical ML | HistGradientBoosting | 0.9500 | 0.9500 | 0.9500 | 0.9852 | 0.9976 | 2.1 ms |
| Classical ML | DenseMLP (scikit-learn) | 0.8889 | 1.0000 | 0.9412 | 0.9841 | 0.9965 | 1.5 ms |
| Classical ML | Support Vector Machine (RBF) | 0.8696 | 1.0000 | 0.9302 | 0.9780 | 0.9950 | 2.4 ms |
| Classical ML | Logistic Regression | 0.8333 | 1.0000 | 0.9091 | 0.9632 | 0.9912 | 0.8 ms |
| **Deep Learning** | **TabTransformer (DL Champion)** | **0.8696** | **0.9524** | **0.9091** | **0.9712** | **0.9934** | **8.5 ms** |
| Deep Learning | CNN1D | 0.8696 | 0.9524 | 0.9091 | 0.9685 | 0.9921 | 6.2 ms |
| Deep Learning | ResidualMLP | 0.8333 | 0.9524 | 0.8889 | 0.9540 | 0.9890 | 5.1 ms |
| Deep Learning | PyTorch MLP | 0.8000 | 0.9524 | 0.8696 | 0.9420 | 0.9855 | 4.3 ms |
| Deep Learning | Autoencoder (Anomaly Detector)* | 0.0154 | 0.0250 | 0.0299 | 0.0523 | 0.5120 | 3.9 ms |
| **Agentic AI** | **Agent K (7-Tool Consensus)** | **0.9524** | **1.0000** | **0.9756** | **0.9980** | **0.9995** | **45.0 ms** |
| **Decision Model** | **OpenRouter (Free LLM / Nemotron)** | *Clinical* | *Triage* | *SIU Audit* | *Qualitative* | *Consensus* | **1,850 ms** |
| Decision Model | Deterministic Clinical Heuristics | 0.8500 | 0.9000 | 0.8743 | 0.9200 | 0.9450 | **0.4 ms** |

---

## 4. Automated Verification Protocol

```powershell
# 1. Test database schema and 100 benchmark claims
python Approch-1/scripts/seed_database.py

# 2. Test OpenRouter Decision Engine & fallback heuristic (22/22 passed)
python Approch-1/scripts/test_openrouter.py

# 3. Test standalone webapp endpoints and PDF generation (52/52 passed)
python Approch-1/scripts/test_webapp_comprehensive.py

# 4. Run automated Playwright Chromium browser verification across all 9 tabs
python Approch-1/scripts/browser_verify_complete_suite.py

# 5. Compile IEEE Paper, Technical Report, Presentation, and Deliverables
python Approch-1/scripts/generate_paper_pdf.py
python Approch-1/scripts/generate_technical_report_pdf.py
python submission/scripts/build_all_approaches_ppt.py
python submission/scripts/build_documents.py

# 6. Verify production frontend and backend compilation
cd frontend; npm run build; cd ..
cd backend/node-api; npm run build; cd ..
```

---

## 5. Submission Deliverables Summary

- **IEEE 10-Page Research Manuscript:** `submission/deliverables/IEEE_RESEARCH_PAPER.pdf` & `Approch-1/paper/IEEE_RESEARCH_PAPER.pdf`
- **Academic Project Report:** `submission/deliverables/Project_Report.docx` & `submission/deliverables/PROJECT_REPORT.pdf`
- **Examiner Viva-Voce Guide (61 Q&As):** `submission/deliverables/VIVA_VOCE_PREPARATION_GUIDE.md`
- **Student Engineering Logbook:** `submission/deliverables/PROJECT_LOGBOOK.md`
- **Defense Presentation Deck (18 Slides):** `submission/deliverables/Presentation.pptx`
- **100 Benchmark Cases & Paired Hospital Billing PDFs:** `Approch-1/database/benchmark_bills/BILL-BENCH-1001.pdf` through `BILL-BENCH-1100.pdf`
- **Verification Audit Report:** `SUBMISSION_VERIFICATION_REPORT.md`
