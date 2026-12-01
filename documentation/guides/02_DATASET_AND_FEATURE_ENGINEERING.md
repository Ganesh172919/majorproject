# Dataset Analysis, Feature Engineering & Preprocessing Contracts

## 1. Raw Dataset Provenance and Characteristics

The primary benchmark dataset for this platform is sourced from `Health Insurance Fraud Claims.xlsx`, located in the project root directory. It contains real-world and synthetic clinical claims records modeled after commercial health maintenance organizations (HMOs) and Medicare/Medicaid claim filings.

```mermaid
pie title Dataset Class Balance (ClaimLegitimacy)
    "Legitimate (94.0%)" : 4230
    "Fraudulent (6.0%)" : 270
```

### High-Level Dataset Metrics
- **Total Records ($N$):** 4,500 claims
- **Total Raw Columns:** 17 columns
- **Class Label:** `ClaimLegitimacy`
  - Legitimate Claims ($Y=0$): $\approx 4,230$ claims ($94.0\%$)
  - Fraudulent Claims ($Y=1$): $\approx 270$ claims ($6.0\%$)
- **Class Imbalance Ratio:** $\approx 15.67 : 1$
- **Missing Data (NaNs):** 0 across all 17 columns (cleanly formatted tabular records).

---

## 2. Complete Audit of the 17 Raw Features

> [!NOTE] Raw Workbook Column Count (`19` Columns Total)
> The raw Excel workbook (`Health Insurance Fraud Claims.xlsx`, 4,500 rows) contains **19 columns** in total: **17 candidate input/metadata columns** audited below, plus the record identifier **`ClaimID`** and ground-truth target **`IsFraudulent`** (18 non-target columns; 11 required inputs after leak/high-cardinality exclusions).

| Column Name | Data Type | Role | Permitted Values / Range | Preprocessing Treatment | Rationale & Clinical Context |
|---|---|---|---|---|---|
| `ClaimID` | String (Categorical) | Metadata Identifier | E.g., `CLM10001` | **Excluded** | High-cardinality unique identifier. Zero predictive utility; prevents memorization. |
| `PatientID` | String (Categorical) | Metadata Identifier | E.g., `PAT20005` | **Excluded** | High-cardinality patient identifier. Prevents identity-level overfitting. |
| `ProviderID` | String (Categorical) | Metadata Identifier | E.g., `PRV30012` | **Excluded** | High-cardinality provider identifier. Avoids provider-specific bias. |
| `ClaimAmount` | Numeric (Float64) | Continuous Predictor | $\$10.00$ to $\$98,500.00$ | **StandardScaler** | Core financial indicator. Fraudulent claims exhibit higher variance and anomalous spikes. |
| `ClaimDate` | Date (YYYY-MM-DD) | Temporal Dimension | 2020-01-01 to 2024-12-31 | **Feature Extraction** | Transformed into 3 cyclical/discrete features: `ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`. |
| `PatientAge` | Numeric (Int64) | Continuous Predictor | 0 to 110 years | **StandardScaler** | Age distribution indicates risk profiles (e.g. pediatric vs. geriatric vulnerabilities). |
| `PatientGender` | Categorical | Discrete Predictor | `F`, `M` | **OneHotEncoder** | Binary demographic feature. |
| `ProviderSpecialty` | Categorical | Discrete Predictor | 5 specialties: `Cardiology`, `General Practice`, `Neurology`, `Orthopedics`, `Pediatrics` | **OneHotEncoder** | Captures specialty-specific billing norms, common surgical codes, and average billing baselines. |
| `PatientIncome` | Numeric (Float64) | Continuous Predictor | $\$0.00$ to $\$250,000.00$ | **StandardScaler** | Socio-economic context; income-to-claim ratio highlights financial irregularities. |
| `PatientMaritalStatus` | Categorical | Discrete Predictor | `Divorced`, `Married`, `Single`, `Widowed` | **OneHotEncoder** | Standard demographic indicator. |
| `PatientEmploymentStatus`| Categorical | Discrete Predictor | `Employed`, `Retired`, `Student`, `Unemployed` | **OneHotEncoder** | Employment status correlates with policy coverage tiers and claim patterns. |
| `ClaimType` | Categorical | Discrete Predictor | `Emergency`, `Inpatient`, `Outpatient`, `Routine` | **OneHotEncoder** | Reflects severity and hospital setting. Inpatient and Emergency claims present higher fraud vectors. |
| `ClaimSubmissionMethod` | Categorical | Discrete Predictor | `Online`, `Paper`, `Phone` | **OneHotEncoder** | Submission channel; paper and phone submissions historically correlate with higher clerical and intentional fraud. |
| `Cluster` | Numeric (Int64) | Synthetic Grouping | Integers: `0`, `1`, `2`, `3` | **StandardScaler** (Baseline only) | Unsupervised grouping feature present in raw data. Evaluated in baseline; removed in intake ablation. |
| `DiagnosisCode` | String (Categorical) | Clinical Code | ICD-10 codes | **Excluded** | High cardinality; reserved for clinical document verification and LLM reasoning. |
| `ProcedureCode` | String (Categorical) | Clinical Code | CPT/HCPCS codes | **Excluded** | High cardinality; reserved for billing cross-checks and rule-based validation. |
| `ClaimStatus` | Categorical | Adjudication Outcome | `Approved`, `Denied`, `Pending` | **Excluded (Target Leak)** | Post-hoc adjudication decision. Including this creates catastrophic target leakage. |
| `ProviderLocation` | String (Categorical) | Geographic Location | City/State string | **Excluded** | High-cardinality geographic attribute. Excluded to maintain jurisdictional portability. |
| `ClaimLegitimacy` | Categorical (Binary) | **Supervised Target** | `Fraud`, `Legitimate` | **Mapped to $\{1, 0\}$** | Ground truth label: $1 = \text{Fraud}$, $0 = \text{Legitimate}$. |

