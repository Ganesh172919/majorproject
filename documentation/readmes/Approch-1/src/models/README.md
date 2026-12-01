# Approach 1 Model Implementations (`Approch-1/src/models/`)

## 1. Directory Overview & Class Hierarchy

This directory contains standardized, object-oriented classifier wrappers implementing the unified `BaseFraudClassifier` abstract interface.

```mermaid
classDiagram
    class BaseFraudClassifier {
        <<abstract>>
        +fit(X, y)
        +predict(X)
        +predict_proba(X)
        +optimize_threshold(X_val, y_val)
        +evaluate_cost(y_true, y_pred, C_FP, C_FN)
    }

    BaseFraudClassifier <|-- RandomForestFraudClassifier
    BaseFraudClassifier <|-- XGBoostFraudClassifier
    BaseFraudClassifier <|-- HistGradientBoostingFraudClassifier
    BaseFraudClassifier <|-- SVMFraudClassifier
    BaseFraudClassifier <|-- LogisticRegressionFraudClassifier
    BaseFraudClassifier <|-- TabularDenseMLPFraudClassifier
```

---

## 2. File-by-File Technical Reference

### [`base_model.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/base_model.py)
- **Role:** Abstract base contract and cost-sensitive evaluation framework.
- **Mathematical Formulations:**
  - Cost Matrix: $C_{FN} = \$10,000$ (undetected fraud), $C_{FP} = \$150$ (investigative desk review).
  - Bayes optimal cutoff: $c^* = \frac{C_{FP}}{C_{FP} + C_{FN}} \approx 0.0148$.
  - F1 threshold optimization: $c^*_{F1} = \arg\max_{c} F_1(c)$.
  - Financial risk minimization: $c^*_{\text{Cost}} = \arg\min_{c} \left[ C_{FP} \cdot \text{FP}(c) + C_{FN} \cdot \text{FN}(c) \right]$.
  - Brier score: $\text{BS} = \frac{1}{N} \sum_{i=1}^N (p_i - y_i)^2$.

### [`random_forest.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/random_forest.py)
- **Estimator:** `RandomForestClassifier(n_estimators=300, class_weight='balanced', random_state=42)`.
- **Properties:** Bootstrap ensemble of 300 de-correlated trees penalizing minority misclassifications.

### [`xgboost_model.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/xgboost_model.py)
- **Estimator:** `XGBClassifier(n_estimators=100, max_depth=6, learning_rate=0.3, scale_pos_weight=15.67)`.
- **Properties:** Gradient boosted trees optimized via regularized logistic loss.

### [`gradient_boosting.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/gradient_boosting.py)
- **Estimator:** `HistGradientBoostingClassifier(max_iter=100, class_weight='balanced', random_state=42)`.
- **Properties:** Discretizes numerical features into 256 integer bins for ultra-fast split finding.

### [`svm_model.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/svm_model.py)
- **Estimator:** `SVC(kernel='rbf', C=1.0, gamma='scale', class_weight='balanced', random_state=42)`.
- **Properties:** Maximum-margin hyperplane classifier using Gaussian Radial Basis Function kernel.

### [`logistic_regression.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/logistic_regression.py)
- **Estimator:** `LogisticRegression(max_iter=2000, penalty='l2', class_weight='balanced', random_state=42)`.
- **Properties:** L2-regularized maximum-likelihood linear estimator.

### [`deep_learning.py`](file:///c:/Users/RAVIPRAKASH/mini-project/Approch-1/src/models/deep_learning.py)
- **Estimator:** PyTorch `DenseMLP` classifier wrapper conforming to the scikit-learn estimator interface (`fit`, `predict`, `predict_proba`).
