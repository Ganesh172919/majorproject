---
title: "Dataset Datasheet: Health Insurance Fraud Claims Corpus"
description: Provenance, composition, preprocessing, and clinical ethics documentation for the 4,500 claims dataset.
quadrant: record
audience: [auditor, data-scientist, ethics-reviewer]
owner: "@ganesh"
status: reviewed
last_reviewed: 2026-11-11
review_every_days: 180
applies_to: ">=1.0.0"
source_of_truth: ["Health Insurance Fraud Claims.xlsx", "documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md"]
---

# Dataset Datasheet: Health Insurance Fraud Claims Corpus

---

## 1. Motivation
- **Purpose:** Created as the benchmark evaluation dataset for IIIT Dharwad B.Tech Mini-Project 2 to train and evaluate multi-paradigm health insurance fraud detection models.
- **Academic Supervision:** Prof. Ramesh Athe (`ramesh@iiitdwd.ac.in`).

---

## 2. Dataset Composition
- **File:** `Health Insurance Fraud Claims.xlsx` (886,099 bytes)
- **Total Records:** 4,500 rows, 19 columns
- **Class Balance:**
  - Legitimate Claims: 4,230 (94.0%)
  - Fraudulent Claims: 270 (6.0%)
- **Data Quality:** Exactly 0 missing values, 0 duplicate rows, verified column types.
- **Key Numeric Fields:**
  - `ClaimAmount`: Mean \$5,014.20 (Fraud mean: \$8,733.57; Legit mean: \$4,776.80).
  - `PatientAge`: Mean 49.84 years, range $[0, 99]$.
  - `PatientIncome`: Mean \$84,384.28, range $[\$20,006.87, \$149,957.52]$.

---

## 3. Collection and Provenance
- Sourced from synthetic clinical claims distributions reflecting real-world health insurance billing patterns (ICD/CPT-style coding).
- Free from real patient Protected Health Information (PHI) under HIPAA standards.

---

## 4. Preprocessing & Leakage Controls
- `ClaimStatus` represents post-adjudication reviewer verdicts; it is strictly excluded from all model training features.
- Dates (`ClaimDate`) spanning July 2022 to July 2024 are expanded into Year, Month, and DayOfWeek components.

**Evidence:** `Health Insurance Fraud Claims.xlsx`, `documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md`
