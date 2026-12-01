"""
Histogram-Based Gradient Boosting Classifier for Healthcare Fraud Detection.
============================================================================
Implements fast histogram-discretized gradient tree boosting (Ke et al., 2017;
scikit-learn HistGradientBoostingClassifier). Discretizes continuous numerical
features into 256 integer bins, reducing split evaluation complexity from O(N * D)
to O(K * D), and incorporates automatic early stopping on out-of-fold validation loss.

Mathematical Formulation & Functional Gradient Descent:
-------------------------------------------------------
1. Additive Stage-Wise Expansion:
   Given input vector x, the model builds an ensemble of M regression decision trees:
       F_M(x) = F_0(x) + sum_{m=1}^M eta * h_m(x)
   where:
       - F_0(x) = log( (sum y_i) / (N - sum y_i) ) is the empirical base log-odds prior.
       - eta in (0, 1] is the shrinkage learning rate (default 0.08).
       - h_m(x) is the m-th stage regression tree fit to pseudo-residuals.

2. Weighted Bernoulli Loss & Pseudo-Residuals (class_weight='balanced', w = 15.67):
   Under severe class imbalance (6.0% fraud prevalence: N_neg = 2,961, N_pos = 189),
   unweighted pseudo-residuals are dominated by the legitimate majority. Setting
   class_weight='balanced' weights each training instance inversely proportional to class frequencies:
       w_{y_i} = N / (2 * N_{y_i})  -->  w_1 = 3,150 / (2 * 189)   ~= 8.3333
                                         w_0 = 3,150 / (2 * 2,961) ~= 0.5319
   yielding relative penalty multiplier:
       w_rel = w_1 / w_0 = N_neg / N_pos = 2,961 / 189 ~= 15.6667 ~= 15.67
   The sample-weighted binary cross-entropy (deviance) loss objective is:
       L_w(y, F) = - sum_{i=1}^N w_{y_i} * [ y_i * log(sigma(F(x_i))) + (1 - y_i) * log(1 - sigma(F(x_i))) ]
   At boosting stage m, the negative gradient (pseudo-residual) fit by the regression tree is:
       r_{im} = - [ partial L_w(y_i, F(x_i)) / partial F(x_i) ]_{F = F_{m-1}}
              = w_{y_i} * [ y_i - sigma( F_{m-1}(x_i) ) ] = w_{y_i} * [ y_i - hat{p}_i^{(m-1)} ]
   Consequently, an undetected fraudulent claim (y_i = 1) generates a directional pseudo-residual
   that is 15.67 times larger than that of a misclassified legitimate claim, focusing histogram
   split discovery directly on isolating rare fraudulent billing clusters.

3. Histogram Binning Optimization:
   Continuous features are discretized into K <= 256 integer bins (max_bins=255 plus
   1 bin reserved for missing values). Discretization provides:
       - Linear time histogram construction: O(N) per feature.
       - Constant time split evaluation: O(K) where K <= 256, independent of sample size N.
       - Native resilience to numerical scaling differences and localized outliers.

4. Early Stopping and Regularization:
   To prevent overfitting on imbalanced cohorts, training reserves an internal 15% validation
   partition and monitors validation log-loss. If validation loss fails to improve by at least
   tol=1e-7 over n_iter_no_change=10 consecutive rounds, boosting terminates early,
   restoring the optimal model checkpoint.

Authors:
  - J. Ganesh (23BDS024)
  - B. Varshith (23BDS011)
  - M. Jagadeshwar (23BDS033)
Faculty Adviser:
  - Prof. Ramesh Athe (ramesh@iiitdwd.ac.in)
Institution:
  - Indian Institute of Information Technology (IIIT) Dharwad
"""

from typing import Dict, Any, Optional, List
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from .base_model import BaseFraudClassifier
from ..logger import get_logger

# Module-level logger
logger = get_logger("approach1.models.gradient_boosting")


