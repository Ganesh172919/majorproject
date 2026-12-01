# Changelog

All notable changes to the **Health Insurance Fraud Intelligence Platform** are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- Comprehensive production documentation suite following the Diátaxis framework under `docs/`.
- Automated documentation preservation guard (`scripts/docs/check-no-deletions.py` & `.sh`) verifying 100% preservation of all 145 baseline documentation files.
- Automated documentation freshness and configuration coverage validators (`scripts/docs/doc-freshness.py`, `scripts/docs/check-config-coverage.py`).
- LLM navigation directory (`llms.txt`) indexing all documentation pages.
- Formal STRIDE threat model and OWASP Top 10 for LLMs (2025) vulnerability evaluation.
- Architecture Decision Records (ADR-0000 through ADR-0006) capturing historical design decisions.
- Standard community files: `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `SUPPORT.md`, `AGENTS.md`.

---

## [1.0.0] - 2026-11-11

### Added
- **Approach 1 (Classical ML):** 6 tabular classifiers (XGBoost, RandomForest, GradientBoosting, SVM, LogisticRegression, DenseMLP) with class-weight $w = 15.67$ and XAI waterfall attribution.
- **Approach 2 (Deep Learning):** 5 PyTorch tabular architectures (TabTransformer, CNN1D, ResidualMLP, MLP, and unsupervised Autoencoder anomaly detector).
- **Approach 3 (Agentic AI):** Autonomous forensic agent "Agent K" with 7-tool consensus graph and 6-agent deterministic chain on FastAPI Port `:8020`.
- **Approach 4 (Decision Model & Full-Stack):** Dual-mode LLM adjudication (OpenRouter Nemotron + Clinical Heuristics), Node.js Express BFF Gateway on Port `:3000`, and React 19 Vite SPA on Port `:5173` with 9 interactive feature tabs.
- **Submission Laboratory:** Standalone client-side inference engine in `submission/website/` reproducing models to $\le 4.42 \times 10^{-7}$ numerical parity without server runtimes.
- **Auditing & Benchmark Cohorts:** 100 benchmark test cases and synthetic hospital billing PDFs with persistent SQLite logging in `database/claims_decision.db`.
- **Automated Verification:** Playwright-based browser test suite (`Approch-1/scripts/browser_verify_complete_suite.py`) validating all 9 tabs with zero console errors.

[Unreleased]: #
[1.0.0]: #
