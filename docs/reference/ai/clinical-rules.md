---
title: "AI Reference: Clinical Heuristic Rulebook"
description: Complete catalog of clinical fraud rules, mathematical thresholds, severity weights, and additive scoring formulas.
quadrant: reference
audience: [ai-engineer, clinical-auditor, data-scientist]
owner: "@varshith"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approach-3-Agentic-AI/app/api/predict.py", "Approch-1/webapp/app.py"]
---

# AI Reference: Clinical Heuristic Rulebook

This reference specifies the deterministic clinical fraud rules executed by the Approach 3 Agentic Microservice and the Tier-2 Clinical Fallback Engine.

---

## 1. Mathematical Scoring Formula

The additive risk score $S$ is calculated from detected high-severity hits ($H$) and medium-severity hits ($M$):

$$S = \min\left(0.05 + 0.28 \times H + 0.14 \times M, \; 0.96\right)$$

- **Baseline Score ($S_{base}$):** $0.05$ (base risk of an unverified intake claim).
- **High Severity Weight ($w_{high}$):** $0.28$.
- **Medium Severity Weight ($w_{med}$):** $0.14$.
- **Ceiling Cap ($S_{max}$):** $0.96$ (never assigns absolute certainty, preserving human review).
- **Classification Verdict:**
  - If $S \ge 0.50 \implies \text{Fraud}$ (escalated to SIU if $S \ge 0.75$).
  - If $S < 0.50 \implies \text{Legitimate}$.

---

## 2. Rule Catalog

| Rule Identifier | Severity | Trigger Condition | Clinical Rationale |
|---|---|---|---|
| `INCOME_RATIO_EXTREME` | **HIGH** | $(\text{Amount} / \text{Income}) \ge 20\%$ | Claim represents extreme proportion ($\ge 20\%$) of annual household income. |
| `INCOME_RATIO_ELEVATED` | **MEDIUM** | $12.5\% \le (\text{Amount} / \text{Income}) < 20\%$ | Elevated financial exposure relative to patient income. |
| `SPECIALTY_AGE_MISMATCH` | **HIGH** | `Specialty == "Pediatrics"` AND `Age >= 19` | Pediatrics billed for adult patient; clear clinical impossibility. |
| `ROUTINE_BILLING_SPIKE` | **HIGH** | `ClaimType == "Routine"` AND `Amount >= $6,500` | Routine checkup/consultation billed at major surgical prices. |
| `EMERGENCY_UNDER_BILLING`| **MEDIUM** | `ClaimType == "Emergency"` AND `Amount < $200` | Emergency admission billed suspiciously below standard intake fees. |
| `HIGH_VALUE_LOW_INCOME` | **HIGH** | `Income <= $53,000` AND `Amount >= $6,000` | Substantial inpatient billing exceeding patient income bracket. |
| `MANUAL_PAPER_HIGH_VALUE`| **MEDIUM** | `Submission == "Paper"` AND `Amount >= $8,000` | High-value claim submitted via manual paper without electronic cross-checks. |

**Evidence:** `Approach-3-Agentic-AI/app/api/predict.py`, `Approch-1/webapp/app.py`