---

## 3. Preprocessing Architecture & Mathematical Transformations

Preprocessing is handled by scikit-learn's `ColumnTransformer`, which is fitted **exclusively on training data** and saved to disk (`Approch-1/data/processed/preprocessor.joblib`). The fitted preprocessor is consumed read-only across all training scripts, the Python ML microservice, and standalone exporters.

```mermaid
flowchart TD
    Raw["Raw Claim Record (11 Ingestion Fields)"]
    DateExtract["Date Decomposition<br/>ClaimDate -> Year, Month, DayOfWeek"]
    NumericSplit["4 Numeric Features:<br/>ClaimAmount, PatientAge, PatientIncome, Cluster"]
    CatSplit["6 Categorical Features:<br/>Gender, Specialty, MaritalStatus, Employment, ClaimType, Submission"]

    Scaler["StandardScaler<br/>z = (x - mu) / sigma"]
    Encoder["OneHotEncoder<br/>sparse_output=False, drop=None"]

    Concat["Concatenation Layer<br/>Dense Feature Vector (dim=29)"]

    Raw --> DateExtract
    DateExtract --> NumericSplit
    DateExtract --> CatSplit
    NumericSplit --> Scaler
    CatSplit --> Encoder
    Scaler --> Concat
    Encoder --> Concat
```

### Preprocessing Formulas
1. **Standard Normalization (Numeric Features):**
   For each numeric feature $x_j$, the scaled representation $z_j$ is computed as:
   $$z_j = \frac{x_j - \mu_j}{\sigma_j}$$
   where $\mu_j$ is the training sample mean and $\sigma_j$ is the training sample standard deviation.
2. **One-Hot Encoding (Categorical Features):**
   Each categorical column with $K$ unique categories is expanded into $K$ orthogonal binary indicator variables:
   $$e_{jk} = \mathbb{I}(x_j = k), \quad \text{for } k \in \{1, \dots, K\}$$
3. **Temporal Decomposition:**
   Given ISO-8601 date string `YYYY-MM-DD`:
   $$\text{ClaimYear} = \text{Year}(\text{ClaimDate}), \quad \text{ClaimMonth} = \text{Month}(\text{ClaimDate}), \quad \text{ClaimDayOfWeek} = \text{Weekday}(\text{ClaimDate}) \in [0, 6]$$

---

## 4. The 29-Feature Baseline Vector Contract

The exact frozen 29-feature contract is indexed as follows:

