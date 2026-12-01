---
title: "Model Card: Agent K Forensic Consensus Orchestrator"
description: Technical specification for the 7-tool deliberative consensus graph achieving 0.9756 F1-score on forensic audit cases.
quadrant: record
audience: [ai-engineer, auditor]
owner: "@varshith"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/src/agent_k/", "Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json"]
---

# Model Card: Agent K Forensic Consensus Orchestrator

---

## 1. System Identity
- **Name:** Agent K Autonomous Forensic Engine
- **Implementation:** Python / NetworkX / Pydantic
- **Execution Graph:** 7 specialized tools (Intake, Specialty Deviance, Peer Retrieval, Counterfactual Generator, Temporal Velocity, Clinical Consistency, Consensus Synthesizer)

---

## 2. Quantitative Performance (Holdout Test Set)

- **Precision:** 0.9524 (95.24%)
- **Recall:** 1.0000 (100.0%)
- **F1-Score:** **0.9756**
- **PR-AUC:** **0.9980**
- **ROC-AUC:** **0.9995**
- **Average Adjudication Latency:** 45.0 ms

---

## 3. Governance and Human Override
Agent K does not have execution authority to alter policy records or trigger direct bank payouts. All classifications emit an advisory review route (`ROUTINE_REVIEW`, `MANUAL_REVIEW`, or `ESCALATE_TO_SIU`) requiring claims adjuster approval.

**Evidence:** `Approch-1/src/agent_k/`, `SUBMISSION_VERIFICATION_REPORT.md`
