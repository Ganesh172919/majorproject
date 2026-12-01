"""
Random Forest Ensemble Classifier for Healthcare Insurance Fraud Detection.
===========================================================================
Implements Leo Breiman's Bagging (Bootstrap Aggregation) ensemble with random
feature subspace projection. Serves as a robust, non-linear tree benchmark capable
of capturing multi-way feature interactions without requiring continuous gradient steps.

Mathematical Formulation & Ensemble Theory:
-------------------------------------------
1. Bootstrap Aggregation (Bagging):
   Given training dataset D = {(x_1, y_1), ..., (x_N, y_N)}, B independent bootstrap
   samples D^{*b} are drawn uniformly with replacement (|D^{*b}| = N).
   On each replicate, an unpruned decision tree T_b is grown:
       hat{P}(Y = 1 | X = x) = (1/B) * sum_{b=1}^B P_b(Y = 1 | X = x)

2. Variance Reduction Principle:
   For B identical decision trees each having variance sigma^2 and pairwise correlation rho:
       Var( (1/B) * sum_{b=1}^B T_b(x) ) = rho * sigma^2 + [ (1 - rho) / B ] * sigma^2
   As B -> infinity, the second term vanishes, leaving rho * sigma^2.
   To minimize the ensemble variance, the pairwise correlation rho is explicitly reduced
   by selecting a random subset of mtry = sqrt(D) features at each split node.

3. Split Optimization via Class-Weighted Gini Impurity (w = 15.67):
   At node t with N_t instances, candidate splits s optimize weighted Gini impurity reduction.
   Under class_weight='balanced', each sample i is weighted inversely to its class prevalence:
       w_1 = N / (2 * N_pos) = 3,150 / (2 * 189)   ~= 8.3333 (Fraud)
       w_0 = N / (2 * N_neg) = 3,150 / (2 * 2,961) ~= 0.5319 (Legitimate)
   yielding a relative minority penalty multiplier:
       w_rel = w_1 / w_0 = N_neg / N_pos = 2,961 / 189 ~= 15.67
   The weighted class probability estimate at node t is:
       p_w(k | t) = [ sum_{i in t: y_i = k} w_{y_i} ] / [ sum_{i in t} w_{y_i} ]
   The weighted Gini impurity is:
       I_G(t) = 1 - sum_{k=0}^1 p_w(k | t)^2 = 2 * p_w(0 | t) * p_w(1 | t)
   and the optimal split s* maximizes impurity gain:
       Delta I_G(s, t) = I_G(t) - [ (W_L / W_t) * I_G(t_L) + (W_R / W_t) * I_G(t_R) ]
   where W_t = sum_{i in t} w_{y_i}. Because fraud instances carry 15.67x higher relative weight,
   a candidate split that successfully isolates rare fraud cases achieves massive Gini gain,
   preventing trees from treating the 6.0% fraud cohort as negligible background noise.

4. Out-Of-Bag (OOB) Generalization Estimation:
   Because bootstrap sampling draws with replacement, the probability that sample i is
   omitted from bootstrap sample D^{*b} is:
       lim_{N -> inf} (1 - 1/N)^N = 1/e ~= 0.368 (36.8%)
   Each tree b is validated strictly on its ~36.8% unselected OOB samples, providing
   an unbiased out-of-fold generalization estimate without requiring cross-validation splits:
       OOB_Error = (1/N) * sum_{i=1}^N I( y_i != argmax_k sum_{b: i notin D^{*b}} I(T_b(x_i) = k) )

5. Epistemic Model Uncertainty:
   Ensemble disagreement across individual trees quantifies epistemic (model) uncertainty:
       sigma_{ensemble}^2(x) = (1/B) * sum_{b=1}^B [ P_b(Y=1|x) - hat{P}(Y=1|x) ]^2
   Claims with high epistemic variance lie near the decision boundary or in sparse feature regions,
   providing strong justification for manual Special Investigations Unit (SIU) desk review.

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
from sklearn.ensemble import RandomForestClassifier

from .base_model import BaseFraudClassifier
from ..logger import get_logger

# Module-level logger
logger = get_logger("approach1.models.random_forest")


class FraudRandomForest(BaseFraudClassifier):
    """
    Random Forest ensemble combining bagging and random feature subspace projection.
    Provides robust handling of nonlinear interactions and multi-collinear tabular features.
    """

    def __init__(
        self,
        n_estimators: int = 300,
        max_depth: Optional[int] = 12,
        min_samples_split: int = 2,
        min_samples_leaf: int = 2,
        max_features: str = 'sqrt',
        class_weight: str = 'balanced',
        oob_score: bool = True,
        n_jobs: int = -1,
        random_state: int = 42
    ):
        """
        Initializes the Random Forest classifier.

        Parameters:
            n_estimators: Number of decision trees grown in the ensemble (B=300).
            max_depth: Maximum tree depth ceiling preventing individual tree overfitting.
            min_samples_split: Minimum number of samples required to split an internal node.
            min_samples_leaf: Minimum number of samples required in a leaf node.
            max_features: Number of features to consider per split (mtry = sqrt(D) = sqrt(29) ~= 5).
            class_weight: Balanced weighting inversely proportional to class frequencies.
            oob_score: Whether to calculate Out-Of-Bag validation score during fitting.
            n_jobs: Number of CPU threads to utilize (-1 allocates all logical cores).
            random_state: Pseudo-random seed for bootstrap and feature selection reproducibility.
        """
        super().__init__(name="RandomForest", random_state=random_state)
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.max_features = max_features
        self.class_weight = class_weight
        self.oob_score = oob_score
        self.n_jobs = n_jobs
        self.build_estimator()

    def build_estimator(self, **kwargs) -> RandomForestClassifier:
        """Constructs underlying scikit-learn RandomForestClassifier estimator."""
        n_est = kwargs.get('n_estimators', self.n_estimators)
        m_depth = kwargs.get('max_depth', self.max_depth)
        m_split = kwargs.get('min_samples_split', self.min_samples_split)
        m_leaf = kwargs.get('min_samples_leaf', self.min_samples_leaf)
        m_feat = kwargs.get('max_features', self.max_features)
        cw = kwargs.get('class_weight', self.class_weight)
        oob = kwargs.get('oob_score', self.oob_score)
        jobs = kwargs.get('n_jobs', self.n_jobs)

        self.logger.debug(
            f"Building RandomForest: B={n_est}, max_depth={m_depth}, mtry={m_feat}, "
            f"min_samples_leaf={m_leaf}, class_weight={cw}"
        )

        self.estimator = RandomForestClassifier(
            n_estimators=n_est,
            max_depth=m_depth,
            min_samples_split=m_split,
            min_samples_leaf=m_leaf,
            max_features=m_feat,
            class_weight=cw,
            oob_score=oob,
            n_jobs=jobs,
            random_state=self.random_state
        )
        return self.estimator

    def get_oob_score(self) -> Optional[float]:
        """
        Returns Out-Of-Bag (OOB) accuracy score if computed during training.

        Returns:
            Float OOB score in [0.0, 1.0], or None if oob_score was False.
        """
        if hasattr(self.estimator, "oob_score_"):
            score = float(self.estimator.oob_score_)
            self.logger.debug(f"Retrieved OOB Score: {score:.4f}")
            return score
        return None

    def get_tree_depths(self) -> Dict[str, float]:
        """
        Analyzes the depth distribution across all decision trees in the ensemble.
        Verifies tree diversity and confirms that trees are not prematurely pruned.

        Returns:
            Dictionary containing mean, standard deviation, min, max, and median depths.
        """
        if not hasattr(self.estimator, "estimators_"):
            return {}
        depths = [tree.tree_.max_depth for tree in self.estimator.estimators_]
        stats = {
            'mean_depth': round(float(np.mean(depths)), 2),
            'std_depth': round(float(np.std(depths)), 2),
            'min_depth': int(np.min(depths)),
            'max_depth': int(np.max(depths)),
            'median_depth': float(np.median(depths))
        }
        self.logger.debug(f"Tree depth distribution across B={len(depths)} trees: {stats}")
        return stats

    def get_leaf_counts(self) -> Dict[str, float]:
        """
        Analyzes leaf node count distribution across all trees in the ensemble.

        Returns:
            Dictionary containing mean, min, max, and total terminal leaf nodes.
        """
        if not hasattr(self.estimator, "estimators_"):
            return {}
        leaves = [tree.tree_.n_leaves for tree in self.estimator.estimators_]
        return {
            'mean_leaves': round(float(np.mean(leaves)), 2),
            'std_leaves': round(float(np.std(leaves)), 2),
            'min_leaves': int(np.min(leaves)),
            'max_leaves': int(np.max(leaves)),
            'total_ensemble_leaves': int(np.sum(leaves))
        }

    def predict_with_uncertainty(self, X: np.ndarray) -> List[Dict[str, float]]:
        """
        Computes mean posterior probability alongside epistemic uncertainty across all B trees.

        Mathematical Formulation:
            mu(x)       = (1/B) * sum_{b=1}^B P_b(Fraud|x)
            sigma^2(x) = (1/B) * sum_{b=1}^B (P_b(Fraud|x) - mu(x))^2

        Parameters:
            X: Feature matrix of shape (n_samples, n_features).

        Returns:
            List of dictionaries containing 'mean_probability', 'epistemic_std',
            'ci_lower_95', and 'ci_upper_95' for each claim.
        """
        if not hasattr(self.estimator, "estimators_"):
            raise ValueError("RandomForest must be fitted before computing uncertainty.")

        # Collect predictions from each individual decision tree
        tree_probs = np.array([tree.predict_proba(X)[:, 1] for tree in self.estimator.estimators_])
        # tree_probs has shape (B, N)
        mean_p = np.mean(tree_probs, axis=0)
        std_p = np.std(tree_probs, axis=0)

        # 95% Confidence Interval bounds (clamped to [0, 1])
        ci_lower = np.clip(mean_p - 1.96 * std_p, 0.0, 1.0)
        ci_upper = np.clip(mean_p + 1.96 * std_p, 0.0, 1.0)

        results = []
        for i in range(len(mean_p)):
            results.append({
                'mean_probability': round(float(mean_p[i]), 4),
                'epistemic_std': round(float(std_p[i]), 4),
                'ci_lower_95': round(float(ci_lower[i]), 4),
                'ci_upper_95': round(float(ci_upper[i]), 4)
            })

        self.logger.debug(
            f"Computed epistemic uncertainty for N={len(results)} claims | "
            f"Mean ensemble std: {float(np.mean(std_p)):.4f}"
        )
        return results

    def get_top_gini_features(self, top_k: int = 10) -> List[Tuple[str, float]]:
        """
        Retrieves top K features ranked by total mean Gini impurity reduction.

        Parameters:
            top_k: Number of highest ranking features to return (default: 10).

        Returns:
            List of (feature_name, normalized_gini_importance) tuples.
        """
        importances = self.get_feature_importances()
        sorted_imp = sorted(importances.items(), key=lambda x: x[1], reverse=True)
        return sorted_imp[:top_k]
