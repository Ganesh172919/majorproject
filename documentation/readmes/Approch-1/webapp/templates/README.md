# Clinical Adjudication Portal Templates (`Approch-1/webapp/templates/`)

## 1. Directory Overview

Holds Jinja2 HTML templates rendered by [`Approch-1/webapp/app.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/app.py) (`FastAPI` + `Jinja2Templates`).

- [`index.html`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/templates/index.html) (`253,825` bytes, `3,490` lines): Complete interactive Clinical Adjudication UI styled with offline-bundled Tailwind CSS (`app.css`), Chart.js `4.4.8`, FontAwesome `6.4.0`, and [`static/research.js`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/webapp/static/research.js). Houses:
  - Interactive claim input form + 4 one-click sample claim loaders + PDF invoice auto-fill upload dropzone (`POST /api/bills/parse-upload`).
  - Simultaneous 6-model Classical/DenseMLP consensus cards + Cross-Paradigm Synthesis view (Approach 2 PyTorch DL Suite & Approach 3 4-Stage Agentic Trail).
  - Live Chart.js horizontal XAI waterfall chart (`explain_single_claim()`) and LLM clinical verdict + SIU actions panel.
  - Persistent SQLite audit history table + one-click Forensic Dossier PDF download button (`GET /api/claims/{id}/dossier`).
  - Interactive modals and account/chat controls: **IEEE Paper & Benchmarks (`benchmarkModal`)**, **150 Benchmark Bills Explorer & Verifier (`billsModal` via `openBillsModalBtn`)**, **Batch Triage Portfolio Service (`batchModal`)**, PBKDF2 authentication controls (`openLoginBtn`, `openRegisterBtn`, `openMyHistoryBtn`), Indian Agentic Cohort summary (`loadIndianAgenticSummaryCard()`), and **"Talk with All Models"** panel (`POST /api/chat`).
