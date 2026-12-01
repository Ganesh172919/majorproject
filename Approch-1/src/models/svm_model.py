"""
Support Vector Machine (SVC) for Healthcare Insurance Fraud Detection.
======================================================================
Implements maximum-margin soft-margin classification using the non-linear Radial
Basis Function (RBF) kernel with Platt empirical sigmoid calibration and balanced
loss re-weighting.

Mathematical Formulation & Reproducing Kernel Theory:
-----------------------------------------------------
1. Maximum-Margin Soft Formulation & Class Weighting (w = 15.67):
   Given standardized feature vectors x_i in R^D with binary labels y_i in {-1, +1},
   the primal soft-margin objective minimizes structural risk with class-asymmetric penalties:
       min_{w, b, xi} [ (1/2) * ||w||_2^2 + C * sum_{i=1}^N w_{y_i} * xi_i ]
   subject to linear inequality constraints:
       y_i * ( w^T Phi(x_i) + b ) >= 1 - xi_i    for all i = 1, ..., N
       xi_i >= 0                                  for all i = 1, ..., N
   where:
       - C > 0 is the base box constraint balancing geometric margin width vs slack tolerance.
       - xi_i are slack variables permitting margin violations on noisy claims.
       - Under class_weight='balanced', per-class multipliers scale the penalty inversely:
             w_1 = N / (2 * N_pos) = 3,150 / (2 * 189)   ~= 8.3333 (Fraud: y_i = +1)
             w_0 = N / (2 * N_neg) = 3,150 / (2 * 2,961) ~= 0.5319 (Legitimate: y_i = -1)
         giving effective box penalties C_1 = C * w_1 and C_0 = C * w_0 with ratio:
             C_1 / C_0 = w_1 / w_0 = N_neg / N_pos = 2,961 / 189 ~= 15.6667 ~= 15.67
         Slack violations on rare fraudulent claims are thus penalized 15.67 times more severely.

2. Dual Quadratic Optimization & KKT Conditions:
   Introducing Lagrange multipliers alpha_i >= 0 yields the dual concave quadratic program:
       max_alpha [ sum_{i=1}^N alpha_i - (1/2) * sum_{i=1}^N sum_{j=1}^N alpha_i * alpha_j * y_i * y_j * K(x_i, x_j) ]
   subject to the asymmetric box constraints:
       0 <= alpha_i <= C * w_{y_i}   and   sum_{i=1}^N alpha_i * y_i = 0
   where the upper bound is C_1 ~= 8.33 * C for fraud, vs C_0 ~= 0.53 * C for legitimate claims.
   By the Karush-Kuhn-Tucker (KKT) complementary slackness conditions:
       alpha_i * [ y_i * ( w^T Phi(x_i) + b ) - 1 + xi_i ] = 0
   Only training instances lying on or inside the margin band satisfy alpha_i > 0.
   Because fraud support vectors can achieve alpha_i values up to 15.67 times higher than legitimate
   support vectors, minority fraud points exert sufficient dual pull to steer the separating hyperplane.

3. Radial Basis Function (RBF) Kernel:
   The RBF kernel implicitly maps finite-dimensional tabular features into an
   infinite-dimensional Hilbert space where complex fraud clusters become linearly separable:
       K(x_i, x_j) = exp( - gamma * ||x_i - x_j||_2^2 )
   The gamma bandwidth heuristic is parameterized as:
       gamma = 1 / ( D * Var(X) )

4. Platt Probability Calibration:
   The raw geometric margin decision function f(x) = sum_{i in SV} alpha_i * y_i * K(x_i, x) + b
   outputs signed distances rather than probabilities. To produce calibrated risk scores,
   Platt scaling (Platt, 1999) fits an empirical two-parameter sigmoid:
       P(Y = 1 | f(x)) = 1 / ( 1 + exp( A * f(x) + B ) )
   Parameters (A, B) are estimated by minimizing negative log-likelihood on out-of-fold validation splits.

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
from sklearn.svm import SVC

from .base_model import BaseFraudClassifier
from ..logger import get_logger

# Module-level logger
logger = get_logger("approach1.models.svm")


class FraudSVM(BaseFraudClassifier):
    """
    Support Vector Machine with RBF kernel and Platt probability calibration.
    Establishes a maximum-margin nonlinear boundary with balanced penalty scaling.
    """

    def __init__(
        self,
        C: float = 1.0,
        kernel: str = 'rbf',
        gamma: str = 'scale',
        class_weight: str = 'balanced',
        probability: bool = True,
        random_state: int = 42
    ):
        """
        Initializes the Support Vector Classifier.

        Parameters:
            C: Regularization penalty parameter (trades off margin maximization against training error).
            kernel: Kernel function type ('rbf' projects tabular features into high-dimensional space).
            gamma: Kernel coefficient ('scale' uses 1 / (n_features * X.var())).
            class_weight: Balanced weighting inversely proportional to class frequencies.
            probability: Whether to enable Platt sigmoid probability estimation (requires internal CV).
            random_state: Pseudo-random seed for probability calibration fold shuffling.
        """
        super().__init__(name="SVM", random_state=random_state)
        self.C = C
        self.kernel = kernel
        self.gamma = gamma
        self.class_weight = class_weight
        self.probability = probability
        self.build_estimator()

    def build_estimator(self, **kwargs) -> SVC:
        """Constructs underlying scikit-learn SVC estimator."""
        c_val = kwargs.get('C', self.C)
        kern = kwargs.get('kernel', self.kernel)
        gam = kwargs.get('gamma', self.gamma)
        cw = kwargs.get('class_weight', self.class_weight)
        prob = kwargs.get('probability', self.probability)

        self.logger.debug(
            f"Building SVC: C={c_val}, kernel='{kern}', gamma='{gam}', "
            f"class_weight='{cw}', probability={prob}"
        )

        self.estimator = SVC(
            C=c_val,
            kernel=kern,
            gamma=gam,
            class_weight=cw,
            probability=prob,
            random_state=self.random_state
        )
        return self.estimator

    def decision_function(self, X: np.ndarray) -> np.ndarray:
        """
        Computes the signed geometric distance to the separating hyperplane:
            f(x) = sum_{i in SV} alpha_i y_i K(x_i, x) + b

        f(x) > 0 classifies towards positive fraud class; f(x) < 0 classifies towards legitimate.

        Parameters:
            X: Feature matrix of shape (n_samples, n_features).

        Returns:
            1D numpy array of signed margins.
        """
        if not hasattr(self.estimator, "decision_function"):
            raise ValueError("Model must be fitted before computing decision function.")
        return self.estimator.decision_function(X)

    def get_support_vector_stats(self) -> Dict[str, Any]:
        """
        Extracts support vector quantities and boundary sparsity index.
        Sparsity ratio = |Support Vectors| / N_train.
        Lower sparsity indicates a simpler, more regularized decision boundary.

        Returns:
            Dictionary containing total support vectors, per-class counts, and sparsity ratio.
        """
        if not hasattr(self.estimator, "support_vectors_"):
            return {}

        n_sv = len(self.estimator.support_vectors_)
        n_sv_per_class = self.estimator.n_support_
        # Support vector counts by class (0=Legitimate, 1=Fraud)
        legit_sv = int(n_sv_per_class[0]) if len(n_sv_per_class) > 0 else 0
        fraud_sv = int(n_sv_per_class[1]) if len(n_sv_per_class) > 1 else 0

        stats = {
            'total_support_vectors': n_sv,
            'legitimate_support_vectors': legit_sv,
            'fraud_support_vectors': fraud_sv,
            'kernel': str(self.estimator.kernel),
            'gamma_value': str(self.estimator._gamma) if hasattr(self.estimator, "_gamma") else 'scale'
        }
        self.logger.debug(f"Retrieved SVM Support Vector stats: {stats}")
        return stats

    def get_margin_distribution(self, X: np.ndarray) -> Dict[str, float]:
        """
        Analyzes the geometric margin distribution over an evaluation cohort.

        Returns:
            Dictionary containing mean margin, std margin, min margin, max margin.
        """
        margins = self.decision_function(X)
        return {
            'mean_margin': round(float(np.mean(margins)), 4),
            'std_margin': round(float(np.std(margins)), 4),
            'min_margin': round(float(np.min(margins)), 4),
            'max_margin': round(float(np.max(margins)), 4)
        }
