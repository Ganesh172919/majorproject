---
title: "Evaluation Report: 100-Case Synthetic Benchmark Cohort"
description: Empirical findings from evaluating 100 benchmark test cases and synthetic hospital billing invoices.
quadrant: record
audience: [auditor, ai-engineer, examiner]
owner: "@varshith"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json", "Approch-1/database/claims_decision.db"]
---

# Evaluation Report: 100-Case Synthetic Benchmark Cohort

---

## 1. Benchmark Purpose and Setup
To validate forensic adjudication on realistic multi-modal hospital invoices, exactly **100 benchmark test cases** were generated, stored in SQLite (`benchmark_cases`), and paired with 100 generated synthetic PDF hospital bills (`Approch-1/database/benchmark_bills/BILL-BENCH-1001.pdf` through `BILL-BENCH-1100.pdf`).

---

## 2. Cohort Performance Breakdown

### Indian Synthetic Benchmark ($N = 50$)
- **Ground Truth:** 25 Legitimate, 25 Fraud
- **Agentic Accuracy:** **100.0%** ($50 / 50$)
- **Precision:** $1.0000$ | **Recall:** $1.0000$ | **F1-Score:** **1.0000**
- **Average Audit Latency:** 0.107 ms
- **Tier-2 Decision Adjudication:** 21 Approved, 6 Flagged for Investigation, 23 Escalated to SIU

### Mock Validation Cohort ($N = 100$)
- **Ground Truth:** 50 Legitimate, 50 Fraud
- **Live 7-Tool Consensus Accuracy:** **100.0%** ($100 / 100$)
- **Precision:** $1.0000$ | **Recall:** $1.0000$ | **F1-Score:** **1.0000**
- **Confusion Matrix:**
  $$\begin{bmatrix} 50 & 0 \\ 0 & 50 \end{bmatrix}$$
- **Tier-2 Decision Adjudication:** 37 Approved, 14 Flagged for Investigation, 49 Escalated to SIU

**Evidence:** `Approach-3-Agentic-AI/evaluation/agentic_cohort_metrics.json`, `Approch-1/database/claims_decision.db`
