"""
Explainable AI (XAI) Module for Healthcare Fraud Prediction Models.
===================================================================
Provides dual-paradigm interpretability for Approach 1 classifiers:
  1. Global Model-Agnostic Permutation Importance:
     Measures drop in PR-AUC (Average Precision) when each feature column is shuffled
     across validation folds, quantifying global dependence without leaking ground truth.
  2. Local Instance-Level Model Response Attributions:
     Computes directional attribution deltas delta_g = f(x) - f(x with group g replaced by mu_g)
     by replacing one-hot encoded groups by their empirical training-set baseline means.
     Separates risk-elevating factors (delta_g > 0) from protective factors (delta_g < 0).
     Explicitly distinguished from optional exact Tree SHAP (TreeExplainer).
Attributions feed directly into ClaimDecisionModel for transparent SIU narration.
"""
from typing import Dict, Any, List, Tuple, Optional
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.inspection import permutation_importance
from .inference_integrity import classifier_scores

def compute_permutation_importance(
    estimator,
    X_val: np.ndarray,
    y_val: np.ndarray,
    feature_names: List[str],
    n_repeats: int = 5,
    random_state: int = 42
) -> Dict[str, float]:
    """
    Computes model-agnostic permutation feature importance on validation data.
    Works for SVM, HistGradientBoosting, LogisticRegression, etc.
    """
    r = permutation_importance(
        estimator, X_val, y_val,
        n_repeats=n_repeats,
        random_state=random_state,
        scoring='average_precision',
        n_jobs=-1
    )
    importances = r.importances_mean
    return dict(zip(feature_names, [float(v) for v in importances]))

def explain_single_claim(
    claim_vector: np.ndarray,
    feature_names: List[str],
    baseline_vector: np.ndarray,
    model,
    top_k: int = 6
) -> Dict[str, Any]:
    """Explain actual score changes, never infer direction from tree importance.

    For each original field g, replace its encoded coordinates by the training
    mean and measure delta_g = f(x) - f(x with g replaced). All one-hot columns
    for a field are replaced together. This is a model sensitivity diagnostic:
    interactions mean the deltas need not add to f(x)-f(baseline), and the mean
    categorical vector is an interpolation, not a real patient. No causal or
    clinical interpretation is warranted. Tree SHAP is exposed separately when
    the optional dependency supports the installed estimator.
    """
    x = np.asarray(claim_vector, dtype=float).reshape(-1)
    baseline = np.asarray(baseline_vector, dtype=float).reshape(-1)
    if len(x) != len(feature_names) or baseline.shape != x.shape:
        raise ValueError("XAI vectors must match the saved feature contract")
    if not hasattr(model, "predict_proba"):
        raise ValueError("Local probability explanation requires predict_proba")
    groups: Dict[str, List[int]] = {}
    for i, name in enumerate(feature_names):
        # Saved OHE names have the raw field followed by an underscore/category.
        group = name.split("_", 1)[0]
        groups.setdefault(group, []).append(i)
    interventions = np.tile(x, (len(groups), 1))
    for row, indices in enumerate(groups.values()):
        interventions[row, indices] = baseline[indices]
    all_scores = classifier_scores(model, np.vstack([x, baseline, interventions]))
    score, baseline_score = float(all_scores[0]), float(all_scores[1])
    contributions = score - all_scores[2:]
    total_abs = float(np.abs(contributions).sum())
    feature_impacts = [{
        "feature": name,
        "impact_score": round(float(impact), 6),
        "normalized_importance": round(float(abs(impact) / total_abs), 6) if total_abs else 0.0,
        "replacement_score": round(float(replacement), 6),
        "direction": "Increases Fraud Risk" if impact > 0 else ("Reduces Fraud Risk" if impact < 0 else "No measured change"),
    } for name, impact, replacement in zip(groups, contributions, all_scores[2:])]
    feature_impacts.sort(key=lambda a: abs(a["impact_score"]), reverse=True)
    result = {
        "method": "grouped_training_mean_replacement",
        "model_name": type(model).__name__,
        "score": round(score, 6), "baseline_score": round(baseline_score, 6),
        "is_additive": False, "is_causal": False,
        "interaction_residual": round(score - baseline_score - float(contributions.sum()), 6),
        "limitation": "Sensitivity to training-mean replacement; correlated fields and interactions limit interpretation. Not SHAP or causal evidence.",
        "attributions": feature_impacts[:top_k * 2],
        "all_attributions": feature_impacts,
        "top_risk_factors": [a for a in feature_impacts if a["impact_score"] > 0][:top_k],
        "top_protective_factors": [a for a in feature_impacts if a["impact_score"] < 0][:top_k],
    }
    result["tree_shap"] = _optional_tree_shap(model, x, feature_names)
    return result


def _optional_tree_shap(model, x: np.ndarray, feature_names: List[str]) -> Dict[str, Any]:
    """Return true Tree SHAP if installed; never relabel replacement as SHAP."""
    try:
        import shap
    except ImportError:
        return {"available": False, "reason": "Optional SHAP package is not installed in this runtime"}
    try:
        # Explain the scoring object. Forest.estimator is an unfitted template;
        # wrappers may also transform scores relative to an inner estimator.
        # Unsupported scoring objects must abstain rather than switch targets.
        explanation = shap.TreeExplainer(model)(x.reshape(1, -1))
        values = np.asarray(explanation.values)
        values = values[0, :, 1] if values.ndim == 3 else values[0]
        return {"available": True, "method": "TreeExplainer", "output_space": "estimator default (raw margin or probability)",
                "attributions": [{"feature": n, "value": float(v)} for n, v in zip(feature_names, values)]}
    except Exception as exc:
        return {"available": False, "reason": f"Estimator unsupported by installed TreeExplainer: {type(exc).__name__}"}

def plot_xai_waterfall(
    explanation: Dict[str, Any],
    claim_id: str,
    fraud_prob: float,
    save_path: str
):
    """Generates an aesthetic XAI horizontal waterfall bar chart."""
    attributions = explanation['attributions'][:8]
    if not attributions:
        return

    features = [a['feature'] for a in attributions][::-1]
    scores = [a['impact_score'] for a in attributions][::-1]
    colors = ['#d9534f' if s > 0 else '#5cb85c' for s in scores]

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.barh(features, scores, color=colors, height=0.6)
    ax.axvline(0, color='black', linewidth=0.8, linestyle='--')
    ax.set_xlabel('Relative Feature Contribution to Fraud Score', fontsize=10, fontweight='bold')
    ax.set_title(f'XAI Claim Attribution (Claim: {claim_id} | Risk: {fraud_prob*100:.1f}%)', fontsize=11, fontweight='bold')

    for bar in bars:
        w = bar.get_width()
        x_pos = w + (0.01 if w >= 0 else -0.01)
        ha = 'left' if w >= 0 else 'right'
        ax.annotate(f'{w:+.3f}', (x_pos, bar.get_y() + bar.get_height()/2),
                    ha=ha, va='center', fontsize=8, fontweight='bold')

    plt.tight_layout()
    plt.savefig(save_path, dpi=200)
    plt.close()
