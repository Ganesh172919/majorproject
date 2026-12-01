"""
Regularized Logistic Regression for Healthcare Insurance Fraud Detection.
========================================================================
Implements L2-regularized binary logistic regression with inverse class frequency
weighting. Serves as the transparent, linear-parametric benchmark classifier
against which complex nonlinear ensembles and neural networks are compared.

Mathematical Formulation & Statistical Theory:
----------------------------------------------
1. Posterior Probability Model:
   The probability that claim i is fraudulent (Y_i = 1) given feature vector x_i in R^D is:
       P(Y_i = 1 | X_i = x_i) = sigma(z_i) = 1 / (1 + exp(-z_i))
   where the linear logit predictor is:
       z_i = w^T x_i + b = b + sum_{j=1}^D w_j * x_{ij}

2. Cost-Weighted L2 Regularized Optimization & Class Weighting (w = 15.67):
   The objective minimizes penalized weighted negative log-likelihood (cross-entropy):
       min_{w, b} [ (1/2) * ||w||_2^2 + C * sum_{i=1}^N w_{y_i} * ell(y_i, sigma(z_i)) ]
   where the per-sample cross-entropy loss is:
       ell(y_i, p_i) = - [ y_i * log(p_i) + (1 - y_i) * log(1 - p_i) ]
   Under balanced class weighting (class_weight='balanced'), per-class weights compensate
   for the severe 6.0% fraud prevalence (N_neg = 2,961, N_pos = 189, N = 3,150):
       w_1 = N / (2 * N_pos) = 3,150 / (2 * 189)   ~= 8.3333 (for minority fraud claims)
       w_0 = N / (2 * N_neg) = 3,150 / (2 * 2,961) ~= 0.5319 (for majority legitimate claims)
   The relative minority penalty ratio is:
       w_rel = w_1 / w_0 = (N / (2 * N_pos)) / (N / (2 * N_neg)) = N_neg / N_pos = 2,961 / 189 ~= 15.67
   Equivalently, dividing the objective by w_0 yields the positive-weighted cross-entropy loss:
       ell_w(y_i, p_i) = - [ (w_1 / w_0) * y_i * log(p_i) + (1 - y_i) * log(1 - p_i) ]
                      = - [ 15.67 * y_i * log(p_i) + (1 - y_i) * log(1 - p_i) ]
   ensuring an undetected fraudulent claim penalizes the optimizer 15.67 times more severely
   than a false positive classification of a legitimate claim.

3. L-BFGS Quasi-Newton Optimization:
   Parameters (w, b) are solved via the Limited-memory Broyden-Fletcher-Goldfarb-Shanno
   (L-BFGS) algorithm. At iteration k, the gradient vector is:
       g_k = w + C * sum_{i=1}^N w_{y_i} * (sigma(z_i) - y_i) * x_i
   L-BFGS approximates the inverse Hessian H^{-1} using the m most recent position and
   gradient displacements, avoiding O(D^2) memory storage and O(D^3) matrix inversion.

4. Log-Odds and Odds Ratios (Clinical Interpretability):
   Taking the natural logarithm of the odds reveals direct additive feature effects:
       log( P(Y=1|x) / P(Y=0|x) ) = b + sum_{j=1}^D w_j * x_j
   The Odds Ratio (OR_j) for feature j represents the multiplicative factor change
   in the odds of fraud associated with a 1-unit increase in standardized feature x_j:
       OR_j = exp(w_j)
       - OR_j > 1.0: Risk-increasing feature (e.g. Cluster=1, high ClaimAmount).
       - OR_j < 1.0: Protective/risk-mitigating feature (e.g. routine office visit).
       - OR_j = 1.0: Statistically neutral feature with negligible influence.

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
import pandas as pd
from sklearn.linear_model import LogisticRegression

from .base_model import BaseFraudClassifier
from ..logger import get_logger

# Module-level logger
logger = get_logger("approach1.models.logistic_regression")


class FraudLogisticRegression(BaseFraudClassifier):
    """
    Regularized Logistic Regression with balanced inverse-frequency class weighting.
    Serves as the linear parametric baseline for healthcare claim fraud detection.
    """

    def __init__(
        self,
        C: float = 1.0,
        max_iter: int = 2000,
        class_weight: str = 'balanced',
        solver: str = 'lbfgs',
        random_state: int = 42
    ):
        """
        Initializes the regularized Logistic Regression classifier.

        Parameters:
            C: Inverse regularization strength (smaller values specify stronger L2 regularization).
            max_iter: Maximum number of iterations for the L-BFGS solver to converge.
            class_weight: Set to 'balanced' to scale loss inversely proportional to class frequencies.
            solver: Optimization algorithm ('lbfgs' is recommended for smooth L2 convex loss).
            random_state: Random number generator seed.
        """
        super().__init__(name="LogisticRegression", random_state=random_state)
        self.C = C
        self.max_iter = max_iter
        self.class_weight = class_weight
        self.solver = solver
        self.build_estimator()

    def build_estimator(self, **kwargs) -> LogisticRegression:
        """
        Constructs underlying scikit-learn LogisticRegression estimator.
        Note: The explicit 'penalty' argument is omitted to maintain forward compatibility
        with scikit-learn 1.9+ (where L2 is the default for lbfgs).
        """
        c_val = kwargs.get('C', self.C)
        max_iter_val = kwargs.get('max_iter', self.max_iter)
        cw_val = kwargs.get('class_weight', self.class_weight)
        solver_val = kwargs.get('solver', self.solver)

        self.logger.debug(
            f"Building LogisticRegression estimator: C={c_val}, max_iter={max_iter_val}, "
            f"class_weight={cw_val}, solver={solver_val}"
        )

        self.estimator = LogisticRegression(
            C=c_val,
            max_iter=max_iter_val,
            class_weight=cw_val,
            solver=solver_val,
            random_state=self.random_state
        )
        return self.estimator

    def get_coefficients(self) -> Dict[str, float]:
        """
        Returns signed feature weights (w_j) reflecting directional influence on fraud log-odds.
        Positive coefficients increase fraud probability; negative decrease it.

        Returns:
            Dictionary mapping feature column names to signed float coefficients.
        """
        if hasattr(self.estimator, "coef_"):
            coef = self.estimator.coef_.ravel()
            return dict(zip(self.feature_names, [float(c) for c in coef]))
        self.logger.warning("Attempted to retrieve coefficients before fitting estimator.")
        return {}

    def get_odds_ratios(self) -> Dict[str, float]:
        """
        Computes Odds Ratios OR_j = exp(w_j).

        Clinical Interpretation:
          - OR > 1.0: Feature multiplies the odds of fraud by OR per 1 std-dev increase.
          - OR < 1.0: Feature reduces the odds of fraud (protective indicator).

        Returns:
            Dictionary mapping feature names to positive Odds Ratios.
        """
        coefs = self.get_coefficients()
        return {feat: float(np.exp(w)) for feat, w in coefs.items()}

    def get_odds_ratio_table(self) -> pd.DataFrame:
        """
        Returns a formatted pandas DataFrame of feature weights and odds ratios
        sorted in descending order by absolute impact on log-odds.

        Returns:
            Structured DataFrame with columns:
              ['Feature', 'Coefficient', 'Odds_Ratio', 'Direction', 'Abs_Impact']
        """
        coefs = self.get_coefficients()
        if not coefs:
            return pd.DataFrame(columns=['Feature', 'Coefficient', 'Odds_Ratio', 'Direction', 'Abs_Impact'])

        records = []
        for feat, w in coefs.items():
            records.append({
                'Feature': feat,
                'Coefficient': round(w, 5),
                'Odds_Ratio': round(float(np.exp(w)), 4),
                'Direction': 'Risk-Increasing' if w > 0 else 'Risk-Mitigating',
                'Abs_Impact': round(abs(w), 5)
            })

        df = pd.DataFrame(records)
        sorted_df = df.sort_values(by='Abs_Impact', ascending=False).reset_index(drop=True)
        self.logger.debug(f"Computed Odds Ratio table for {len(sorted_df)} features")
        return sorted_df

    def explain_sample_linear(self, x_sample: np.ndarray) -> Dict[str, Any]:
        """
        Computes exact additive linear decomposition for an individual claim:
            z(x) = intercept + sum_j (w_j * x_j)
            p(x) = sigma(z(x))

        Decomposes the total logit into itemized per-feature contributions,
        providing 100% mathematically faithful local explainability (White-Box XAI).

        Parameters:
            x_sample: Single claim feature vector of shape (n_features,) or (1, n_features).

        Returns:
            Dictionary with intercept, total logit, predicted probability, and ranked contributions.
        """
        if not hasattr(self.estimator, "coef_"):
            raise ValueError("Model must be fitted before explaining samples.")

        x_vec = np.asarray(x_sample).ravel()
        weights = self.estimator.coef_.ravel()
        intercept = float(self.estimator.intercept_[0]) if hasattr(self.estimator, "intercept_") else 0.0

        # Element-wise contribution to the logit: delta_z_j = w_j * x_j
        contributions = weights * x_vec
        total_logit = float(intercept + np.sum(contributions))
        prob = float(1.0 / (1.0 + np.exp(-total_logit)))

        # Rank features by absolute impact on the logit
        ranked_indices = np.argsort(np.abs(contributions))[::-1]
        breakdown = []
        for idx in ranked_indices:
            feat_name = self.feature_names[idx] if idx < len(self.feature_names) else f"Feature_{idx}"
            contrib = float(contributions[idx])
            breakdown.append({
                'feature': feat_name,
                'feature_value': float(x_vec[idx]),
                'weight': float(weights[idx]),
                'contribution_logit': round(contrib, 5),
                'effect': 'Fraud Risk +' if contrib > 0 else 'Fraud Risk -'
            })

        self.logger.debug(
            f"Explained sample: total_logit={total_logit:.3f}, P(Fraud)={prob:.4f}, "
            f"top_factor={breakdown[0]['feature'] if breakdown else 'None'}"
        )

        return {
            'intercept': round(intercept, 5),
            'total_logit': round(total_logit, 5),
            'predicted_probability': round(prob, 5),
            'feature_contributions': breakdown
        }
