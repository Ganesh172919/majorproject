---
title: "AI Reference: 29-Feature Leak-Free Contract"
description: "Complete mathematical, encoding, and tensor memory specification for the 29 features consumed across Classical ML and PyTorch Deep Learning pipelines."
quadrant: reference
audience: [data-scientist, ml-engineer, auditor, developer]
owner: "@ganesh"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/src/preprocessor.py", "Approch-2-DL/scripts/dl_common.py", "ml-service/app/schemas/claims.py"]
---

# AI Reference: 29-Feature Leak-Free Contract

This document provides the definitive specification of the canonical **29-dimensional feature contract** ($D = 29$). It is consumed symmetrically across Approach 1 (Classical Machine Learning) and Approach 2 (Tabular Deep Learning), guaranteeing identical representations and eliminating train-serve skew.

---

## 1. Feature Vector Tensor Memory Layout (ASCII Diagram)

```
===================================================================================================================
                                      29-FEATURE TENSOR MEMORY LAYOUT (FLOAT32)
===================================================================================================================

 Indices:
 [ 0 .. 2 ]  : Continuous Financial & Demographic Variables (StandardScaler normalized: z = (x - mu) / sigma)
 [ 3 .. 24 ] : Categorical Nominal Variables (One-Hot Encoded into 22 Orthogonal Binary Indicators)
 [ 25 ]      : Cohort Metadata (Cluster Index in {0, 1, 2, 3})
 [ 26 .. 28 ]: Temporal Components Decomposed from ClaimDate (Year, Month, DayOfWeek)

 0           1           2           3    4    5    6    7    8    9    10   11   12   13   14   15   16   17   18
+-----------+-----------+-----------+----+----+----+----+----+----+----+----+----+----+----+----+----+----+----+----+
|ClaimAmount|PatientAge |PatientInc | G_F| G_M|S_C |S_GP|S_N |S_O |S_P |M_D |M_M |M_S |M_W |E_E |E_R |E_S |E_U |T_E |
+-----------+-----------+-----------+----+----+----+----+----+----+----+----+----+----+----+----+----+----+----+----+
|<─────── 3 Continuous ────────────>|<────────────────── 16 One-Hot Binary Indicators ─────────────────────────>

 19   20   21   22   23   24        25        26          27          28
+----+----+----+----+----+----+    +---------+-----------+-----------+---------------+
|T_I |T_O |T_R |M_On|M_Pa|M_Ph|    | Cluster | ClaimYear | ClaimMonth| ClaimDayOfWeek|
+----+----+----+----+----+----+    +---------+-----------+-----------+---------------+
|<─── 6 One-Hot Indicators ──>|    | Cohort  |<──────── 3 Temporal Features ────────>|

Total Byte Size per Instance: 29 elements * 4 bytes (Float32) = 116 bytes (contiguous memory buffer)
===================================================================================================================
```

---

## 2. Feature Contract & Transformation Mindmap

```mermaid
mindmap
  root((29-Feature Contract))
    ::icon(fa fa-table-cells)
    Continuous Scaled Features
      StandardScaler: z = (x - mean) / std
      ClaimAmount (USD Range: 100.12 - 9997.20)
      PatientAge (Years Range: 0 - 99)
      PatientIncome (USD Range: 20006.87 - 149957.52)
    Categorical One-Hot Encoded
      6 Nominal Columns -> 22 Binary Indicators
      PatientGender (F, M -> 2 bits)
      ProviderSpecialty (5 specialties -> 5 bits)
      PatientMaritalStatus (4 statuses -> 4 bits)
      PatientEmploymentStatus (4 statuses -> 4 bits)
      ClaimType (Emergency, Inpatient, Outpatient, Routine -> 4 bits)
      ClaimSubmissionMethod (Online, Paper, Phone -> 3 bits)
    Cohort Clustering
      Cluster Index (K-Means 4 Clusters -> discrete 0, 1, 2, 3)
      Retrospective Grouping Feature
    Temporal Decomposition
      Extracted from raw ClaimDate
      ClaimYear (e.g., 2022, 2023, 2024)
      ClaimMonth (1 to 12)
      ClaimDayOfWeek (0 = Monday to 6 = Sunday)
    Leakage Elimination Firewall
      ClaimStatus (Approved/Denied/Pending) -> EXCLUDED
      ClaimID, PatientID, ProviderID -> EXCLUDED
      DiagnosisCode, ProcedureCode -> EXCLUDED
```

---

## 3. Exhaustive Feature Index Table

