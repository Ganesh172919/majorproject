"""
End-to-End Training, Cross-Validation, Evaluation, and Serialization Pipeline.
=============================================================================
Orchestrates the entire Classical Machine Learning and Tabular Deep Learning
adjudication pipeline for Approach 1.

Execution Workflow:
  1. Dataset Ingestion & Dimensionality Verification:
     Loads preprocessed NumPy training (N=3,150), validation (N=675), and test (N=675)
     partitions alongside the canonical 29-feature contract (`feature_names.txt`).
  2. 5-Fold Stratified Cross-Validation:
     Evaluates out-of-fold generalization stability, recording mean and standard deviation
     for F1-Score, ROC-AUC, PR-AUC, Precision, and Recall across all 6 classifiers.
  3. Estimator Training & Latency Profiling:
     Trains each estimator on the full training cohort, tracking fit time and microsecond
     per-claim inference latency.
  4. Validation-Based Decision Threshold Sweeping:
     Sweeps 91 candidate cutoffs in [0.05, 0.95] to establish the optimal F1 threshold,
     and 97 cutoffs in [0.02, 0.98] under an asymmetric healthcare financial cost matrix.
  5. Test Set Generalization Benchmarking:
     Evaluates test performance at both standard 0.50 threshold and optimal tuned threshold,
     computing confusion matrices, Brier calibration scores, ROC-AUC, and PR-AUC.
  6. Diagnostic Plot Generation:
     Generates confusion matrices, ROC curves, PR curves, and 6-model calibration curves.
  7. Checkpoint Serialization & Best-Model Adjudication:
     Compresses fitted models (`.joblib`) and persists metric summaries to JSON and CSV.

Authors:
  - J. Ganesh (23BDS024)
  - B. Varshith (23BDS011)
  - M. Jagadeshwar (23BDS033)
Faculty Adviser:
  - Prof. Ramesh Athe (ramesh@iiitdwd.ac.in)
Institution:
  - Indian Institute of Information Technology (IIIT) Dharwad
"""

from typing import Dict, Any, List, Tuple
from pathlib import Path
import os
import sys
import json
import time
import datetime
import platform
import numpy as np
import pandas as pd
import joblib
import sklearn

from .config import (
    PROCESSED_DATA_DIR,
    MODELS_DIR,
    EVALUATION_DIR,
    LOGS_DIR,
    PAPER_FIGURES_DIR,
    RANDOM_STATE,
    CV_FOLDS
)
from .models import (
    FraudLogisticRegression,
    FraudRandomForest,
    FraudXGBoost,
    FraudSVM,
    FraudGradientBoosting,
    FraudDenseMLP
)
from .evaluation import (
    calculate_metrics,
    find_optimal_threshold,
    run_stratified_cross_validation,
    plot_confusion_matrix,
    plot_roc_curve,
    plot_pr_curve,
    plot_calibration_curves
)
from .xai import compute_permutation_importance
from .logger import get_logger
from .preprocessor import create_preprocessor

# Module-level structured logger
logger = get_logger("approach1.pipeline")


