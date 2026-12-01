# Submission Pipeline & Automation Scripts (`submission/scripts/`)

## 1. Directory Overview

This directory contains the end-to-end Python and Node.js automation pipeline that retrains all models across 4 experimental regimes, exports weights to client-side JavaScript format, generates publication documents and presentations, and runs parity and integrity checks.

---

## 2. File-by-File Technical Reference

### Pipeline Training & Modeling
- [`run_pipeline.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/run_pipeline.py):
  - Retrains 8 models (5 classical + 3 neural) across 4 regimes: `baseline`, `intake`, `no_amount`, and `temporal` (32 total fitted models).
  - Enforces strict deterministic execution: `torch.use_deterministic_algorithms(True)`.
  - Emits `metrics.csv`, `metrics.json`, `predictions.csv`, and split manifests.
- [`common.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/common.py): Shared data loading, dataframe transformations, validation threshold search (`select_threshold`), and metric computation utilities.
- [`evaluate_legacy.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/evaluate_legacy.py): Evaluates historical model checkpoints for backward parity checks.

### Browser Export & Server Launchers
- [`export_browser.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/export_browser.py): Serializes fitted scikit-learn trees, SVM support vectors, and PyTorch neural weights into pure JSON files inside `website/dist/models/`.
- [`serve.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/serve.py): Standalone FastAPI and static asset server launching the browser laboratory on port `8080` (note: [`submission/START_DEMO.ps1`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/START_DEMO.ps1) launches the unified `:8001` Clinical Portal by default, with `-IncludeLegacyStack` printing `:8000/:3000/:5173` commands).
- [`check_browser.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/check_browser.mjs): Node.js script verifying that pure JS inference (`engine.mjs`) matches Python inference within $\le 10^{-5}$ tolerance across 1,000 test claims.

### Academic Deliverable Generators & Packaging
- [`build_documents.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_documents.py): Programmatically builds publication-grade Word `.docx` reports (`Project_Report.docx`, `Research_Paper.docx`) using `python-docx`.
  - **Verified Symbols & Dual Outputs (`2026-11-11`):** `37,671` B (`293` lines) exporting `report_chapters()`, `project_report()`, `research_word()`, and `viva_material()`; writes [`VIVA_VOCE_PREPARATION_GUIDE.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/submission/deliverables/VIVA_VOCE_PREPARATION_GUIDE.md) (`10,260` B, `186` lines) and [`PROJECT_LOGBOOK.md`](file:///C:/Users/RAVIPRAKASH/mini-project/documentation/modules/submission/deliverables/PROJECT_LOGBOOK.md) (`1,938` B, `29` lines) to both `submission/deliverables/` and `Approch-1/documentation/`.
- [`build_presentation.mjs`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_presentation.mjs): Uses `pptxgenjs` to compile the 18-slide `deliverables/Presentation.pptx`.
- [`build_all_approaches_ppt.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/build_all_approaches_ppt.py): Unified `python-pptx` compiler (`688` lines) building the 18-slide (`13.33" x 7.5"`) `deliverables/Presentation.pptx` synthesizing Approaches 1, 2, 3 (`50` Indian real cases), and 4 (`Tier-2 LLM`).
- [`make_figures.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/make_figures.py): Generates high-DPI matplotlib evaluation figures into `figures/`.
- [`render_word.ps1`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/render_word.ps1): PowerShell script converting Word `.docx` deliverables to PDF and page preview PNGs via COM automation.
- [`package_submission.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/package_submission.py): Compresses all verified scripts, models, deliverables, and website files into `deliverables/Submission_Package.zip`.
- [`verify.py`](file:///c:/Users/RAVIPRAKASH/mini-project/submission/scripts/verify.py): Verifies cryptographic hashes, schema integrity, and artifact completeness across the entire submission bundle.
