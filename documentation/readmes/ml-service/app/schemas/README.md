# ML Service Schemas & Data Contracts (`ml-service/app/schemas/`)

## 1. File-by-File Technical Reference

### [`claims.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/schemas/claims.py)

#### 1. Input Contract: `ClaimInput`
Enforces strict input validation with `model_config = ConfigDict(extra="forbid")`:
- **11 Consumed Model Features:**
  - `ClaimAmount`: float ($\ge 0$)
  - `ClaimDate`: date (`YYYY-MM-DD`)
  - `PatientAge`: int ($0 \le \text{age} \le 120$)
  - `PatientGender`: Literal[`"F"`, `"M"`]
  - `ProviderSpecialty`: Literal[`"Cardiology"`, `"General Practice"`, `"Neurology"`, `"Orthopedics"`, `"Pediatrics"`]
  - `PatientIncome`: float ($\ge 0$)
  - `PatientMaritalStatus`: Literal[`"Divorced"`, `"Married"`, `"Single"`, `"Widowed"`]
  - `PatientEmploymentStatus`: Literal[`"Employed"`, `"Retired"`, `"Student"`, `"Unemployed"`]
  - `ClaimType`: Literal[`"Emergency"`, `"Inpatient"`, `"Outpatient"`, `"Routine"`]
  - `ClaimSubmissionMethod`: Literal[`"Online"`, `"Paper"`, `"Phone"`]
  - `Cluster`: int ($0 \le \text{cluster} \le 3$)
- **7 Excluded Descriptive Metadata Fields:**
  - `ClaimID`, `PatientID`, `ProviderID`, `DiagnosisCode`, `ProcedureCode`, `ClaimStatus`, `ProviderLocation`.

#### 2. Output Contract: `PredictionResponse`
Standardized response payload:
- `model_name`: string (e.g. `"RandomForest"`, `"TabTransformer"`)
- `model_version`: string (e.g. `"1.0.0"`)
- `prediction`: Literal[`"Fraud"`, `"Legitimate"`]
- `fraud_score`: float in $[0.0, 1.0]$
- `score_is_calibrated`: boolean (false for Autoencoder and raw neural outputs)
- `feature_count`: integer (29)
- `feature_contract`: string identifier
- `consumed_input_fields`: list of string column names
- `excluded_input_fields`: list of string column names

> [!NOTE]
> **Schema Extension Sync (Verified 2026-11-11):** In [`claims.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/schemas/claims.py), float inputs (`ClaimAmount`, `PatientIncome`) enforce strict finite bounds (`allow_inf_nan=False`), and `PredictionResponse` includes `score_kind: str` (e.g., `"normalized reconstruction anomaly score; not probability"` for `Autoencoder` vs. `"uncalibrated neural sigmoid score"`) and `anomaly_threshold: float | None = None`.
