"""
Generates publication-ready figures for the IEEE Research Paper.
Plots system architecture, multi-model ROC/PR curves, calibration diagrams,
billing distribution by legitimacy, and XAI feature attributions.
"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import joblib

APPROACH_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APPROACH_ROOT))

from src.config import PAPER_FIGURES_DIR, PROCESSED_DATA_DIR, RAW_DATA_PATH, MODELS_DIR

def build_paper_figures():
    PAPER_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", palette="muted")
    plt.rcParams.update({'font.sans-serif': 'Arial', 'font.size': 10})

    print("Building high-resolution IEEE research paper figures...")

    # 1. Billing Amount Distribution by Legitimacy
    df_raw = pd.read_excel(RAW_DATA_PATH)
    fig, ax = plt.subplots(figsize=(7, 4))
    sns.histplot(
        data=df_raw, x="ClaimAmount", hue="ClaimLegitimacy",
        bins=35, kde=True, element="step",
        palette={"Legitimate": "#1f77b4", "Fraud": "#d62728"},
        ax=ax, alpha=0.6
    )
    ax.set_title("Empirical Distribution of Billed Claim Amounts (N=4,500)", fontsize=11, fontweight='bold')
    ax.set_xlabel("Claim Amount Billed (USD)", fontsize=10, fontweight='bold')
    ax.set_ylabel("Claim Count", fontsize=10, fontweight='bold')
    plt.tight_layout()
    plt.savefig(PAPER_FIGURES_DIR / "billing_amount_distribution.png", dpi=300)
    plt.close()

    # 2. Multi-Model Combined ROC Curves
    X_test = np.load(PROCESSED_DATA_DIR / 'X_test.npy')
    y_test = np.load(PROCESSED_DATA_DIR / 'y_test.npy')
    models = ['LogisticRegression', 'RandomForest', 'XGBoost', 'SVM', 'GradientBoosting']

    fig, ax = plt.subplots(figsize=(6.5, 5))
    from sklearn.metrics import roc_curve, auc, precision_recall_curve, average_precision_score

    colors = ['#1f77b4', '#2ca02c', '#d62728', '#9467bd', '#ff7f0e']
    for idx, name in enumerate(models):
        m = joblib.load(MODELS_DIR / f"{name}.joblib")
        if hasattr(m, 'predict_proba'):
            probs = m.predict_proba(X_test)[:, 1]
        else:
            from scipy.special import expit
            probs = expit(m.decision_function(X_test))
        fpr, tpr, _ = roc_curve(y_test, probs)
        roc_auc = auc(fpr, tpr)
        ax.plot(fpr, tpr, color=colors[idx], label=f"{name} (AUC = {roc_auc:.4f})", linewidth=1.8)

    ax.plot([0, 1], [0, 1], 'k--', alpha=0.5, label="Chance")
    ax.set_xlim([-0.01, 1.0])
    ax.set_ylim([0.0, 1.05])
    ax.set_xlabel("False Positive Rate (1 - Specificity)", fontsize=10, fontweight='bold')
    ax.set_ylabel("True Positive Rate (Recall)", fontsize=10, fontweight='bold')
    ax.set_title("Test Set ROC Curves Across 5 Classical Classifiers", fontsize=11, fontweight='bold')
    ax.legend(loc="lower right", fontsize=8.5, frameon=True)
    plt.tight_layout()
    plt.savefig(PAPER_FIGURES_DIR / "multi_model_roc.png", dpi=300)
    plt.close()

    # 3. Multi-Model Combined Precision-Recall Curves
    fig, ax = plt.subplots(figsize=(6.5, 5))
    for idx, name in enumerate(models):
        m = joblib.load(MODELS_DIR / f"{name}.joblib")
        if hasattr(m, 'predict_proba'):
            probs = m.predict_proba(X_test)[:, 1]
        else:
            from scipy.special import expit
            probs = expit(m.decision_function(X_test))
        p, r, _ = precision_recall_curve(y_test, probs)
        ap = average_precision_score(y_test, probs)
        ax.plot(r, p, color=colors[idx], label=f"{name} (AP = {ap:.4f})", linewidth=1.8)

    ax.axhline(y_test.mean(), color='navy', linestyle='--', alpha=0.5, label=f"Prevalence ({y_test.mean():.3f})")
    ax.set_xlim([0.0, 1.05])
    ax.set_ylim([0.5, 1.05])
    ax.set_xlabel("Recall (Sensitivity)", fontsize=10, fontweight='bold')
    ax.set_ylabel("Precision (Positive Predictive Value)", fontsize=10, fontweight='bold')
    ax.set_title("Precision-Recall (PR) Curves Under 6% Class Imbalance", fontsize=11, fontweight='bold')
    ax.legend(loc="lower left", fontsize=8.5, frameon=True)
    plt.tight_layout()
    plt.savefig(PAPER_FIGURES_DIR / "multi_model_pr.png", dpi=300)
    plt.close()

    # 4. System Architecture Diagram Generator
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.axis('off')
    
    # Draw boxes
    boxes = [
        ("Raw Insurance Claims\n(Health Insurance Claims.xlsx)\n4,500 claims, 19 fields", (0.05, 0.4), "#e0f2fe", "#0284c7"),
        ("Preprocessing & Leakage Guard\nDate Expansion, Scaler & OneHot\nExclude ClaimStatus (29 Features)", (0.30, 0.4), "#f0fdf4", "#16a34a"),
        ("Tier 1: ML & DL Screening\nLR, RF, XGBoost, SVM, HistGB\nMLP, ResidualMLP, CNN1D", (0.55, 0.4), "#fef3c7", "#d97706"),
        ("Tier 2: Agentic Decision Model\nOpenRouter LLM + XAI Engine\nSQLite Adjudication Audit", (0.80, 0.4), "#fae8ff", "#9333ea")
    ]

    for title, (x, y), face, edge in boxes:
        rect = plt.Rectangle((x, y-0.25), 0.18, 0.5, facecolor=face, edgecolor=edge, linewidth=2, transform=ax.transAxes, zorder=2)
        ax.add_patch(rect)
        ax.text(x + 0.09, y, title, ha='center', va='center', transform=ax.transAxes, fontsize=8, fontweight='bold', zorder=3)

    # Draw arrows
    for i in range(len(boxes) - 1):
        x1 = boxes[i][1][0] + 0.18
        x2 = boxes[i+1][1][0]
        y = 0.4
        ax.annotate('', xy=(x2, y), xytext=(x1, y),
                    arrowprops=dict(facecolor='#475569', edgecolor='#475569', width=1.5, headwidth=6),
                    transform=ax.transAxes)

    ax.set_title("Two-Tiered Hybrid Healthcare Claims Fraud Detection & Adjudication Architecture", fontsize=12, fontweight='bold')
    plt.tight_layout()
    plt.savefig(PAPER_FIGURES_DIR / "system_architecture.png", dpi=300)
    plt.close()

    print("All IEEE paper figures successfully generated in paper/figures/")

if __name__ == "__main__":
    build_paper_figures()
