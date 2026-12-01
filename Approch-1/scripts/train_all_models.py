"""Canonical six-model training entrypoint and artifact-derived comparison.

No training happens at import time. Paths are relative to this file, so the same
command works from the repository root, the scripts folder, or a notebook.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import sys
for variable in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[variable] = "2"
import pandas as pd
import numpy as np
from threadpoolctl import threadpool_limits
threadpool_limits(limits=2)

APPROACH_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APPROACH_ROOT))
from src.config import EVALUATION_DIR
from src.pipeline import run_training_pipeline, instantiate_model
from src.config import MODELS_DIR, PROCESSED_DATA_DIR


def refresh_latency_profiles() -> None:
    """Measure actual single-claim latency separately from amortized batch cost."""
    data = pd.read_csv(EVALUATION_DIR / 'model_results.csv')
    features = np.load(PROCESSED_DATA_DIR / 'X_test.npy')
    profiles = {}
    for index, row in data.iterrows():
        model = instantiate_model(row['Model']).load(str(MODELS_DIR / f"{row['Model']}.joblib"))
        profiles[row['Model']] = profile = model.profile_inference(features, runs=10)
        data.loc[index, 'Inference_Latency_ms'] = profile['single_claim_latency_ms']
        data.loc[index, 'Inference_P95_ms'] = profile['single_claim_p95_ms']
        data.loc[index, 'Batch_Amortized_Latency_ms'] = profile['batch_amortized_claim_latency_ms']
        data.loc[index, 'Batch_Throughput_Claims_s'] = profile['throughput_claims_per_second']
    data.to_csv(EVALUATION_DIR / 'model_results.csv', index=False)
    data.to_json(EVALUATION_DIR / 'model_results.json', orient='records', indent=2)
    (EVALUATION_DIR / 'latency_profile.json').write_text(json.dumps({
        'method': '10 warmed single-claim calls, 10 test-batch calls, 10 batches of100; local CPU',
        'profiles': profiles}, indent=2), encoding='utf-8')
    build_cross_approach_benchmarks(data)


def build_cross_approach_benchmarks(results_df: pd.DataFrame | None = None) -> dict:
    """Read measured artifacts; never replace missing benchmark values with constants."""
    if results_df is None:
        results_df = pd.read_csv(EVALUATION_DIR / 'model_results.csv')
    dl = []
    for name in ('mlp', 'residualmlp', 'cnn1d', 'tabtransformer', 'autoencoder'):
        path = APPROACH_ROOT.parent / 'Approch-2-DL' / 'results' / f'{name}_metrics.json'
        if not path.exists():
            continue
        saved = json.loads(path.read_text(encoding='utf-8'))
        metrics = saved.get('metrics', {}).get('test', saved.get('test_metrics', {}))
        field_names = {'accuracy': 'Accuracy', 'precision': 'Precision', 'recall': 'Recall',
                       'f1': 'F1', 'roc_auc': 'ROC_AUC', 'pr_auc': 'PR_AUC'}
        dl.append({'Model': saved.get('model', name), **{f'Test_{field_names.get(k, k)}': v for k, v in metrics.items() if isinstance(v, (int, float))},
                   'Source': str(path.relative_to(APPROACH_ROOT.parent)),
                   'provenance': 'saved checkpoint evaluation; see fresh cross_paradigm_validation.json'})
    measured_path = EVALUATION_DIR / 'cross_paradigm_validation.json'
    measured = json.loads(measured_path.read_text(encoding='utf-8')) if measured_path.exists() else {}
    ablation_path = APPROACH_ROOT.parent / 'submission' / 'results' / 'metrics.csv'
    ablations = pd.read_csv(ablation_path) if ablation_path.exists() else pd.DataFrame()
    intake_rows = json.loads(ablations[(ablations.scenario == 'intake') & (ablations.split == 'test') &
                                      (ablations.policy == 'default')].to_json(orient='records')) if not ablations.empty else []
    result = {'classical_ml': results_df.to_dict(orient='records'), 'deep_learning_baseline': dl,
              'measured_validation': {name: {k: v for k, v in cohort.items() if k != 'records'}
                                      for name, cohort in measured.get('cohorts', {}).items()},
              'intake_ablation_without_cluster': intake_rows,
              'agentic_decision_model': {'source': 'cross_paradigm_validation.json',
                                         'execution': 'Deterministic local tools and decision rules',
                                         'live_llm_accuracy': 'Not measured; provider contract validation is separate'},
              'agentic_ai': {'implementation': 'deterministic tool orchestration', 'benchmark_source': 'cross_paradigm_validation.json'},
              'decision_model': {'implementation': 'policy triage / optional external provider',
                                 'live_llm_benchmark': 'not measured in batch; provider validation is separate'},
              'limitations': ['No prospective clinical validation', 'Balanced demo set is not population prevalence',
                              'Cluster baseline is an experimental artifact; consult intake and temporal ablations']}
    (EVALUATION_DIR / 'benchmark_comparison.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh-comparison-only', action='store_true')
    parser.add_argument('--refresh-latency', action='store_true')
    args = parser.parse_args()
    if args.refresh_latency:
        refresh_latency_profiles()
    elif args.refresh_comparison_only:
        build_cross_approach_benchmarks()
    else:
        result = run_training_pipeline()
        build_cross_approach_benchmarks(result['results_df'])

if __name__ == '__main__':
    main()