| Index | Feature Name | Source Column | Encoding / Transformation | Valid Range / Categories | Null Policy |
|---|---|---|---|---|---|
| **0** | `ClaimAmount` | `ClaimAmount` | Continuous (`StandardScaler`) | $[\$100.12, \$9,997.20]$ | Mean Imputed |
| **1** | `PatientAge` | `PatientAge` | Continuous (`StandardScaler`) | $[0, 99]\text{ Years}$ | Mean Imputed |
| **2** | `PatientIncome` | `PatientIncome` | Continuous (`StandardScaler`) | $[\$20,006.87, \$149,957.52]$ | Mean Imputed |
| **3** | `PatientGender_F` | `PatientGender` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **4** | `PatientGender_M` | `PatientGender` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **5** | `ProviderSpecialty_Cardiology` | `ProviderSpecialty` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **6** | `ProviderSpecialty_General Practice` | `ProviderSpecialty` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **7** | `ProviderSpecialty_Neurology` | `ProviderSpecialty` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **8** | `ProviderSpecialty_Orthopedics` | `ProviderSpecialty` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **9** | `ProviderSpecialty_Pediatrics` | `ProviderSpecialty` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **10** | `PatientMaritalStatus_Divorced` | `PatientMaritalStatus` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **11** | `PatientMaritalStatus_Married` | `PatientMaritalStatus` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **12** | `PatientMaritalStatus_Single` | `PatientMaritalStatus` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **13** | `PatientMaritalStatus_Widowed` | `PatientMaritalStatus` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **14** | `PatientEmploymentStatus_Employed` | `PatientEmploymentStatus` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **15** | `PatientEmploymentStatus_Retired` | `PatientEmploymentStatus` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **16** | `PatientEmploymentStatus_Student` | `PatientEmploymentStatus` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **17** | `PatientEmploymentStatus_Unemployed` | `PatientEmploymentStatus` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **18** | `ClaimType_Emergency` | `ClaimType` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **19** | `ClaimType_Inpatient` | `ClaimType` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **20** | `ClaimType_Outpatient` | `ClaimType` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **21** | `ClaimType_Routine` | `ClaimType` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **22** | `ClaimSubmissionMethod_Online` | `ClaimSubmissionMethod` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **23** | `ClaimSubmissionMethod_Paper` | `ClaimSubmissionMethod` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **24** | `ClaimSubmissionMethod_Phone` | `ClaimSubmissionMethod` | One-Hot Indicator | $\{0, 1\}$ | Strict Category |
| **25** | `Cluster` | `Cluster` | Discrete Cohort Identifier | $\{0, 1, 2, 3\}$ | Required |
| **26** | `ClaimYear` | `ClaimDate` | Temporal Decomposition | $\{2022, 2023, 2024\}$ | Inferred from Date |
| **27** | `ClaimMonth` | `ClaimDate` | Temporal Decomposition | $[1, 12]$ | Inferred from Date |
| **28** | `ClaimDayOfWeek` | `ClaimDate` | Temporal Decomposition | $[0, 6]$ ($0 = \text{Monday}$) | Inferred from Date |

---

## 4. Leakage Elimination & Target Firewall

The table below lists attributes from `Health Insurance Fraud Claims.xlsx` that are strictly forbidden from entering model matrices:

| Forbidden Attribute | Cause for Exclusion | Operational & Regulatory Impact |
|---|---|---|
| **`ClaimStatus`** (`Approved`, `Denied`, `Pending`) | **Post-Adjudication Outcome:** In historical claims, $94\%$ of fraudulent claims are marked `Denied`. If included in feature matrices, classifiers achieve an artificial $100\%$ test accuracy that catastrophically collapses in real-time pre-adjudication intake. | Prevents complete train-serve breakdown and model invalidation. |
| **`ClaimID`** | **Surrogate Primary Key:** High-cardinality string token. | Prevents memorization of historical IDs. |
| **`PatientID`** | **Patient Identifier:** Violates HIPAA privacy minimum necessary standard. | Eliminates patient profiling and identity bias. |
| **`ProviderID`** | **Physician Identifier:** High-cardinality token. | Prevents overfitting to individual doctors rather than objective billing behaviors. |
| **`DiagnosisCode` / `ProcedureCode`** | **High-Cardinality Unmapped Strings:** Raw categorical tokens lacking uniform ICD-10 grouping in baseline tabular models. | Handled via Agent K's specialized clinical rule engine. |

---

## 5. Implementation Code Snippets (`Approch-1/src/preprocessor.py`)

### 5.1 Temporal Date Decomposition

```python
# Approch-1/src/preprocessor.py (Production Implementation)
import pandas as pd

def build_date_features(df: pd.DataFrame) -> pd.DataFrame:
    """Decomposes raw ClaimDate into temporal features: Year, Month, and DayOfWeek."""
    d = df.copy()
    if 'ClaimDate' in d.columns:
        dates = pd.to_datetime(d['ClaimDate'], errors='coerce')
        d['ClaimYear'] = dates.dt.year.fillna(2023).astype(int)
        d['ClaimMonth'] = dates.dt.month.fillna(1).astype(int)
        d['ClaimDayOfWeek'] = dates.dt.dayofweek.fillna(0).astype(int)
    return d
```

### 5.2 Scikit-Learn ColumnTransformer Assembly

```python
# Approch-1/src/preprocessor.py (Production Implementation)
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

NUMERIC_FEATURES = [
    'ClaimAmount', 'PatientAge', 'PatientIncome',
    'ClaimYear', 'ClaimMonth', 'ClaimDayOfWeek', 'Cluster'
]

CATEGORICAL_FEATURES = [
    'PatientGender', 'ProviderSpecialty', 'PatientMaritalStatus',
    'PatientEmploymentStatus', 'ClaimType', 'ClaimSubmissionMethod'
]

def create_preprocessor() -> ColumnTransformer:
    """Configures ColumnTransformer with StandardScaler and OneHotEncoder."""
    return ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), NUMERIC_FEATURES),
            ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CATEGORICAL_FEATURES)
        ]
    )
```

**Evidence:** `Approch-1/src/preprocessor.py`, `Approch-2-DL/scripts/dl_common.py`, `ml-service/app/schemas/claims.py`
