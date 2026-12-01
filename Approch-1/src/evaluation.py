"""
Rigorous evaluation suite for fraud classification models.
Computes multi-dimensional performance metrics, threshold optimization,
calibration curves, and cross-validation statistics.
"""
from typing import Dict, Any, List, Tuple, Optional
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    ConfusionMatrixDisplay,
    RocCurveDisplay,
    PrecisionRecallDisplay,
    precision_recall_curve
)
from sklearn.calibration import calibration_curve
from sklearn.model_selection import StratifiedKFold

def calculate_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.50
) -> Dict[str, Any]:
    """
    Computes comprehensive binary classification metrics for imbalanced datasets.
    """
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    
    total = len(y_true)
    accuracy = float(accuracy_score(y_true, y_pred))
    precision = float(precision_score(y_true, y_pred, zero_division=0))
    recall = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))
    specificity = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    balanced_acc = float((recall + specificity) / 2.0)
    
    try:
        roc_auc = float(roc_auc_score(y_true, y_prob))
    except Exception:
        roc_auc = 0.5
        
    try:
        pr_auc = float(average_precision_score(y_true, y_prob))
    except Exception:
        pr_auc = float(y_true.mean())

    brier = float(brier_score_loss(y_true, y_prob))
    
    return {
        'threshold': round(float(threshold), 4),
        'accuracy': round(accuracy, 6),
        'precision': round(precision, 6),
        'recall': round(recall, 6),
        'f1': round(f1, 6),
        'specificity': round(specificity, 6),
        'balanced_accuracy': round(balanced_acc, 6),
        'roc_auc': round(roc_auc, 6),
        'pr_auc': round(pr_auc, 6),
        'brier_score': round(brier, 6),
        'tn': int(tn),
        'fp': int(fp),
        'fn': int(fn),
        'tp': int(tp),
        'total': int(total)
    }

def find_optimal_threshold(y_val: np.ndarray, y_val_prob: np.ndarray) -> float:
    """
    Identifies decision threshold that maximizes F1 score on validation set.
    Breaks ties by selecting higher threshold to minimize false alerts.
    """
    precisions, recalls, thresholds = precision_recall_curve(y_val, y_val_prob)
    # Exclude boundary
    p = precisions[:-1]
    r = recalls[:-1]
    sum_pr = p + r
    f1_scores = np.divide(2 * p * r, sum_pr, out=np.zeros_like(p), where=sum_pr > 0)
    
    if len(f1_scores) == 0 or np.all(f1_scores == 0):
        return 0.50
        
    best_idx = np.flatnonzero(np.isclose(f1_scores, f1_scores.max(), rtol=0, atol=1e-8))[-1]
    optimal_th = float(thresholds[best_idx])
    return float(np.clip(optimal_th, 0.05, 0.95))

def run_stratified_cross_validation(
    model_factory_fn,
    X: np.ndarray,
    y: np.ndarray,
    n_splits: int = 5,
    random_state: int = 42,
    raw_features: Optional[pd.DataFrame] = None,
    preprocessor_factory=None,
) -> Dict[str, Any]:
    """
    Runs 5-fold Stratified Cross-Validation and calculates mean and standard deviation.
    """
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    fold_metrics = []

    for fold, (train_idx, val_idx) in enumerate(skf.split(X, y), 1):
        X_tr, y_tr = X[train_idx], y[train_idx]
        X_va, y_val_f = X[val_idx], y[val_idx]
        if raw_features is not None:
            if preprocessor_factory is None:
                raise ValueError("A preprocessing factory is required for fold-local fitting")
            # Fit scaling/encoding inside each training fold. Even an unsupervised
            # transform must not learn the held-out fold's numeric distribution.
            preprocessor = preprocessor_factory()
            X_tr = preprocessor.fit_transform(raw_features.iloc[train_idx]).astype(np.float32)
            X_va = preprocessor.transform(raw_features.iloc[val_idx]).astype(np.float32)

        model = model_factory_fn()
        model.fit(X_tr, y_tr)
        probs = model.predict_proba(X_va)
        
        # Selecting a threshold using the same fold labels used for scoring
        # inflates CV performance. Threshold tuning belongs to the outer validation
        # partition; CV here evaluates the predeclared 0.50 policy.
        m = calculate_metrics(y_val_f, probs, threshold=0.50)
        m['fold'] = fold
        fold_metrics.append(m)

    df_folds = pd.DataFrame(fold_metrics)
    summary = {}
    for col in ['accuracy', 'precision', 'recall', 'f1', 'roc_auc', 'pr_auc', 'brier_score']:
        summary[f'{col}_mean'] = round(float(df_folds[col].mean()), 6)
        summary[f'{col}_std'] = round(float(df_folds[col].std()), 6)

    return {
        'folds': fold_metrics,
        'summary': summary
    }

