"""Generate comparison plots from canonical saved metrics, without import side effects."""
from __future__ import annotations
from pathlib import Path
import sys
APPROACH_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APPROACH_ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from src.config import EVALUATION_DIR


def generate_comparison_plots() -> None:
    data = pd.read_csv(EVALUATION_DIR / 'model_results.csv')
    for metric, title, filename in [('F1', 'F1 score', 'model_comparison_f1.png'),
                                     ('ROC_AUC', 'ROC-AUC', 'model_comparison_roc.png'),
                                     ('PR_AUC', 'Average precision', 'model_comparison_prauc.png')]:
        fig, ax = plt.subplots(figsize=(10, 5))
        x = np.arange(len(data))
        ax.bar(x - .18, data[f'Val_{metric}'], .36, label='Validation', color='#537f78')
        ax.bar(x + .18, data[f'Test_{metric}'], .36, label='Held-out test', color='#436989')
        ax.set_xticks(x, data.Model, rotation=20, ha='right')
        ax.set_ylim(0, 1.05)
        ax.set_ylabel(title)
        ax.set_title(f'Six canonical models / fixed 0.50 threshold / {title}')
        ax.legend()
        ax.grid(axis='y', alpha=.15)
        fig.tight_layout()
        fig.savefig(EVALUATION_DIR / filename, dpi=220)
        plt.close(fig)
    print('PASS: three metric comparison PNGs written from saved canonical results')

if __name__ == '__main__':
    generate_comparison_plots()
