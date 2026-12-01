"""
Extreme Gradient Boosting (XGBoost) for Healthcare Insurance Fraud Detection.
============================================================================
Implements Tianqi Chen & Carlos Guestrin's second-order gradient tree boosting
framework. Optimized for tabular claims data with severe class imbalance (6.0%),
employing exact gradient-Hessian leaf weight derivation, L2 regularization,
and positive-class gradient rescaling.

Mathematical Formulation & Boosting Theory:
-------------------------------------------
1. Second-Order Taylor Objective Approximation & Weighted Logistic Loss:
   At boosting iteration t, the goal is to find regression tree f_t that minimizes:
       L^{(t)} = sum_{i=1}^N l_w(y_i, hat{y}_i^{(t-1)} + f_t(x_i)) + Omega(f_t)
   where the class-weighted binary logistic loss is:
       l_w(y_i, hat{y}_i) = - [ w * y_i * log(sigma(hat{y}_i)) + (1 - y_i) * log(1 - sigma(hat{y}_i)) ]
   with positive class scale weight w = scale_pos_weight = N_negative / N_positive = 2,961 / 189 ~= 15.67.
   Expanding l_w(y_i, hat{y}_i^{(t-1)} + f_t(x_i)) to second order via Taylor series:
       tilde{L}^{(t)} approx sum_{i=1}^N [ g_i * f_t(x_i) + (1/2) * h_i * f_t^2(x_i) ] + Omega(f_t)
   where:
       g_i = partial_{hat{y}^{(t-1)}} l_w(y_i, hat{y}^{(t-1)}) = w * sigma(hat{y}_i^{(t-1)}) - w   if y_i = 1
           = sigma(hat{y}_i^{(t-1)})                                                               if y_i = 0
       h_i = partial^2_{hat{y}^{(t-1)}} l_w(y_i, hat{y}^{(t-1)}) = w * p_i * (1 - p_i)             if y_i = 1
           = p_i * (1 - p_i)                                                                        if y_i = 0
       Omega(f_t) = gamma * T + (1/2) * lambda * sum_{j=1}^T w_j^2                             (Complexity penalty)

2. Closed-Form Optimal Leaf Weight:
   Let I_j = {i | q(x_i) = j} be the set of instances mapped to leaf j.
   Setting partial tilde{L}^{(t)} / partial w_j = 0 yields the optimal leaf weight:
       w_j^* = - [ sum_{i in I_j} g_i ] / [ sum_{i in I_j} h_i + lambda ] = - G_j / (H_j + lambda)
   and the corresponding minimal objective score:
       tilde{L}^*(q) = - (1/2) * sum_{j=1}^T [ G_j^2 / (H_j + lambda) ] + gamma * T

3. Split Criterion (Gain Maximization):
   When evaluating a candidate split at node j into left child L and right child R:
       Gain = (1/2) * [ G_L^2 / (H_L + lambda) + G_R^2 / (H_R + lambda) - (G_L + G_R)^2 / (H_L + H_R + lambda) ] - gamma
   A split is executed only if Gain > 0, naturally pruning splits that fail to offset gamma.

4. Imbalanced Class Re-Weighting (scale_pos_weight = 15.67):
   To prevent majority legitimate claims (94.0%) from drowning out the minority fraud gradient (6.0%),
   the loss contribution and Hessian curvature of positive fraud claims are scaled by:
       scale_pos_weight = N_negative / N_positive ~= 2,961 / 189 ~= 15.6667 ~= 15.67
   This guarantees that the aggregate positive gradient sum G_{pos} = sum_{i: y_i=1} g_i
   possesses equal empirical magnitude and steering capacity as the majority negative gradient sum
   G_{neg} = sum_{i: y_i=0} g_i across every tree split decision.

Authors:
  - J. Ganesh (23BDS024)
  - B. Varshith (23BDS011)
  - M. Jagadeshwar (23BDS033)
Faculty Adviser:
  - Prof. Ramesh Athe (ramesh@iiitdwd.ac.in)
Institution:
  - Indian Institute of Information Technology (IIIT) Dharwad
"""

from typing import Dict, Any, Optional, List, Tuple
import numpy as np
import xgboost as xgb

from .base_model import BaseFraudClassifier
from ..logger import get_logger

# Module-level logger
logger = get_logger("approach1.models.xgboost")


