---
title: "Technical and Clinical Glossary"
description: Formal definitions of healthcare claims, actuarial, machine learning, and architectural terms used throughout the platform.
quadrant: reference
audience: [developer, data-scientist, auditor]
owner: "@ganesh"
status: stable
last_reviewed: 2026-11-11
review_every_days: 180
applies_to: ">=1.0.0"
source_of_truth: ["documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md"]
---

# Technical and Clinical Glossary

---

## 1. Clinical and Actuarial Terminology

- **Adjudication:** The legal and operational process by which a health insurance payer reviews a submitted claim to determine liability, policy coverage, and payment approval or denial.
- **Upcoding:** A fraudulent billing practice where a healthcare provider submits codes for more expensive procedures or diagnoses than were actually performed.
- **Unbundling:** Fraudulently fragmenting bundled medical procedures into separate constituent billable codes to increase aggregate reimbursement.
- **Target Leakage:** The inadvertent introduction of post-adjudication information (such as `ClaimStatus`) into training features, creating artificially inflated evaluation metrics that collapse in production.
- **SIU (Special Investigation Unit):** A specialized forensic department within healthcare insurance organizations responsible for investigating suspected fraudulent provider networks and billing syndicates.

---

## 2. Machine Learning and Architecture Terminology

- **29-Feature Contract:** The canonical 29-dimensional numerical and one-hot encoded vector consumed by all tabular estimators across Approach 1 and Approach 2.
- **Class-Weight Balancing ($w = 15.67$):** Applying an inverse prevalence multiplier to the minority fraud class ($6.0\%$, $270 / 4500$) during loss computation to counteract severe class imbalance without synthetic sampling distortion.
- **XAI Waterfall:** Local explainability method that decomposes a final fraud risk score into exact additive baseline contributions and per-feature perturbations.
- **BFF (Backend-for-Frontend):** Architectural pattern implemented by the Node.js Express Gateway (`:3000`), tailored specifically to aggregate, secure, and shape API traffic for the React dashboard.
- **Agent K:** Autonomous forensic agent orchestrating a 7-tool consensus graph across intake verification, peer comparative retrieval, specialty risk checks, and multi-signal evidence fusion.

**Evidence:** `documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md`, `SUBMISSION_VERIFICATION_REPORT.md`