| Index | Feature Name | Source Column | Transformation |
|---|---|---|---|
| 0 | `num__ClaimAmount` | `ClaimAmount` | StandardScaler |
| 1 | `num__PatientAge` | `PatientAge` | StandardScaler |
| 2 | `num__PatientIncome` | `PatientIncome` | StandardScaler |
| 3 | `num__Cluster` | `Cluster` | StandardScaler |
| 4 | `num__ClaimYear` | `ClaimDate` (extracted) | StandardScaler |
| 5 | `num__ClaimMonth` | `ClaimDate` (extracted) | StandardScaler |
| 6 | `num__ClaimDayOfWeek` | `ClaimDate` (extracted) | StandardScaler |
| 7 | `cat__PatientGender_F` | `PatientGender` | OneHotEncoder |
| 8 | `cat__PatientGender_M` | `PatientGender` | OneHotEncoder |
| 9 | `cat__ProviderSpecialty_Cardiology` | `ProviderSpecialty` | OneHotEncoder |
| 10 | `cat__ProviderSpecialty_General Practice` | `ProviderSpecialty` | OneHotEncoder |
| 11 | `cat__ProviderSpecialty_Neurology` | `ProviderSpecialty` | OneHotEncoder |
| 12 | `cat__ProviderSpecialty_Orthopedics` | `ProviderSpecialty` | OneHotEncoder |
| 13 | `cat__ProviderSpecialty_Pediatrics` | `ProviderSpecialty` | OneHotEncoder |
| 14 | `cat__PatientMaritalStatus_Divorced` | `PatientMaritalStatus` | OneHotEncoder |
| 15 | `cat__PatientMaritalStatus_Married` | `PatientMaritalStatus` | OneHotEncoder |
| 16 | `cat__PatientMaritalStatus_Single` | `PatientMaritalStatus` | OneHotEncoder |
| 17 | `cat__PatientMaritalStatus_Widowed` | `PatientMaritalStatus` | OneHotEncoder |
| 18 | `cat__PatientEmploymentStatus_Employed` | `PatientEmploymentStatus` | OneHotEncoder |
| 19 | `cat__PatientEmploymentStatus_Retired` | `PatientEmploymentStatus` | OneHotEncoder |
| 20 | `cat__PatientEmploymentStatus_Student` | `PatientEmploymentStatus` | OneHotEncoder |
| 21 | `cat__PatientEmploymentStatus_Unemployed`| `PatientEmploymentStatus` | OneHotEncoder |
| 22 | `cat__ClaimType_Emergency` | `ClaimType` | OneHotEncoder |
| 23 | `cat__ClaimType_Inpatient` | `ClaimType` | OneHotEncoder |
| 24 | `cat__ClaimType_Outpatient` | `ClaimType` | OneHotEncoder |
| 25 | `cat__ClaimType_Routine` | `ClaimType` | OneHotEncoder |
| 26 | `cat__ClaimSubmissionMethod_Online` | `ClaimSubmissionMethod` | OneHotEncoder |
| 27 | `cat__ClaimSubmissionMethod_Paper` | `ClaimSubmissionMethod` | OneHotEncoder |
| 28 | `cat__ClaimSubmissionMethod_Phone` | `ClaimSubmissionMethod` | OneHotEncoder |

---

## 5. Four Experimental Regimes & Ablation Studies

To guarantee research integrity, eliminate data leakage, and evaluate real-world production performance, the system formulates **four distinct experimental regimes** (`submission/scripts/run_pipeline.py`):

```mermaid
graph TD
    A["Raw Clinical Claims"] --> B["1. Baseline Regime (29 Features)<br/>Full feature set + Cluster, Stratified 70/15/15"]
    A --> C["2. Intake Regime (28 Features)<br/>Cluster Excluded to prevent synthetic artifact leakage"]
    A --> D["3. No-Amount Ablation (27 Features)<br/>Cluster + ClaimAmount Excluded to test non-financial behavior"]
    A --> E["4. Temporal Regime (28 Features)<br/>Chronological 70/15/15 split by ClaimDate"]
```

### Regime 1: Baseline Contract (`baseline`)
- **Dimensions:** 29 features.
- **Split Strategy:** Stratified random split (70% train = 3,150; 15% validation = 675; 15% test = 675).
- **Purpose:** Direct comparison against historical benchmarks and classical models.

### Regime 2: Intake Contract (`intake`)
- **Dimensions:** 28 features (excludes `Cluster`).
- **Research Rationale:** In the raw dataset, `Cluster` is an unsupervised synthetic grouping that correlates unnaturally with fraud labels. In a live hospital intake desk, a new claim does not arrive with a pre-assigned cluster label. Removing it evaluates true operational generalization.

### Regime 3: No-Amount Ablation (`no_amount`)
- **Dimensions:** 27 features (excludes `Cluster` and `ClaimAmount`).
- **Research Rationale:** Demonstrates whether model discriminative capacity relies solely on inflated financial amounts or if behavioral patterns (e.g. specialty, demographics, submission channel, day-of-week) provide sufficient fraud signal.

### Regime 4: Chronological Temporal Split (`temporal`)
- **Dimensions:** 28 features (intake contract).
- **Split Strategy:** Strictly chronological order based on `ClaimDate`:
  - Train: Earliest 70% of claims (before Cutoff Date 1).
  - Validation: Next 15% of claims (between Cutoff Date 1 and 2).
  - Test: Most recent 15% of claims (after Cutoff Date 2).
- **Research Rationale:** Simulates live deployment where models trained on historical data predict future claims. Mitigates temporal look-ahead bias and reveals seasonal or temporal concept drift.

**Evidence:** `Approch-1/scripts/preprocess.py`, `Approch-1/data/processed/feature_names.txt`, `Approch-2-DL/scripts/dl_common.py`, `Approch-2-DL/results/processed/feature_names.txt`, `Approch-2-DL/results/processed/contract_metadata.json`, `submission/scripts/run_pipeline.py`.
