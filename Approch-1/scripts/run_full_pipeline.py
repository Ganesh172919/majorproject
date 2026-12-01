"""Reproduce training, measured evaluation, ledger, notebooks and paper in place.

Default runs all six Approach-1 models and all five Approach-2 checkpoints, using
training data only. Use --skip-training to validate packaged artifacts quickly.
Cloud provider checks are separate and batch evaluation uses deterministic rules.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import subprocess
import sys
import time

APPROACH_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = APPROACH_ROOT.parent
sys.path.insert(0, str(APPROACH_ROOT))
sys.path.insert(0, str(APPROACH_ROOT / 'scripts'))


def run_all(skip_training: bool = False) -> None:
    started = time.perf_counter()
    def run(script: Path, *arguments: str) -> None:
        print(f'RUN {script.relative_to(PROJECT_ROOT)} {" ".join(arguments)}', flush=True)
        subprocess.run([sys.executable, str(script), *arguments], cwd=PROJECT_ROOT, check=True)
    if not skip_training:
        from src.preprocessor import run_preprocessing_pipeline
        run_preprocessing_pipeline()
        run(APPROACH_ROOT / 'scripts' / 'train_all_models.py')
        dl = PROJECT_ROOT / 'Approch-2-DL' / 'scripts'
        run(dl / 'train_mlp.py')
        run(dl / 'evaluate_mlp.py')
        for name in ('ResidualMLP', 'CNN1D'):
            run(dl / 'train_supervised.py', '--model', name)
        for name in ('TabTransformer', 'Autoencoder'):
            run(dl / 'train_advanced.py', '--model', name)
    run(APPROACH_ROOT / 'scripts' / 'comparison_plots.py')
    run(APPROACH_ROOT / 'scripts' / 'error_analysis.py')
    run(APPROACH_ROOT / 'scripts' / 'train_all_models.py', '--refresh-comparison-only')
    run(APPROACH_ROOT / 'scripts' / 'create_notebooks.py')
    run(APPROACH_ROOT / 'scripts' / 'verify_notebooks.py')
    run(APPROACH_ROOT / 'scripts' / 'cross_paradigm_validation.py')
    run(APPROACH_ROOT / 'scripts' / 'seed_database.py')
    run(APPROACH_ROOT / 'scripts' / 'train_all_models.py', '--refresh-comparison-only')
    run(APPROACH_ROOT / 'scripts' / 'generate_paper_pdf.py')
    run(APPROACH_ROOT / 'scripts' / 'generate_technical_report_pdf.py')
    print(f'PASS: reproducibility run completed in {time.perf_counter()-started:.1f}s', flush=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-training', action='store_true')
    args = parser.parse_args()
    run_all(skip_training=args.skip_training)
