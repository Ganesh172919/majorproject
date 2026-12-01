"""
Base Fraud Classifier Interface and Diagnostic Diagnostic Framework.
=====================================================================
Defines the unified Object-Oriented contract and diagnostic interface for all
healthcare claims fraud classifiers in Approach 1 (Classical ML & Tabular Neural Networks).

Mathematical Principles & Real-World Healthcare Context:
--------------------------------------------------------
In healthcare claims adjudication, models face severe class imbalance (pi_fraud ~= 6.0%)
and asymmetric real-world error costs. Evaluating models via raw accuracy yields a deceptive
metric: a trivial zero-rule classifier predicting all claims as legitimate achieves 94.0%
accuracy while suffering catastrophic financial loss ($10,000 per undetected fraudulent claim).

1. Cost-Sensitive Adjudication Matrix:
   The expected financial risk of decision threshold c is given by:
       Cost(c) = C_FP * FP(c) + C_FN * FN(c)
   where:
       C_FN = $10,000 : Direct financial loss incurred by an undetected fraudulent claim payout.
       C_FP = $150    : Administrative overhead cost of manual desktop audit by an investigator.
   The theoretical Bayes optimal decision cutoff under known posterior class probabilities is:
       c* = C_FP / (C_FP + C_FN) = 150 / (150 + 10,000) ~= 0.0148 (or 1.48% probability).

2. Decision Cutoff Optimization:
   Standard 0.50 probability thresholds severely under-detect fraud in imbalanced cohorts.
   This framework executes two distinct validation sweeps:
       a) F1-Score Maximization: c_F1* = argmax_{c in [0.05, 0.95]} F1(c; D_val)
       b) Cost Minimization:    c_Cost* = argmin_{c in [0.02, 0.98]} Cost(c; D_val, C_FP, C_FN)

3. Probability Calibration and Brier Score:
   Calibrated posterior probabilities P(Y=1|X=x) are evaluated via the mean squared Brier score:
       BS = (1/N) * sum_{i=1}^N (p_i - y_i)^2
   Lower Brier scores indicate superior probabilistic reliability for downstream SIU triage.

4. Multi-Tier Risk Adjudication Hierarchy:
   Continuous risk scores are partitioned into operational workflows:
       - Low Risk      [0.00, 0.20): Fast-Track Straight-Through Electronic Clearance.
       - Moderate Risk [0.20, 0.50): Routine Utilization Review & Automated Rules Check.
       - High Risk     [0.50, 0.80): Prior-Authorization Hold & Medical Necessity Audit.
       - Critical Risk [0.80, 1.00): Immediate Payment Freeze & Escalation to Special Investigations Unit (SIU).

5. Mathematical Theory of Class Imbalance & Loss Function Weighting (w = 15.67):
   In the empirical training cohort of N = 3,150 claims, there are N_neg = 2,961 legitimate
   claims (94.0%) and N_pos = 189 fraudulent claims (6.0%). Under standard unweighted loss
   formulations, gradient descent and impurity splits are overwhelmingly dominated by the 94%
   majority class, leading to high accuracy (~94%) but unacceptable false-negative rates on fraud.
   
   To establish gradient and loss parity between classes, an inverse class frequency weight is applied:
       w = N_neg / N_pos = 2,961 / 189 ~= 15.6667 ~= 15.67
   
   In binary cross-entropy, the weighted loss objective is defined as:
       L_weighted(y, p) = - (1/N) * sum_{i=1}^N [ w * y_i * log(p_i) + (1 - y_i) * log(1 - p_i) ]
   
   Under scikit-learn's balanced weighting scheme (class_weight='balanced'), per-class weights are:
       w_k = N / (K * N_k)   where K = 2 classes:
       w_1 (Fraud)      = 3,150 / (2 * 189)   ~= 8.3333
       w_0 (Legitimate) = 3,150 / (2 * 2,961) ~= 0.5319
   
   The relative penalty multiplier across classes is exactly:
       w_1 / w_0 = (N / (2 * N_pos)) / (N / (2 * N_neg)) = N_neg / N_pos = 2,961 / 189 ~= 15.67
   
   This unified weighting principle w = 15.67 is embedded across all Approach 1 classifiers:
     - Logistic Regression: Scales cross-entropy error on fraudulent claims by w_1 / w_0 = 15.67.
     - XGBoost: Directly scales gradient and Hessian for fraud instances via scale_pos_weight = 15.67.
     - HistGradientBoosting: Multiplies Bernoulli pseudo-residuals by sample weights (w_1 / w_0 = 15.67).
     - Random Forest: Computes weighted Gini impurity at every candidate split (w_1 / w_0 = 15.67).
     - Support Vector Machine: Sets asymmetric margin box constraints C_1 = 15.67 * C_0.
     - Tabular Deep Learning (DenseMLP): Benchmarked against PyTorch's pos_weight = 15.67 BCE loss.

Authors:
  - J. Ganesh (23BDS024)
  - B. Varshith (23BDS011)
  - M. Jagadeshwar (23BDS033)
Faculty Adviser:
  - Prof. Ramesh Athe (ramesh@iiitdwd.ac.in)
Institution:
  - Indian Institute of Information Technology (IIIT) Dharwad
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Tuple
import time
import os
import joblib
import numpy as np
from sklearn.metrics import f1_score, precision_score, recall_score, brier_score_loss

from ..logger import get_logger

# Module-level structured logger
logger = get_logger("approach1.models.base")


class BaseFraudClassifier(ABC):
    """
    Abstract Base Class for Healthcare Insurance Claims Classifiers.

    Provides standardized interfaces for:
      - Estimator instantiation and hyperparameter binding.
      - Training with latency profiling and convergence auditing.
      - Calibrated probability inference.
      - Dual threshold optimization (F1-score maximization and cost-sensitive loss minimization).
      - Multi-tier Special Investigations Unit (SIU) operational triage.
      - Sub-millisecond latency profiling and throughput quantification.
      - Feature attribution extraction (linear coefficients, tree Gini gains, neural sensitivities).
      - Compressed disk serialization and deserialization.
    """

    def __init__(self, name: str, random_state: int = 42):
        """
        Initializes the base classifier container.

        Parameters:
            name: Human-readable model identifier (e.g., 'XGBoost', 'RandomForest').
            random_state: Pseudo-random seed ensuring deterministic reproducibility across runs.
        """
        self.name: str = name
        self.random_state: int = random_state
        self.estimator: Any = None
        self.optimal_threshold: float = 0.50
        self.cost_optimal_threshold: float = 0.50
        self.training_time_seconds: float = 0.0
        self.feature_names: List[str] = []
        self.is_fitted: bool = False

        # Internal model-specific logger
        self.logger = get_logger(f"approach1.models.{self.name.lower()}")
        self.logger.debug(f"Initialized {self.name} container with random_state={random_state}")

    @abstractmethod
    def build_estimator(self, **kwargs) -> Any:
        """
        Instantiates and binds the underlying statistical or algorithmic estimator
        (e.g., scikit-learn LogisticRegression, XGBClassifier, or MLPClassifier).

        Must be implemented by concrete subclasses.
        """
        pass

    def fit(self, X: np.ndarray, y: np.ndarray, feature_names: Optional[List[str]] = None) -> "BaseFraudClassifier":
        """
        Fits the underlying estimator on training data and records exact fitting latency.

        Parameters:
            X: Standardized feature matrix of shape (n_samples, n_features).
            y: Binary ground-truth target vector of shape (n_samples,) where 1=Fraud, 0=Legitimate.
            feature_names: Optional list of column names for interpretability extraction.

        Returns:
            Self (fitted instance) following scikit-learn fluent conventions.
        """
        if self.estimator is None:
            self.logger.debug(f"Estimator was None; building default estimator for {self.name}")
            self.build_estimator()

        if feature_names:
            self.feature_names = list(feature_names)

        n_samples, n_features = X.shape
        n_pos = int(np.sum(y == 1))
        n_neg = int(np.sum(y == 0))
        fraud_ratio = (n_pos / n_samples) * 100.0 if n_samples > 0 else 0.0

        self.logger.info(
            f"Fitting {self.name} on N={n_samples} claims (D={n_features} features) | "
            f"Class balance: {n_pos} Fraud ({fraud_ratio:.2f}%), {n_neg} Legitimate"
        )

        # High-resolution wall-clock timer
        t0 = time.perf_counter()
        self.estimator.fit(X, y)
        elapsed = time.perf_counter() - t0

        self.training_time_seconds = elapsed
        self.is_fitted = True

        self.logger.info(
            f"Successfully fitted {self.name} in {elapsed:.4f} seconds "
            f"({(n_samples / elapsed):.1f} samples/sec training throughput)"
        )
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """
        Computes calibrated posterior probabilities for the positive fraud class P(Y=1|X=x).

        Handles estimators with native predict_proba (tree ensembles, logistic regression, neural nets)
        as well as estimators utilizing continuous decision boundaries (SVM with Platt sigmoid scaling).

        Parameters:
            X: Feature matrix of shape (n_samples, n_features).

        Returns:
            1D numpy array of probabilities P(Fraud|x) in range [0.0, 1.0].
        """
        if not self.is_fitted and not hasattr(self.estimator, "classes_"):
            self.logger.warning(f"Predicting with {self.name} before explicit fit() call.")

        # Case A: Estimator provides native multi-class probability outputs
        if hasattr(self.estimator, "predict_proba"):
            probs = self.estimator.predict_proba(X)
            # If shape is (N, 2), return the second column corresponding to positive class (1=Fraud)
            return probs[:, 1] if probs.ndim == 2 else probs

        # Case B: Estimator provides continuous signed distance to decision margin (e.g. SVM)
        elif hasattr(self.estimator, "decision_function"):
            from scipy.special import expit
            margins = self.estimator.decision_function(X)
            # Apply standard sigmoid logistic transformation: sigma(z) = 1 / (1 + exp(-z))
            return expit(margins)

        else:
            err_msg = f"Estimator {self.name} does not implement predict_proba or decision_function."
            self.logger.error(err_msg)
            raise NotImplementedError(err_msg)

    def predict(self, X: np.ndarray, threshold: Optional[float] = None) -> np.ndarray:
        """
        Predicts binary fraud legitimacy class (1=Fraud, 0=Legitimate) based on a decision threshold.

        Decision Rule:
            hat{y} = 1  if P(Y=1|x) >= c
            hat{y} = 0  if P(Y=1|x) <  c

        Parameters:
            X: Feature matrix of shape (n_samples, n_features).
            threshold: Optional custom cutoff c in range (0, 1). If None, defaults to self.optimal_threshold.

        Returns:
            1D integer array of binary predictions in {0, 1}.
        """
        cutoff = threshold if threshold is not None else self.optimal_threshold

        # If threshold is standard 0.50 and estimator has native predict, use it for optimal speed
        if cutoff == 0.50 and hasattr(self.estimator, "predict") and not hasattr(self, "_force_threshold"):
            return self.estimator.predict(X)

        probs = self.predict_proba(X)
        return (probs >= cutoff).astype(int)

    def predict_with_tier(self, X: np.ndarray, threshold: Optional[float] = None) -> List[Dict[str, Any]]:
        """
        Translates raw statistical probabilities into actionable clinical and SIU risk tiers.

        Operational Adjudication Protocols:
          - Low Risk      [0.00 - 0.20): FAST_TRACK_CLEARANCE
            Straight-through payment processing with zero human intervention required.
          - Moderate Risk [0.20 - 0.50): ROUTINE_UTILIZATION_REVIEW
            Automated billing code cross-checks and historical claim frequency verification.
          - High Risk     [0.50 - 0.80): DOCUMENTATION_AUDIT_REQUIRED
            Prior authorization hold; mandatory review of itemized operative notes & chart records.
          - Critical Risk [0.80 - 1.00): SIU_PAYMENT_FREEZE
            Immediate fund disbursement freeze, flagged for Special Investigations Unit prosecution.

        Parameters:
            X: Feature matrix of shape (n_samples, n_features).
            threshold: Optional custom cutoff for binary flag.

        Returns:
            List of structured dictionaries containing probability, binary flag, risk tier, and action.
        """
        probs = self.predict_proba(X)
        cutoff = threshold if threshold is not None else self.optimal_threshold
        results = []

        for p in probs:
            p_val = float(p)
            if p_val < 0.20:
                tier = "Low"
                action = "FAST_TRACK_CLEARANCE"
            elif p_val < 0.50:
                tier = "Moderate"
                action = "ROUTINE_UTILIZATION_REVIEW"
            elif p_val < 0.80:
                tier = "High"
                action = "DOCUMENTATION_AUDIT_REQUIRED"
            else:
                tier = "Critical"
                action = "SIU_PAYMENT_FREEZE"

            results.append({
                "fraud_probability": round(p_val, 4),
                "is_fraud": int(p_val >= cutoff),
                "risk_tier": tier,
                "adjudication_recommendation": action
            })

        self.logger.debug(f"Categorized {len(results)} claims across SIU risk tiers using cutoff={cutoff:.3f}")
        return results

    def tune_threshold_for_f1(self, X_val: np.ndarray, y_val: np.ndarray) -> Tuple[float, float]:
        """
        Sweeps decision cutoffs across [0.05, 0.95] on validation data to identify
        the threshold that mathematically maximizes the minority-class F1-score.

        Mathematical Formulation:
            c_F1* = argmax_{c in C} [ 2 * Precision(c) * Recall(c) / (Precision(c) + Recall(c)) ]

        Parameters:
            X_val: Validation feature matrix of shape (n_val_samples, n_features).
            y_val: Validation ground truth binary targets.

        Returns:
            Tuple of (optimal_threshold, best_f1_score).
        """
        probs = self.predict_proba(X_val)
        thresholds = np.linspace(0.05, 0.95, 91)
        best_f1 = -1.0
        best_th = 0.50

        # Sweep candidate thresholds
        for th in thresholds:
            preds = (probs >= th).astype(int)
            score = f1_score(y_val, preds, zero_division=0)
            if score > best_f1:
                best_f1 = score
                best_th = th

        self.optimal_threshold = float(best_th)
        self.logger.info(
            f"[{self.name}] Optimal F1 threshold identified: c*={best_th:.3f} | Best Val F1: {best_f1:.4f}"
        )
        return float(best_th), float(best_f1)

    def set_optimal_threshold(self, threshold: float) -> None:
        """
        Sets the calibrated decision threshold for post-tuning inference.

        Parameters:
            threshold: Calibrated cutoff value in range [0.01, 0.99].
        """
        self.optimal_threshold = float(threshold)
        self.logger.debug(f"[{self.name}] Set optimal threshold to {self.optimal_threshold:.4f}")

    def tune_threshold_for_cost(
        self,
        X_val: np.ndarray,
        y_val: np.ndarray,
        cost_fp: float = 150.0,
        cost_fn: float = 10000.0
    ) -> Tuple[float, float]:
        """
        Optimizes the decision cutoff under an asymmetric real-world financial cost matrix.

        Mathematical Formulation:
            Cost(c) = C_FP * sum(y=0, hat{y}=1) + C_FN * sum(y=1, hat{y}=0)
            c_cost* = argmin_{c in C} Cost(c)

        In healthcare fraud, undetected fraudulent claims (False Negatives) carry severe
        financial loss ($10,000 avg claim), whereas false alarms (False Positives) incur
        only temporary desk audit costs ($150).

        Parameters:
            X_val: Validation feature matrix.
            y_val: Validation ground-truth labels.
            cost_fp: Overhead expense of manual desk audit on a legitimate claim (~$150).
            cost_fn: Direct financial loss of paying an undetected fraudulent claim (~$10,000).

        Returns:
            Tuple of (cost_optimal_threshold, minimum_total_cost).
        """
        probs = self.predict_proba(X_val)
        thresholds = np.linspace(0.02, 0.98, 97)
        min_cost = float("inf")
        best_th = 0.50

        for th in thresholds:
            preds = (probs >= th).astype(int)
            fp = np.sum((preds == 1) & (y_val == 0))
            fn = np.sum((preds == 0) & (y_val == 1))
            total_cost = (fp * cost_fp) + (fn * cost_fn)
            if total_cost < min_cost:
                min_cost = total_cost
                best_th = th

        self.cost_optimal_threshold = float(best_th)
        self.logger.info(
            f"[{self.name}] Cost-optimal threshold identified: c_cost*={best_th:.3f} | "
            f"Min Val Loss: ${min_cost:,.2f} (C_FP=${cost_fp}, C_FN=${cost_fn})"
        )
        return float(best_th), float(min_cost)

    def profile_inference(self, X_sample: np.ndarray, runs: int = 10) -> Dict[str, float]:
        """
        Profiles inference throughput and single-claim latency down to microsecond precision.

        Includes a warmup pass to eliminate JIT / caching overhead, followed by repeated
        execution runs for statistical rigor.

        Parameters:
            X_sample: Evaluation batch of feature vectors.
            runs: Number of repeated executions for statistical averaging (default: 10).

        Returns:
            Dictionary with batch latency, single claim latency in ms, throughput, and 100-claim latency.
        """
        n_samples = len(X_sample)
        if n_samples == 0:
            return {
                'mean_batch_seconds': 0.0,
                'single_claim_latency_ms': 0.0,
                'throughput_claims_per_second': 0.0,
                'predict_100_claims_seconds': 0.0
            }

        # 1. Warmup pass to prime CPU caches and JIT routines
        warmup_size = min(10, n_samples)
        _ = self.predict_proba(X_sample[:warmup_size])

        # 2. Benchmark execution loop
        times = []
        for _ in range(runs):
            t0 = time.perf_counter()
            _ = self.predict_proba(X_sample)
            times.append(time.perf_counter() - t0)

        mean_batch_s = float(np.mean(times))
        amortized_ms = (mean_batch_s / n_samples) * 1000.0
        claims_per_sec = float(n_samples / mean_batch_s) if mean_batch_s > 0 else 0.0
        # A batch average is useful for capacity planning, but it is NOT the
        # response latency of a one-claim request. Measure both separately.
        single_times, hundred_times = [], []
        for _ in range(runs):
            t0 = time.perf_counter()
            self.predict_proba(X_sample[:1])
            single_times.append((time.perf_counter() - t0) * 1000.0)
            t0 = time.perf_counter()
            self.predict_proba(X_sample[:min(100, n_samples)])
            hundred_times.append(time.perf_counter() - t0)
        per_claim_ms = float(np.mean(single_times))
        predict_100_s = float(np.mean(hundred_times))

        profile_results = {
            'mean_batch_seconds': round(mean_batch_s, 5),
            'single_claim_latency_ms': round(per_claim_ms, 4),
            'single_claim_p95_ms': round(float(np.percentile(single_times, 95)), 4),
            'batch_amortized_claim_latency_ms': round(amortized_ms, 4),
            'throughput_claims_per_second': round(claims_per_sec, 1),
            'predict_100_claims_seconds': round(predict_100_s, 5)
        }

        self.logger.debug(
            f"[{self.name}] Profiled N={n_samples} claims over {runs} runs: "
            f"{per_claim_ms:.4f} ms/claim | {claims_per_sec:,.0f} claims/sec"
        )
        return profile_results

    def get_feature_importances(self, feature_names: Optional[List[str]] = None) -> Dict[str, float]:
        """
        Extracts normalized feature importance weights or coefficients for model interpretability.

        Normalization:
          - Tree models: Normalizes Gini / split gain importances such that sum(weights) = 1.0.
          - Linear models: Normalizes absolute coefficients |w_j| / sum(|w|).
          - Neural Networks: Computes input-layer weight vector L2 norms (Garson sensitivity).

        Parameters:
            feature_names: Optional explicit list of feature names.

        Returns:
            Dictionary mapping feature column names to normalized importance scores in [0.0, 1.0].
        """
        names = feature_names or self.feature_names

        # Case 1: Tree Ensembles (RandomForest, XGBoost, HistGradientBoosting)
        if hasattr(self.estimator, "feature_importances_"):
            raw_imp = self.estimator.feature_importances_
            total = float(np.sum(raw_imp))
            norm_imp = (raw_imp / total) if total > 0 else raw_imp
            return dict(zip(names, [float(v) for v in norm_imp]))

        # Case 2: Linear Models (Logistic Regression)
        elif hasattr(self.estimator, "coef_"):
            coef = np.abs(self.estimator.coef_.ravel())
            total = float(np.sum(coef))
            norm_coef = (coef / total) if total > 0 else coef
            return dict(zip(names, [float(v) for v in norm_coef]))

        # Case 3: Neural Networks (DenseMLP input-layer sensitivity)
        elif hasattr(self.estimator, "coefs_"):
            # First hidden layer weight matrix W^(1) of shape (n_features, hidden_dim_1)
            first_layer_weights = self.estimator.coefs_[0]
            sens = np.linalg.norm(first_layer_weights, axis=1)
            total = float(np.sum(sens))
            norm_sens = (sens / total) if total > 0 else sens
            return dict(zip(names, [float(v) for v in norm_sens]))

        self.logger.debug(f"[{self.name}] Estimator does not expose native feature importances.")
        return {}

    def save(self, filepath: str) -> None:
        """
        Serializes the fitted estimator and metadata to disk using joblib compression.

        Parameters:
            filepath: Destination filesystem path (e.g., 'models/XGBoost.joblib').
        """
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        t0 = time.perf_counter()
        joblib.dump(self.estimator, filepath, compress=3)
        size_bytes = os.path.getsize(filepath)
        elapsed = time.perf_counter() - t0

        self.logger.info(
            f"Serialized {self.name} checkpoint to {filepath} "
            f"({size_bytes:,} bytes, compressed in {elapsed:.3f}s)"
        )

    def load(self, filepath: str) -> "BaseFraudClassifier":
        """
        Loads a pre-trained serialized estimator checkpoint from disk.

        Parameters:
            filepath: Target file path on disk.

        Returns:
            Self (with loaded estimator bound and marked as fitted).
        """
        if not os.path.exists(filepath):
            self.logger.error(f"Cannot load checkpoint; file not found: {filepath}")
            raise FileNotFoundError(f"Model file not found: {filepath}")

        t0 = time.perf_counter()
        self.estimator = joblib.load(filepath)
        self.is_fitted = True
        elapsed = time.perf_counter() - t0

        self.logger.info(f"Loaded {self.name} from {filepath} in {elapsed:.3f}s")
        return self

    def __repr__(self) -> str:
        """Human-readable representation summarizing operational status."""
        return (
            f"<{self.name} | Fitted: {self.is_fitted} | "
            f"Opt_Th: {self.optimal_threshold:.3f} | Cost_Th: {self.cost_optimal_threshold:.3f} | "
            f"Train_Time: {self.training_time_seconds:.3f}s>"
        )
