---
title: "Conceptual Explanation: Class Imbalance & Cost-Sensitive Weighting"
description: "Mathematical treatment of the 6.0% minority fraud distribution, cost-sensitive loss weighting (w = 15.67), Gini split adjustments, and PR-AUC metric selection."
quadrant: explanation
audience: [data-scientist, ml-engineer, auditor]
owner: "@ganesh"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["Approch-1/src/models/xgboost_model.py", "Approch-1/src/models/random_forest.py", "Approch-2-DL/scripts/train_supervised.py"]
---

# Conceptual Explanation: Class Imbalance & Cost-Sensitive Weighting

This document analyzes the mathematical treatment of severe class imbalance in the 4,500 claims dataset ($6.0\%$ fraud prevalence), detailing why algorithmic cost-weighting was selected over synthetic oversampling (SMOTE) and naive downsampling.

---

## 1. Class Distribution & Penalization Geometry (ASCII View)

```
===================================================================================================================
                                   CLASS DISTRIBUTION & PENALTY GEOMETRY (ASCII)
===================================================================================================================

  Total Claims Dataset: N = 4,500 claims

  [ LEGITIMATE CLASS: 94.0% ]  (N_0 = 4,230 claims)
  ████████████████████████████████████████████████████████████████████████████████████  Weight w_0 = 0.5319
  
  [ FRAUDULENT CLASS: 6.0% ]   (N_1 = 270 claims)
  █████  Weight w_1 = 8.3333  (Relative Multiplier w_rel = w_1 / w_0 = 15.67x)

  -----------------------------------------------------------------------------------------------------------------
  The Naive Accuracy Trap:
  A trivial majority classifier predicting y = 0 for all instances achieves:
    * Accuracy  : 94.00%  (Superficially high)
    * Precision :  0.00%
    * Recall    :  0.00%  (Misses 100% of all fraudulent billing syndicates)
    * F1-Score  :  0.00%  (Complete system failure)

  The Cost-Sensitive Solution:
  Every missed fraud instance (False Negative) incurs 15.67x greater penalty gradient in the objective loss:
    * XGBoost scale_pos_weight = 15.67 -> F1-Score = 0.9877 | Recall = 100.0% (Zero missed fraud cases)
===================================================================================================================
```

---

## 2. Imbalanced Learning Strategies Mindmap

```mermaid
mindmap
  root((Class Imbalance))
    ::icon(fa fa-scale-unbalanced)
    Distribution Geometry
      N = 4,500 Total Claims
      N_neg = 4,230 Legitimate (94.0%)
      N_pos = 270 Fraudulent (6.0%)
      Imbalance Ratio: 15.67 to 1
    Technique Selection
      Discarded: Random Undersampling
        Discards 3,960 authentic claims
        Destroys clinical variance
      Discarded: SMOTE Oversampling
        Synthesizes artificial claims
        Distorts non-convex categorical one-hot boundaries
      Adopted: Cost-Sensitive Loss Weighting
        Exact analytic multiplier w = 15.67
        Zero discarded claims
        Zero synthetic artifacts
    Algorithmic Implementations
      XGBoost & LightGBM
        scale_pos_weight = 15.67
      Random Forest & Scikit-learn
        class_weight = 'balanced'
        Split optimization via weighted Gini impurity
      PyTorch Tabular Neural Networks
        BCEWithLogitsLoss pos_weight = 15.67
    Metric Governance
      Priority: PR-AUC (Average Precision)
      F1-Score at Tuned Threshold
      Recall = 100.0% Target
```

---

## 3. Mathematical Formulations

### 3.1 Objective Loss Weighting in XGBoost

In gradient-boosted decision trees, the loss function weights the positive minority instances by $w_{\text{pos}} = 15.67$:

$$\mathcal{L} = -\sum_{i=1}^{N} \left[ w_{\text{pos}} \cdot y_i \log(p_i) + (1 - y_i) \log(1 - p_i) \right]$$

The first and second order gradients computed at iteration $m$ for instance $i$ become:

$$g_i = \begin{cases} 
w_{\text{pos}} \cdot (p_i - 1) & \text{if } y_i = 1 \\ 
p_i & \text{if } y_i = 0 
\end{cases}, \quad 
h_i = \begin{cases} 
w_{\text{pos}} \cdot p_i (1 - p_i) & \text{if } y_i = 1 \\ 
p_i (1 - p_i) & \text{if } y_i = 0 
\end{cases}$$

Because $w_{\text{pos}} = 15.67$, candidate tree splits that isolate true fraud instances achieve $15.67\times$ greater reduction in objective error, preventing trees from treating the $6.0\%$ fraud cohort as negligible background noise.

### 3.2 Weighted Gini Impurity in Random Forest (`Approch-1/src/models/random_forest.py`)

Under `class_weight='balanced'`, each training instance $i$ receives weight $w_{y_i}$:

$$w_1 = \frac{N}{2 \times N_{\text{pos}}} = \frac{3150}{2 \times 189} \approx 8.3333, \quad w_0 = \frac{N}{2 \times N_{\text{neg}}} = \frac{3150}{2 \times 2961} \approx 0.5319$$

The relative ratio is identically:

$$\frac{w_1}{w_0} = \frac{2961}{189} \approx 15.67$$

At any decision tree node $t$ with instance subset $D_t$, the weighted class probability estimate is:

$$p_w(k \mid t) = \frac{\sum_{i \in D_t : y_i = k} w_{y_i}}{\sum_{i \in D_t} w_{y_i}}$$

And optimal split $s^*$ maximizes weighted Gini impurity reduction:

$$\Delta I_G(s, t) = I_G(t) - \left[ \frac{W_L}{W_t} I_G(t_L) + \frac{W_R}{W_t} I_G(t_R) \right]$$

---

## 4. Implementation Code Snippets

### 4.1 PyTorch Tabular Loss Weighting (`Approch-2-DL/scripts/train_supervised.py`)

```python
# Approch-2-DL/scripts/train_supervised.py (Production Implementation)
import torch
from torch import nn

# Inverse prevalence weight: 4230 legitimate / 270 fraud = 15.6667
POS_WEIGHT = torch.tensor([15.67])

criterion = nn.BCEWithLogitsLoss(pos_weight=POS_WEIGHT)

def train_epoch(model, dataloader, optimizer):
    model.train()
    total_loss = 0.0
    for features, targets in dataloader:
        optimizer.zero_grad()
        logits = model(features)
        # Loss computes 15.67x penalty on positive targets (targets == 1.0)
        loss = criterion(logits, targets)
        loss.backward()
        optimizer.step()
        total_loss += loss.item()
    return total_loss / len(dataloader)
```

### 4.2 XGBoost Hyperparameter Configuration (`Approch-1/src/models/xgboost_model.py`)

```python
# Approch-1/src/models/xgboost_model.py (Production Implementation)
from xgboost import XGBClassifier

def build_champion_xgboost() -> XGBClassifier:
    """Configures XGBoost with exact inverse prevalence weight."""
    return XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.80,
        colsample_bytree=0.80,
        scale_pos_weight=15.67,  # Exact 4230/270 class weighting
        random_state=42,
        eval_metric="aucpr",      # Optimizes Precision-Recall AUC during boosting
        use_label_encoder=False
    )
```

**Evidence:** `Approch-1/src/models/xgboost_model.py`, `Approch-1/src/models/random_forest.py`, `Approch-2-DL/scripts/train_supervised.py`, `SUBMISSION_VERIFICATION_REPORT.md`