def plot_confusion_matrix(y_true, y_pred, title, save_path):
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    disp = ConfusionMatrixDisplay.from_predictions(
        y_true, y_pred,
        display_labels=['Legitimate', 'Fraud'],
        cmap='Blues',
        values_format='d',
        ax=ax,
        colorbar=True
    )
    ax.set_title(title, fontsize=12, fontweight='bold', pad=10)
    plt.tight_layout()
    plt.savefig(save_path, dpi=200)
    plt.close()

def plot_roc_curve(y_true, y_prob, model_name, roc_auc, save_path):
    fig, ax = plt.subplots(figsize=(6, 5))
    disp = RocCurveDisplay.from_predictions(
        y_true, y_prob,
        name=f'{model_name} (AUC = {roc_auc:.4f})',
        ax=ax
    )
    disp.line_.set_color('navy')
    disp.line_.set_linewidth(2)
    ax.plot([0, 1], [0, 1], 'k--', alpha=0.6, label='Random Guess')
    ax.set_title(f'{model_name} — ROC Curve (Test Set)', fontsize=12, fontweight='bold')
    ax.grid(alpha=0.3)
    ax.legend(loc='lower right')
    plt.tight_layout()
    plt.savefig(save_path, dpi=200)
    plt.close()

def plot_pr_curve(y_true, y_prob, model_name, pr_auc, save_path):
    fig, ax = plt.subplots(figsize=(6, 5))
    disp = PrecisionRecallDisplay.from_predictions(
        y_true, y_prob,
        name=f'{model_name} (AP = {pr_auc:.4f})',
        ax=ax
    )
    disp.line_.set_color('darkorange')
    disp.line_.set_linewidth(2)
    baseline_ap = float(y_true.mean())
    ax.axhline(baseline_ap, color='navy', linestyle='--', alpha=0.6, label=f'Prevalence ({baseline_ap:.3f})')
    ax.set_title(f'{model_name} — Precision-Recall Curve', fontsize=12, fontweight='bold')
    ax.grid(alpha=0.3)
    ax.legend(loc='lower left')
    plt.tight_layout()
    plt.savefig(save_path, dpi=200)
    plt.close()

def plot_calibration_curves(models_dict, X_test, y_test, save_path):
    """Plots probability calibration reliability diagrams for all models."""
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot([0, 1], [0, 1], "k:", label="Perfect Calibration")

    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b']
    for idx, (name, model) in enumerate(models_dict.items()):
        probs = model.predict_proba(X_test)
        prob_true, prob_pred = calibration_curve(y_test, probs, n_bins=8, strategy='uniform')
        ax.plot(prob_pred, prob_true, "s-", label=name, color=colors[idx % len(colors)], linewidth=1.8, markersize=5)

    ax.set_ylabel("Observed Fraud Proportion", fontsize=11)
    ax.set_xlabel("Mean Predicted Probability", fontsize=11)
    ax.set_title("Probability Calibration Reliability Curves (Test Split)", fontsize=13, fontweight='bold')
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left")
    plt.tight_layout()
    plt.savefig(save_path, dpi=200)
    plt.close()
