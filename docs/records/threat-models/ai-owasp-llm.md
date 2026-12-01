---
title: "Threat Model: OWASP Top 10 for LLMs (2025) Assessment"
description: Security analysis and control verification across all ten OWASP GenAI Top 10 risks for clinical adjudication.
quadrant: record
audience: [security, ai-engineer, auditor]
owner: "@varshith"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 180
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/webapp/app.py", "Approach-3-Agentic-AI/app/api/predict.py"]
---

# Threat Model: OWASP Top 10 for LLMs (2025) Assessment

This assessment reviews the platform against the **OWASP Top 10 for Large Language Model Applications (2025)** standards.

---

## OWASP LLM 2025 Risk Assessment Matrix

| ID | Risk Name | Applies? | Where in This System | Mitigation Controls | Residual Risk |
|---|---|---|---|---|---|
| **LLM01** | Prompt Injection (Direct & Indirect) | **Yes** | Diagnosis & Procedure text passed to Tier-2 LLM | Prompts use strict XML delimiter boundaries; diagnosis strings are pre-validated against standard vocabulary; deterministic heuristics override contradictory LLM verdicts. | Low |
| **LLM02** | Sensitive Information Disclosure | **Yes** | LLM responses in chat and adjudication rationale | Patient and Provider IDs are stripped before prompt construction; no raw PII is included in LLM context windows. | Low |
| **LLM03** | Supply Chain Vulnerabilities | **Yes** | OpenRouter, Gemini, Hugging Face checkpoints | Pinned model slugs (`gemini-2.0-flash`, `qwen/qwen3.8-27b`); zero external code execution from model weights. | Low |
| **LLM04** | Data and Model Poisoning | **Yes** | Training checkpoints for PyTorch and Scikit-learn | Training dataset (`Health Insurance Fraud Claims.xlsx`) is stored locally and hashed; models retrained via reproducible scripts. | Low |
| **LLM05** | Improper Output Handling | **Yes** | LLM output rendered in React dashboard | Output text is escaped and parsed via strict JSON schema before UI rendering; HTML tags in reasoning are stripped. | Low |
| **LLM06** | Excessive Agency | **Yes** | Agent K tool execution | Tools operate with read-only permissions; Agent K cannot disburse funds or mutate external databases without human adjuster sign-off. | Low |
| **LLM07** | System Prompt Leakage | **Yes** | Adjudication prompt templates in `webapp/app.py` | Prompts contain domain adjudication logic only (no secrets or private system tokens); templates are kept on backend server. | Low |
| **LLM08** | Vector & Embedding Weaknesses | **Yes** | Peer retrieval nearest-neighbor search | Cosine distance search is bounded to local verified claim records; embeddings are tenant-isolated. | Low |
| **LLM09** | Misinformation / Hallucination | **Yes** | LLM generating fabricated clinical rationales | Dual-mode consensus: LLM output is cross-referenced against deterministic additive scoring ($S \le 0.96$); discrepancies trigger SIU escalation. | Low |
| **LLM10** | Unbounded Consumption | **Yes** | High-concurrency adjudication requests | Bounded in-memory queues (500 items max); gateway enforces 45s request timeout; automated rotation to free offline clinical heuristics. | Low |

**Evidence:** `Approch-1/webapp/app.py`, `Approach-3-Agentic-AI/app/api/predict.py`, `backend/node-api/src/routes/chat.ts`