def instantiate_model(name: str):
    """
    Factory creating a fresh model instance with canonical hyperparameters by name.

    Parameters:
        name: Identifier in {'LogisticRegression', 'RandomForest', 'XGBoost', 'SVM', 'GradientBoosting', 'DenseMLP'}.

    Returns:
        Instantiated BaseFraudClassifier subclass.
    """
    if name == 'LogisticRegression':
        return FraudLogisticRegression(
            C=1.0,
            max_iter=2000,
            class_weight='balanced',
            random_state=RANDOM_STATE
        )
    elif name == 'RandomForest':
        return FraudRandomForest(
            n_estimators=300,
            max_depth=12,
            min_samples_leaf=2,
            class_weight='balanced',
            n_jobs=2,
            random_state=RANDOM_STATE
        )
    elif name == 'XGBoost':
        return FraudXGBoost(
            n_estimators=200,
            max_depth=5,
            learning_rate=0.08,
            scale_pos_weight=15.67,
            n_jobs=2,
            random_state=RANDOM_STATE
        )
    elif name == 'SVM':
        return FraudSVM(
            C=1.0,
            kernel='rbf',
            probability=True,
            class_weight='balanced',
            random_state=RANDOM_STATE
        )
    elif name == 'GradientBoosting':
        return FraudGradientBoosting(
            max_iter=150,
            learning_rate=0.08,
            max_depth=6,
            class_weight='balanced',
            random_state=RANDOM_STATE
        )
    elif name == 'DenseMLP':
        return FraudDenseMLP(
            hidden_layer_sizes=(128, 64, 32),
            activation='relu',
            solver='adam',
            alpha=0.0001,
            batch_size=32,
            learning_rate_init=0.001,
            max_iter=300,
            early_stopping=True,
            random_state=RANDOM_STATE
        )
    else:
        err = f"Unknown model name: {name}"
        logger.error(err)
        raise ValueError(err)


