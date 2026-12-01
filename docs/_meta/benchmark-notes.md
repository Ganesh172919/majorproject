# Open-Source Benchmark Notes

**Project:** Health Insurance Fraud Intelligence Platform  
**Date:** 2026-11-11  
**Purpose:** Record structural patterns and documentation techniques extracted from leading open-source projects without copying prose (Rule R12).

---

## 1. Selected Reference Benchmarks

| Project / Standard | Domain Relevance to Our Platform | Structural Technique Adopted |
|---|---|---|
| **Langfuse** | Self-hosted LLM tracing & multi-container architecture | Clean presentation of container topology (Web UI, Node BFF, Python worker, SQLite/Postgres datastore); deployment matrix; `llms.txt` navigation; raw markdown availability. |
| **Canonical Diátaxis** | Information architecture for complex software ecosystems | Four strict quadrants: Tutorials (learning), How-To Guides (tasks), Reference (information), and Explanation (understanding). |
| **FastAPI** | High-performance Python microservices | Interactive API documentation generation; clean Pydantic request/response schema specifications with explicit validation rules (`extra="forbid"`). |
| **Google SRE Guidelines** | Operational resilience & production readiness | Severity-tiered alert runbooks, blameless postmortem templates, SLI/SLO error budget policies. |
| **OWASP GenAI Top 10 (2025)** | LLM and Agentic system security | STRIDE threat modeling combined with LLM01-LLM10 vulnerability mappings for clinical adjudication agents. |
| **Hugging Face Model & System Cards** | AI / ML model transparency and governance | Standardized model cards documenting training regimes, loss functions, input/output contracts, limitations, and failure modes. |

---

## 2. Key Takeaways for Mini-Project 2 Documentation

1. **Decoupled Topology Visualization:** Present the microservice network clearly showing ports (`:5173`, `:3000`, `:8000`, `:8001`, `:8020`, `:8080`) and communication protocols.
2. **Explicit Data Contracts:** Document the 29-feature contract, 11 intake fields, and leak-free feature pipelines mathematically and tabularly.
3. **Transparent Failure Analysis:** Follow the SRE and Model Card standard of documenting negative results openly (such as the unsupervised Autoencoder's 2.99% F1-score failure mode on subtle fraud).
4. **Actionable Runbooks:** Ensure operators can troubleshoot service outages, port conflicts, and model failovers within 5 minutes.