class FraudXGBoost(BaseFraudClassifier):
    """
    XGBoost classifier with second-order tree boosting, gradient reweighting,
    and L2 leaf regularization optimized for tabular claims data.
    """

    def __init__(
        self,
        n_estimators: int = 200,
        max_depth: int = 5,
        learning_rate: float = 0.08,
        subsample: float = 0.85,
        colsample_bytree: float = 0.85,
        scale_pos_weight: float = 15.67,
        reg_lambda: float = 1.0,
        reg_alpha: float = 0.0,
        n_jobs: int = -1,
        random_state: int = 42
    ):
        """
        Initializes the XGBoost classifier.

        Parameters:
            n_estimators: Number of boosting stages / trees (T=200).
            max_depth: Maximum tree depth controlling interaction order (depth 5 captures up to 5-way interactions).
            learning_rate: Shrinkage parameter eta in (0, 1] scaling the contribution of each new tree.
            subsample: Fraction of training instances sampled per boosting round (stochastic gradient boosting).
            colsample_bytree: Subsample ratio of columns when constructing each tree.
            scale_pos_weight: Ratio of negative to positive instances for imbalance compensation (approx 15.67).
            reg_lambda: L2 regularization term on leaf weights (smooths extreme probability estimates).
            reg_alpha: L1 regularization term on leaf weights (encourages sparsity).
            n_jobs: CPU parallelism (-1 for all logical processors).
            random_state: Pseudo-random generator seed.
        """
        super().__init__(name="XGBoost", random_state=random_state)
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.subsample = subsample
        self.colsample_bytree = colsample_bytree
        self.scale_pos_weight = scale_pos_weight
        self.reg_lambda = reg_lambda
        self.reg_alpha = reg_alpha
        self.n_jobs = n_jobs
        self.build_estimator()

    def build_estimator(self, **kwargs) -> xgb.XGBClassifier:
        """Constructs underlying XGBClassifier estimator."""
        n_est = kwargs.get('n_estimators', self.n_estimators)
        m_depth = kwargs.get('max_depth', self.max_depth)
        lr = kwargs.get('learning_rate', self.learning_rate)
        sub = kwargs.get('subsample', self.subsample)
        col = kwargs.get('colsample_bytree', self.colsample_bytree)
        spw = kwargs.get('scale_pos_weight', self.scale_pos_weight)
        reg_l = kwargs.get('reg_lambda', self.reg_lambda)
        reg_a = kwargs.get('reg_alpha', self.reg_alpha)
        jobs = kwargs.get('n_jobs', self.n_jobs)

        self.logger.debug(
            f"Building XGBClassifier: n_est={n_est}, max_depth={m_depth}, lr={lr}, "
            f"scale_pos_weight={spw:.2f}, lambda={reg_l}, alpha={reg_a}"
        )

        self.estimator = xgb.XGBClassifier(
            n_estimators=n_est,
            max_depth=m_depth,
            learning_rate=lr,
            subsample=sub,
            colsample_bytree=col,
            scale_pos_weight=spw,
            reg_lambda=reg_l,
            reg_alpha=reg_a,
            eval_metric='logloss',
            random_state=self.random_state,
            n_jobs=jobs
        )
        return self.estimator

    def fit_with_ratio(self, X: np.ndarray, y: np.ndarray, feature_names: Optional[List[str]] = None) -> "FraudXGBoost":
        """
        Dynamically calculates scale_pos_weight from empirical training labels
        via s = N_neg / N_pos before fitting, guaranteeing exact calibration.

        Parameters:
            X: Feature matrix.
            y: Binary target vector.
            feature_names: Optional list of column names.

        Returns:
            Fitted FraudXGBoost instance.
        """
        y_arr = np.asarray(y)
        n_neg = int((y_arr == 0).sum())
        n_pos = int((y_arr == 1).sum())

        if n_pos > 0:
            self.scale_pos_weight = float(n_neg / n_pos)
            self.logger.info(
                f"Dynamically calibrated scale_pos_weight to {self.scale_pos_weight:.4f} "
                f"({n_neg} non-fraud / {n_pos} fraud)"
            )
            self.build_estimator(scale_pos_weight=self.scale_pos_weight)

        return self.fit(X, y, feature_names=feature_names)

    def get_feature_importances_by_type(self, importance_type: str = 'gain') -> Dict[str, float]:
        """
        Retrieves XGBoost feature importances by specific attribution metric:
          - 'gain': Average gain brought by splits using the feature across all trees (recommended).
          - 'cover': Average coverage (number of instances affected) across splits.
          - 'weight': Frequency of times a feature is used to split data across trees.

        Parameters:
            importance_type: Metric identifier in {'gain', 'cover', 'weight'}.

        Returns:
            Dictionary mapping feature names to normalized importance scores.
        """
        if not hasattr(self.estimator, "get_booster"):
            self.logger.warning("Estimator not fitted; cannot retrieve booster importances.")
            return {}

        booster = self.estimator.get_booster()
        score_dict = booster.get_score(importance_type=importance_type)

        # Map internal f0, f1 names to actual column names
        name_map = {}
        for idx, col in enumerate(self.feature_names):
            name_map[f"f{idx}"] = col

        result = {}
        for f_key, val in score_dict.items():
            resolved_name = name_map.get(f_key, f_key)
            result[resolved_name] = float(val)

        # Include features with zero splits
        for col in self.feature_names:
            if col not in result:
                result[col] = 0.0

        # Normalize sum to 1.0
        total = float(sum(result.values()))
        if total > 0:
            result = {k: float(v / total) for k, v in result.items()}

        self.logger.debug(f"Retrieved XGBoost feature importances by '{importance_type}'")
        return result

    def get_top_gain_features(self, top_k: int = 10) -> List[Tuple[str, float]]:
        """
        Returns top K features ranked by split gain.

        Parameters:
            top_k: Number of features to return.

        Returns:
            List of (feature_name, normalized_gain) tuples.
        """
        gain_dict = self.get_feature_importances_by_type(importance_type='gain')
        sorted_g = sorted(gain_dict.items(), key=lambda x: x[1], reverse=True)
        return sorted_g[:top_k]

    def get_booster_info(self) -> Dict[str, Any]:
        """
        Extracts structural diagnostic properties of the trained XGBoost booster.

        Returns:
            Dictionary containing tree count, best iteration, and feature count.
        """
        if not hasattr(self.estimator, "get_booster"):
            return {}
        booster = self.estimator.get_booster()
        return {
            'num_trees': int(booster.num_boosted_rounds()),
            'best_iteration': getattr(self.estimator, 'best_iteration', self.n_estimators - 1),
            'n_features': len(self.feature_names)
        }