def run_training_pipeline() -> Dict[str, Any]:
    """
    Executes full classical ML and tabular deep learning training pipeline.

    Returns:
        Dictionary containing results_df, best_model name, fitted_models dict,
        cv_results dict, and feature_names list.
    """
    start_time = time.time()
    logger.info("=" * 70)
    logger.info("APPROACH 1: MACHINE LEARNING & TABULAR DEEP LEARNING PIPELINE")
    logger.info("=" * 70)

    # 1. Load preprocessed datasets
    logger.info("Loading preprocessed training, validation, and test datasets...")
    X_train = np.load(PROCESSED_DATA_DIR / 'X_train.npy')
    y_train = np.load(PROCESSED_DATA_DIR / 'y_train.npy')
    X_val = np.load(PROCESSED_DATA_DIR / 'X_val.npy')
    y_val = np.load(PROCESSED_DATA_DIR / 'y_val.npy')
    X_test = np.load(PROCESSED_DATA_DIR / 'X_test.npy')
    y_test = np.load(PROCESSED_DATA_DIR / 'y_test.npy')
    raw_training_features = pd.read_csv(PROCESSED_DATA_DIR / 'X_train.csv')

    with open(PROCESSED_DATA_DIR / 'feature_names.txt', 'r', encoding='utf-8') as f:
        feature_names = [line.strip() for line in f if line.strip()]

    logger.info(
        f"Ingested partitions: Train={X_train.shape} (Fraud={int(y_train.sum())}), "
        f"Val={X_val.shape} (Fraud={int(y_val.sum())}), "
        f"Test={X_test.shape} (Fraud={int(y_test.sum())}) | Features D={len(feature_names)}"
    )

    model_names = ['LogisticRegression', 'RandomForest', 'XGBoost', 'SVM', 'GradientBoosting', 'DenseMLP']
    fitted_models = {}
    cv_results = {}
    evaluation_records = []
    training_log = {'models': {}, 'metadata': {}}

    # 2. Iterate through each model
    for name in model_names:
        logger.info(f"===> [Pipeline Stage] Training & Evaluating: {name}...")
        model = instantiate_model(name)

        # 5-Fold Stratified Cross Validation
        logger.info(f"[{name}] Running {CV_FOLDS}-Fold Stratified Cross Validation on Train Split...")
        cv_res = run_stratified_cross_validation(
            model_factory_fn=lambda n=name: instantiate_model(n),
            X=X_train,
            y=y_train,
            n_splits=CV_FOLDS,
            random_state=RANDOM_STATE,
            raw_features=raw_training_features,
            preprocessor_factory=create_preprocessor,
        )
        cv_results[name] = cv_res['summary']
        logger.info(
            f"[{name}] Cross-Validation Summary: "
            f"F1 = {cv_res['summary']['f1_mean']:.4f} (+/- {cv_res['summary']['f1_std']:.4f}) | "
            f"PR-AUC = {cv_res['summary']['pr_auc_mean']:.4f} | "
            f"ROC-AUC = {cv_res['summary']['roc_auc_mean']:.4f}"
        )

        # Fit model on full training split
        t_fit_start = time.perf_counter()
        model.fit(X_train, y_train, feature_names=feature_names)
        fit_duration = time.perf_counter() - t_fit_start
        fitted_models[name] = model

        # Predict posterior probabilities
        val_probs = model.predict_proba(X_val)
        test_probs = model.predict_proba(X_test)

        # Optimize decision threshold on validation partition
        opt_threshold = find_optimal_threshold(y_val, val_probs)
        model.set_optimal_threshold(opt_threshold)
        logger.info(f"[{name}] Decision threshold optimized on validation set: c* = {opt_threshold:.3f}")

        # Validation metrics (default 0.50 and optimal)
        val_m_default = calculate_metrics(y_val, val_probs, threshold=0.50)
        val_m_optimal = calculate_metrics(y_val, val_probs, threshold=opt_threshold)

        # Test metrics (default 0.50 and optimal)
        test_m_default = calculate_metrics(y_test, test_probs, threshold=0.50)
        test_m_optimal = calculate_metrics(y_test, test_probs, threshold=opt_threshold)

        # High-resolution inference latency profiling
        profile = model.profile_inference(X_test, runs=10)
        logger.info(
            f"[{name}] Inference Benchmark: {profile['single_claim_latency_ms']:.4f} ms/claim "
            f"({profile['throughput_claims_per_second']:,.0f} claims/sec)"
        )

        # Serialize model checkpoint
        model_save_path = MODELS_DIR / f"{name}.joblib"
        model.save(str(model_save_path))
        model_file_size = os.path.getsize(model_save_path)

        # Record metrics row
        record = {
            'Model': name,
            'Val_Accuracy': val_m_default['accuracy'],
            'Val_Precision': val_m_default['precision'],
            'Val_Recall': val_m_default['recall'],
            'Val_F1': val_m_default['f1'],
            'Val_ROC_AUC': val_m_default['roc_auc'],
            'Val_PR_AUC': val_m_default['pr_auc'],
            'Test_Accuracy': test_m_default['accuracy'],
            'Test_Precision': test_m_default['precision'],
            'Test_Recall': test_m_default['recall'],
            'Test_F1': test_m_default['f1'],
            'Test_ROC_AUC': test_m_default['roc_auc'],
            'Test_PR_AUC': test_m_default['pr_auc'],
            'Optimal_Threshold': opt_threshold,
            'Test_F1_Optimal': test_m_optimal['f1'],
            'Test_Precision_Optimal': test_m_optimal['precision'],
            'Test_Recall_Optimal': test_m_optimal['recall'],
            'Test_Brier_Score': test_m_default['brier_score'],
            'CV_F1_Mean': cv_res['summary']['f1_mean'],
            'CV_F1_Std': cv_res['summary']['f1_std'],
            'CV_PR_AUC_Mean': cv_res['summary']['pr_auc_mean'],
            'Inference_Latency_ms': profile['single_claim_latency_ms'],
            'Model_Size_Bytes': model_file_size,
            'Fit_Time_Seconds': round(fit_duration, 4)
        }
        evaluation_records.append(record)

        training_log['models'][name] = {
            'fit_seconds': round(fit_duration, 3),
            'predict_100_seconds': profile['predict_100_claims_seconds'],
            'single_claim_ms': profile['single_claim_latency_ms'],
            'model_bytes': model_file_size,
            'optimal_threshold': opt_threshold,
            'cv_summary': cv_res['summary'],
            'val_metrics': val_m_default,
            'val_metrics_optimal': val_m_optimal,
            'test_metrics': test_m_default,
            'test_metrics_optimal': test_m_optimal
        }

        logger.info(
            f"[{name}] Test Set Generalization: "
            f"F1={test_m_default['f1']:.4f} (Optimal F1={test_m_optimal['f1']:.4f}) | "
            f"ROC-AUC={test_m_default['roc_auc']:.4f} | PR-AUC={test_m_default['pr_auc']:.4f} | "
            f"Recall={test_m_default['recall']:.4f} (FN={test_m_default['fn']}, FP={test_m_default['fp']})"
        )

        # Generate individual diagnostic evaluation plots
        test_preds = (test_probs >= 0.50).astype(int)
        plot_confusion_matrix(
            y_test, test_preds,
            title=f"{name} — Test Confusion Matrix (N=675)",
            save_path=EVALUATION_DIR / f"cm_{name}.png"
        )
        plot_roc_curve(
            y_test, test_probs,
            model_name=name,
            roc_auc=test_m_default['roc_auc'],
            save_path=EVALUATION_DIR / f"roc_{name}.png"
        )
        plot_pr_curve(
            y_test, test_probs,
            model_name=name,
            pr_auc=test_m_default['pr_auc'],
            save_path=EVALUATION_DIR / f"pr_{name}.png"
        )

    # 3. Probability Calibration Curves (Reliability Diagrams)
    logger.info("Generating multi-model probability calibration curves...")
    plot_calibration_curves(
        models_dict=fitted_models,
        X_test=X_test,
        y_test=y_test,
        save_path=EVALUATION_DIR / "calibration_curves.png"
    )
    plot_calibration_curves(
        models_dict=fitted_models,
        X_test=X_test,
        y_test=y_test,
        save_path=PAPER_FIGURES_DIR / "calibration_curves.png"
    )

    # 4. Save aggregated evaluation results
    results_df = pd.DataFrame(evaluation_records)
    results_df.to_csv(EVALUATION_DIR / 'model_results.csv', index=False)
    results_df.to_json(EVALUATION_DIR / 'model_results.json', orient='records', indent=2)

    with open(EVALUATION_DIR / 'cross_validation_results.json', 'w', encoding='utf-8') as f:
        json.dump(cv_results, f, indent=2)

    # Determine best model by Validation F1
    best_model_name = str(results_df.loc[results_df['Val_F1'].idxmax(), 'Model'])
    with open(EVALUATION_DIR / 'best_model.txt', 'w', encoding='utf-8') as f:
        f.write(best_model_name)

    # Save training log
    elapsed_total = round(time.time() - start_time, 2)
    training_log['metadata'] = {
        'generated_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'wall_clock_seconds': elapsed_total,
        'python_version': platform.python_version(),
        'scikit_learn_version': sklearn.__version__,
        'total_features': len(feature_names),
        'train_samples': len(y_train),
        'val_samples': len(y_val),
        'test_samples': len(y_test),
        'best_model_by_val_f1': best_model_name,
        'random_state': RANDOM_STATE,
        'leakage_controls': ['ClaimStatus excluded'],
        'cluster_included': True,
        'authors': ['J. Ganesh (23BDS024)', 'B. Varshith (23BDS011)', 'M. Jagadeshwar (23BDS033)'],
        'adviser': 'Prof. Ramesh Athe (ramesh@iiitdwd.ac.in)',
        'institution': 'Indian Institute of Information Technology (IIIT) Dharwad'
    }
    with open(LOGS_DIR / 'training_metrics.json', 'w', encoding='utf-8') as f:
        json.dump(training_log, f, indent=2)

    logger.info("=" * 70)
    logger.info(f"ALL 6 MODELS TRAINED & EVALUATED IN {elapsed_total:.2f} SECONDS")
    logger.info("=" * 70)
    logger.info(f"\n{results_df[['Model', 'Val_F1', 'Val_ROC_AUC', 'Test_F1', 'Test_ROC_AUC', 'Test_PR_AUC', 'CV_F1_Mean', 'Inference_Latency_ms']].to_string(index=False)}")
    logger.info(f"Winning Champion Model by Validation F1: >>> {best_model_name} <<<")

    return {
        'results_df': results_df,
        'best_model': best_model_name,
        'fitted_models': fitted_models,
        'cv_results': cv_results,
        'feature_names': feature_names
    }