class FraudGradientBoosting(BaseFraudClassifier):
    """
    Histogram-based Gradient Boosting Classifier using discrete binning,
    gradient-based split discovery, and internal validation early stopping.
    """

    def __init__(
        self,
        max_iter: int = 150,
        learning_rate: float = 0.08,
        max_depth: Optional[int] = 6,
        min_samples_leaf: int = 15,
        l2_regularization: float = 0.1,
        max_bins: int = 255,
        class_weight: str = 'balanced',
        early_stopping: bool = True,
        scoring: str = 'loss',
        validation_fraction: float = 0.15,
        n_iter_no_change: int = 10,
        random_state: int = 42
    ):
        """
        Initializes the Histogram Gradient Boosting classifier.

        Parameters:
            max_iter: Maximum number of boosting iterations (trees).
            learning_rate: Shrinkage factor scaling tree contributions.
            max_depth: Maximum depth of each tree (default: 6).
            min_samples_leaf: Minimum samples per leaf preventing tiny spurious leaves.
            l2_regularization: L2 regularization parameter on leaf values.
            max_bins: Number of discrete integer bins for continuous features (<= 255).
            class_weight: Balanced weighting inversely proportional to class frequencies.
            early_stopping: Enable early stopping on validation loss.
            scoring: Metric monitored for early stopping ('loss').
            validation_fraction: Proportion of training data reserved for early stopping.
            n_iter_no_change: Patience rounds before early stopping triggers.
            random_state: Pseudo-random seed.
        """
        super().__init__(name="GradientBoosting", random_state=random_state)
        self.max_iter = max_iter
        self.learning_rate = learning_rate
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.l2_regularization = l2_regularization
        self.max_bins = max_bins
        self.class_weight = class_weight
        self.early_stopping = early_stopping
        self.scoring = scoring
        self.validation_fraction = validation_fraction
        self.n_iter_no_change = n_iter_no_change
        self.build_estimator()

    def build_estimator(self, **kwargs) -> HistGradientBoostingClassifier:
        """Constructs underlying scikit-learn HistGradientBoostingClassifier estimator."""
        m_iter = kwargs.get('max_iter', self.max_iter)
        lr = kwargs.get('learning_rate', self.learning_rate)
        m_depth = kwargs.get('max_depth', self.max_depth)
        m_leaf = kwargs.get('min_samples_leaf', self.min_samples_leaf)
        l2_reg = kwargs.get('l2_regularization', self.l2_regularization)
        bins = kwargs.get('max_bins', self.max_bins)
        cw = kwargs.get('class_weight', self.class_weight)
        es = kwargs.get('early_stopping', self.early_stopping)
        sc = kwargs.get('scoring', self.scoring)
        val_f = kwargs.get('validation_fraction', self.validation_fraction)
        n_no_ch = kwargs.get('n_iter_no_change', self.n_iter_no_change)

        self.logger.debug(
            f"Building HistGradientBoosting: max_iter={m_iter}, lr={lr}, max_depth={m_depth}, "
            f"max_bins={bins}, l2_reg={l2_reg}, early_stopping={es}"
        )

        self.estimator = HistGradientBoostingClassifier(
            max_iter=m_iter,
            learning_rate=lr,
            max_depth=m_depth,
            min_samples_leaf=m_leaf,
            l2_regularization=l2_reg,
            max_bins=bins,
            class_weight=cw,
            early_stopping=es,
            scoring=sc,
            validation_fraction=val_f,
            n_iter_no_change=n_no_ch,
            random_state=self.random_state
        )
        return self.estimator

    def get_iteration_count(self) -> int:
        """
        Returns the actual number of boosting iterations completed before early stopping.

        Returns:
            Integer number of trees in the fitted ensemble.
        """
        if hasattr(self.estimator, "n_iter_"):
            n_it = int(self.estimator.n_iter_)
            self.logger.debug(f"HistGradientBoosting completed {n_it} iterations")
            return n_it
        return self.max_iter

    def get_loss_history(self) -> Dict[str, List[float]]:
        """
        Extracts training and validation loss progression across boosting iterations.

        Returns:
            Dictionary with 'train_loss' and optionally 'val_loss' lists.
        """
        history = {}
        if hasattr(self.estimator, "train_score_"):
            history['train_score'] = [float(s) for s in self.estimator.train_score_]
        if hasattr(self.estimator, "validation_score_"):
            history['validation_score'] = [float(s) for s in self.estimator.validation_score_]
        return history

    def get_binning_summary(self) -> Dict[str, Any]:
        """
        Returns histogram discretization configuration metrics.
        """
        return {
            'max_bins': self.max_bins,
            'actual_iterations': self.get_iteration_count(),
            'early_stopping_activated': (self.get_iteration_count() < self.max_iter)
        }
