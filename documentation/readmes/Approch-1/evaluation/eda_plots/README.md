# Exploratory Data Analysis (EDA) Figures (`Approch-1/evaluation/eda_plots/`)

## 1. Directory Overview

Contains **10 high-DPI EDA figures** (150 DPI PNGs) generated directly from `Health Insurance Fraud Claims.xlsx` ($N=4,500$) via [`Approch-1/scripts/eda_plots.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/scripts/eda_plots.py).

---

## 2. File-by-File Inventory

- `target_distribution.png`: Class frequency bar plot showing severe imbalance (`4,230 Legitimate` vs. `270 Fraud`, 6.0% positive).
- `claim_amount_by_target.png`: Boxplot of `ClaimAmount` split by `ClaimLegitimacy` highlighting elevated fraud claim payouts.
- `age_distribution.png`: Histogram + KDE of `PatientAge` across the 4,500-claim cohort.
- `income_vs_amount.png`: Stratified scatter plot (`n=800` sample) comparing `PatientIncome` vs. `ClaimAmount` by legitimacy.
- `correlation_heatmap.png`: Pearson correlation heatmap of core numeric attributes (`ClaimAmount`, `PatientAge`, `PatientIncome`, `Cluster`).
- `claim_type_counts.png`: Categorical frequency distribution across `ClaimType` (`Routine`, `Emergency`, `Outpatient`, `Inpatient`).
- `cluster_target.png`: Grouped countplot of `Cluster` (`0..3`) vs. `ClaimLegitimacy` visualizing high fraud density in Cluster 1.
- `monthly_fraud_trend.png`: Monthly time-series plot (`ClaimMonth` 1–12) tracking seasonal fraud ratio fluctuations.
- `specialty_target.png`: Horizontal countplot of `ProviderSpecialty` stratified by target class.
- `claimstatus_target.png`: Diagnostic cross-plot of post-hoc `ClaimStatus` vs. `ClaimLegitimacy` motivating strict leakage exclusion of `ClaimStatus`.
