# Information Architecture Plan

**Project:** Health Insurance Fraud Intelligence Platform  
**Framework:** Diátaxis (Tutorials, How-To, Reference, Explanation) + Engineering Records & Runbooks  
**Preservation:** Baseline documentation (145 files) intact; new documentation structured in `docs/` and root community files.

---

## 1. Information Architecture Map

```
mini-project/
├── README.md                          # Root Quickstart & Project Overview (<= 200 lines)
├── CONTRIBUTING.md                    # Contributor Guidelines, Testing & PR workflow
├── CODE_OF_CONDUCT.md                 # Contributor Covenant v2.1 verbatim
├── SECURITY.md                        # Vulnerability Reporting, Scope & AI Guidelines
├── SUPPORT.md                         # Support Channels, FAQ & Viva Help
├── CHANGELOG.md                       # Keep a Changelog format
├── AGENTS.md                          # AI Coding Agent Instructions & Constraints
├── llms.txt                           # LLM Navigation Index
├── scripts/docs/                      # Automation & Preservation Guard Scripts
│   ├── check-no-deletions.py
│   ├── check-no-deletions.sh
│   ├── doc-freshness.py
│   ├── check-config-coverage.py
│   └── gen-llms-txt.py
└── docs/
    ├── index.md                       # Front Door: Persona Navigation & Baseline Links
    ├── _meta/                         # Audit, Manifests, Specs, Verification Log
    │   ├── baseline-manifest.txt
    │   ├── baseline-sha.txt
    │   ├── inventory.txt
    │   ├── system-profile.md
    │   ├── audit-report.md
    │   ├── coverage-matrix.md
    │   ├── open-questions.md
    │   ├── verification-log.md
    │   ├── style-guide.md
    │   ├── benchmark-notes.md
    │   ├── information-architecture.md
    │   └── acceptance-report.md
    ├── tutorials/                     # Learning-Oriented (Action + Acquisition)
    │   ├── getting-started.md         # Full-stack local setup in <= 15 minutes
    │   ├── first-fraud-investigation.md # Step-by-step claim evaluation walk-through
    │   └── build-your-first-feature.md # End-to-end full stack development guide
    ├── how-to/                        # Task-Oriented (Action + Application)
    │   ├── develop/
    │   │   ├── run-tests.md           # Running browser and unit test suites
    │   │   ├── add-api-endpoint.md    # Adding route across Express and FastAPI
    │   │   └── add-ml-model.md        # Adding new classifier into inference pipeline
    │   ├── operate/
    │   │   ├── deploy-services.md     # Multi-terminal production launch
    │   │   ├── backup-restore.md      # SQLite backup and verification
    │   │   └── rotate-secrets.md      # Rotating LLM API keys safely
    │   └── ai/
    │       ├── run-agentic-evaluation.md # Evaluating 100 benchmark cases
    │       └── switch-llm-provider.md    # Switching between OpenRouter, Gemini, Groq
    ├── reference/                     # Information-Oriented (Cognition + Application)
    │   ├── api/
    │   │   ├── gateway.md             # Node.js Express API Gateway (:3000)
    │   │   ├── ml-service.md          # Python ML Inference Microservice (:8000)
    │   │   ├── approach1-hub.md       # Approach 1 Research Hub (:8001)
    │   │   └── agentic.md             # Approach 3 Agentic Service (:8020)
    │   ├── configuration.md           # Comprehensive 25-key environment variable catalog
    │   ├── database.md                # SQLite schemas, tables, and fallback store
    │   ├── cli.md                     # Automation and verification script reference
    │   ├── observability-catalog.md   # Metrics, logs, trace spans, and health probes
    │   ├── limits.md                  # System boundaries, quotas, and constraints
    │   ├── glossary.md                # Clinical, technical, and mathematical terminology
    │   └── ai/
    │       ├── 29-feature-contract.md # Mathematical definitions of all 29 features
    │       ├── clinical-rules.md      # Deterministic clinical rulebook catalog
    │       └── agent-tools.md         # Agent K 7-tool specifications
    ├── explanation/                   # Understanding-Oriented (Cognition + Acquisition)
    │   ├── architecture/
    │   │   ├── overview.md            # arc42/C4 Level 1 & 2 System Blueprint
    │   │   ├── data-flow.md           # Sequence diagrams for inference & adjudication
    │   │   └── deployment-topology.md # Network port isolation and process boundaries
    │   ├── concepts/
    │   │   ├── leakage-prevention.md  # Target leakage elimination methodology
    │   │   ├── class-imbalance.md     # 6.0% minority class weighting ($w = 15.67$)
    │   │   └── xai-waterfall.md       # Proportional additive feature attribution
    │   └── ai/
    │       ├── agent-orchestration.md # Autonomous consensus graph vs deterministic chain
    │       └── failure-analysis.md    # In-depth analysis of the Autoencoder failure mode
    ├── records/                       # Engineering Records & Artifacts
    │   ├── decisions/                 # MADR 4.0.0 Architecture Decision Records
    │   │   ├── 0000-use-madr.md
    │   │   ├── 0001-leakage-free-29-feature-contract.md
    │   │   ├── 0002-decoupled-express-bff-gateway.md
    │   │   ├── 0003-dual-case-pydantic-validation.md
    │   │   ├── 0004-tabular-deep-learning-with-pytorch.md
    │   │   ├── 0005-deterministic-clinical-rule-fallback.md
    │   │   └── 0006-zero-dependency-client-side-lab.md
    │   ├── threat-models/
    │   │   ├── system-stride.md       # STRIDE Threat Model
    │   │   └── ai-owasp-llm.md        # OWASP Top 10 for LLM Applications (2025)
    │   ├── model-cards/
    │   │   ├── system-card.md         # Full System Governance Card
    │   │   ├── classical-xgboost.md   # XGBoost Champion Model Card
    │   │   ├── dl-tabtransformer.md   # TabTransformer DL Champion Model Card
    │   │   ├── dl-autoencoder.md      # Autoencoder Anomaly Detector Card
    │   │   └── agent-k.md             # Agent K Multi-Agent Card
    │   ├── datasheets/
    │   │   └── health-claims-corpus.md # Dataset Datasheet for 4,500 claims
    │   ├── evaluations/
    │   │   ├── benchmark-report.md    # 4-Paradigm Empirical Evaluation Report
    │   │   └── cohort-evaluation.md   # 100-Case Synthetic Cohort Analysis
    │   └── readiness/
    │       └── prr-v1.0.md            # Production Readiness Review Checklist
    ├── runbooks/                      # Operator Incident Runbooks
    │   ├── index.md
    │   ├── service-down.md            # Microservice crash / port unavailable
    │   ├── high-latency.md            # Inference timeout / LLM delay
    │   ├── auth-failure.md            # Session cookie or scrypt fallback failure
    │   └── rate-limit-429.md          # OpenRouter / Gemini API quota exhaustion
    └── templates/                     # Reusable templates A through N
```
