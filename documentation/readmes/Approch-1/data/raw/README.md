# Raw Source Dataset (`Approch-1/data/raw/`)

## 1. Directory Overview

Holds the unmodified master input workbook consumed by Approach 1, Approach 2, and the multi-regime Submission benchmark pipelines.

- **File:** [`Health Insurance Fraud Claims.xlsx`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/data/raw/Health Insurance Fraud Claims.xlsx) (886,099 bytes)
- **Dimensions:** `4,500` records $\times$ `19` columns (`18` predictors/identifiers/metadata + target `ClaimLegitimacy`).
- **Class Imbalance:** `4,230 Legitimate (94.0%)` vs. `270 Fraud (6.0%)` ($15.67:1$ negative-to-positive ratio).
- **Governance:** Treated strictly as read-only (`DECISIONS.md`); see [`docs/02_DATASET_AND_FEATURE_ENGINEERING.md`](../../../documentation/guides/02_DATASET_AND_FEATURE_ENGINEERING.md) for the complete column dictionary and leakage audit.
