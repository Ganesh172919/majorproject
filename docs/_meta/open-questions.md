# Open Questions and Human Confirmation Ledger

**Date:** 2026-11-11  
**Status:** Active  
**Policy:** R3 Strictly Enforced — No fabricated values. Items requiring human review or confirmation are explicitly logged here.

---

## 1. Governance and Community Questions

| ID | Topic | Target Document | Question | Recommended Default / Proposed Value | Human Approver | Status |
|---|---|---|---|---|---|---|
| OQ-01 | Open-Source License | Root `LICENSE` | What formal open-source license should be applied to the public repository? | MIT License (standard for academic mini-projects) | Prof. Ramesh Athe / Student Leads | Proposed |
| OQ-02 | Coordinated Disclosure Contact | `SECURITY.md` | Which security contact email should be used for reporting private vulnerabilities? | `ramesh@iiitdwd.ac.in` / academic supervisor | Academic Supervisor | Proposed |
| OQ-03 | SLO Target for Adjudication | `docs/reference/slo.md` | What are the formal Service Level Objectives for API latency and uptime? | 99.5% monthly availability; 95% of ML inferences under 50 ms | Operations Lead | Proposed |
| OQ-04 | Production LLM Key Pool Expiry | `docs/reference/configuration.md` | Are the OpenRouter free tier and Google Gemini API keys subject to rate limiting during viva presentation? | Pre-seed with fallback keys and verify local heuristic mode | Lead Author Varshith | Verified (local fallback exists) |

---

## 2. Technical Boundary Confirmations

- **Target Leakage Exclusion:** Confirmed in `Approch-1/src/features.py`, `Approch-2-DL/scripts/dl_common.py`, and `ml-service/app/schemas/claims.py` that `ClaimStatus` is excluded from all training pipelines. No further human action required.
- **Identifier Exclusion:** Confirmed that `ClaimID`, `PatientID`, and `ProviderID` are stripped from model inputs to prevent overfitting and memorization.
