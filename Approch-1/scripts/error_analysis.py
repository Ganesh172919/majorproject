"""Compute genuine fixed-threshold error counts on the untouched test partition."""
from __future__ import annotations
from pathlib import Path
import json
import sys
APPROACH_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APPROACH_ROOT))
import joblib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.config import EVALUATION_DIR, MODELS_DIR, PROCESSED_DATA_DIR, PROJECT_ROOT
from src.evaluation import calculate_metrics


def run_error_analysis() -> dict:
    features = np.load(PROCESSED_DATA_DIR / 'X_test.npy')
    labels = np.load(PROCESSED_DATA_DIR / 'y_test.npy')
    results = {}
    lines = ['# Held-out error analysis', '',
             f'{len(labels)} test claims, {int(labels.sum())} fraud; fixed score threshold 0.50.',
             'No threshold or model was selected using these test labels.', '',
             '| Model | TN | FP | FN | TP | F1 |', '|---|---:|---:|---:|---:|---:|']
    for name in ('LogisticRegression', 'RandomForest', 'XGBoost', 'SVM', 'GradientBoosting', 'DenseMLP'):
        model = joblib.load(MODELS_DIR / f'{name}.joblib')
        scores = np.asarray(model.predict_proba(features))
        scores = scores[:, 1] if scores.ndim == 2 else scores
        metrics = calculate_metrics(labels, scores)
        results[name] = metrics
        lines.append(f"| {name} | {metrics['tn']} | {metrics['fp']} | {metrics['fn']} | {metrics['tp']} | {metrics['f1']:.6f} |")
    lines += ['', 'Interpretation: strong baseline performance may reflect the engineered Cluster feature.',
              'Use the cluster-free, no-amount and chronological ablations to assess this limitation.',
              'False positives create review workload; false negatives leave potentially fraudulent claims unreviewed.',
              'This workbook does not establish external hospital performance or clinical necessity.']
    md_out = PROJECT_ROOT / 'documentation' / 'modules' / 'Approch-1' / 'evaluation' / 'result_analysis.md'
    md_out.parent.mkdir(parents=True, exist_ok=True)
    md_out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (EVALUATION_DIR / 'result_analysis.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(results))
    ax.bar(x - .18, [r['fp'] for r in results.values()], .36, label='False positive', color='#b47866')
    ax.bar(x + .18, [r['fn'] for r in results.values()], .36, label='False negative', color='#527988')
    ax.set_xticks(x, list(results), rotation=20, ha='right')
    ax.set_ylabel('Number of claims')
    ax.set_title('Held-out errors / 675 claims / 40 fraud / threshold 0.50')
    ax.legend()
    fig.tight_layout()
    fig.savefig(EVALUATION_DIR / 'error_analysis_fp_fn.png', dpi=220)
    plt.close(fig)
    print(json.dumps(results, indent=2))
    return results

if __name__ == '__main__':
    run_error_analysis()
