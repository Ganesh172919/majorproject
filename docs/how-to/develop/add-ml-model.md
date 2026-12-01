---
title: "How to Add a New Machine Learning or Deep Learning Model"
description: Complete procedure for training, serializing, registering, and serving a new tabular classifier within the platform.
quadrant: how-to
audience: [developer, ml-engineer]
owner: "@ganesh"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/src/features.py", "ml-service/app/services/classical_service.py", "Approch-2-DL/scripts/dl_advanced_models.py"]
---

# How to Add a New Machine Learning or Deep Learning Model

Use this guide when you want to benchmark a new tabular architecture or classifier against the established 29-feature contract.

---

## Prerequisites
- Clean clinical dataset at `Health Insurance Fraud Claims.xlsx`.
- Strict compliance with **Leakage Prevention**: Never include `ClaimStatus`.

---

## Step 1: Align with the 29-Feature Contract

Open `Approch-1/src/features.py` or inspect [29-Feature Contract Reference](../../reference/ai/29-feature-contract.md).
Ensure your model consumes the standardized 29-dimensional vector:
- Continuous (3): `ClaimAmount`, `PatientAge`, `PatientIncome`.
- Categorical One-Hot (23): Gender (2), Specialty (5), MaritalStatus (4), EmploymentStatus (4), ClaimType (4), SubmissionMethod (3), Cluster (4).
- Temporal (3): `ClaimYear`, `ClaimMonth`, `ClaimDayOfWeek`.

---

## Step 2: Train with Class-Weight Balancing

Because fraud prevalence is $6.0\%$ ($N_{legit} = 4,230$, $N_{fraud} = 270$), you must apply inverse class-frequency weighting:

$$w_{fraud} = \frac{4230}{270} \approx 15.67$$

Example training snippet:
```python
from sklearn.ensemble import ExtraTreesClassifier
import joblib

model = ExtraTreesClassifier(
    n_estimators=300,
    class_weight={0: 1.0, 1: 15.67},
    random_state=42
)
model.fit(X_train, y_train)

# Save checkpoint
joblib.dump(model, "Approch-1/models/extra_trees.joblib")
```

---

## Step 3: Register in ML Inference Microservice

In `ml-service/app/services/classical_service.py`:
1. Add the model name to `SUPPORTED_MODELS`:
   ```python
   SUPPORTED_MODELS = [
       "LogisticRegression", "RandomForest", "XGBoost",
       "SVM", "GradientBoosting", "DenseMLP", "ExtraTrees"
   ]
   ```
2. Add checkpoint file mapping:
   ```python
   CHECKPOINT_MAP["ExtraTrees"] = "extra_trees.joblib"
   ```

---

## Step 4: Verify via Microservice Endpoint

```powershell
curl -X POST "http://127.0.0.1:8000/predict/ml?model=ExtraTrees" `
  -H "Content-Type: application/json" `
  -d '{
    "ClaimAmount": 9500.0,
    "ClaimDate": "2024-03-15",
    "PatientAge": 62,
    "PatientGender": "M",
    "ProviderSpecialty": "Cardiology",
    "PatientIncome": 28000.0,
    "PatientMaritalStatus": "Single",
    "PatientEmploymentStatus": "Retired",
    "ClaimType": "Inpatient",
    "ClaimSubmissionMethod": "Paper",
    "Cluster": 1
  }'
```

**Verify:** Endpoint returns HTTP 200 with `prediction: "Fraud"`, calibrated score, and `feature_count: 29`.

**Evidence:** `Approch-1/src/features.py`, `ml-service/app/services/classical_service.py`, `Approch-1/models/`
