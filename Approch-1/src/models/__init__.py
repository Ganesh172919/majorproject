"""
Modular Machine Learning & Deep Learning model implementations for Approach 1 Fraud Detection.

Exposes base abstract classes and concrete classifier wrappers equipped with
rigorous pedagogical docstrings explaining loss functions (penalized binary cross-entropy,
second-order Taylor gradient objectives, soft-margin margin slacks, weighted deviance),
unified class weighting (w = N_neg / N_pos = 2,961 / 189 ~= 15.67), asymmetric cost optimization,
dual threshold tuning (F1 and financial cost minimization), uncertainty estimation, and interpretability.
"""
from .base_model import BaseFraudClassifier
from .logistic_regression import FraudLogisticRegression
from .random_forest import FraudRandomForest
from .xgboost_model import FraudXGBoost
from .svm_model import FraudSVM
from .gradient_boosting import FraudGradientBoosting
from .deep_learning import FraudDenseMLP

__all__ = [
    'BaseFraudClassifier',
    'FraudLogisticRegression',
    'FraudRandomForest',
    'FraudXGBoost',
    'FraudSVM',
    'FraudGradientBoosting',
    'FraudDenseMLP'
]
