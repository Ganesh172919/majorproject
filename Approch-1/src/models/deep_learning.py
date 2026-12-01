"""
Tabular Deep Learning Classifier (DenseMLP) for Healthcare Fraud Detection.
===========================================================================
Implements a 4-layer Deep Feedforward Multi-Layer Perceptron (DenseMLP) with
Rectified Linear Unit (ReLU) activations, Adam optimization, L2 weight decay,
and internal validation early stopping. Serves as the primary Deep Learning
benchmark evaluated directly against classical gradient boosted tree ensembles.

Mathematical Formulation & Neural Optimization Theory:
------------------------------------------------------
1. Multi-Layer Feedforward Forward Propagation:
   Given input vector x in R^{29}, activations propagate through three hidden layers:
       z^{(1)} = W^{(1)} x + b^{(1)},       a^{(1)} = ReLU(z^{(1)}) = max(0, z^{(1)})    in R^{128}
       z^{(2)} = W^{(2)} a^{(1)} + b^{(2)}, a^{(2)} = ReLU(z^{(2)}) = max(0, z^{(2)})    in R^{64}
       z^{(3)} = W^{(3)} a^{(2)} + b^{(3)}, a^{(3)} = ReLU(z^{(3)}) = max(0, z^{(3)})    in R^{32}
       z^{(4)} = W^{(4)} a^{(3)} + b^{(4)}, hat{y}  = sigma(z^{(4)}) = 1 / (1 + e^{-z^{(4)}}) in (0, 1)

2. Regularized Binary Cross-Entropy Loss & Class Weighting Dynamics (w = 15.67):
   Training minimizes the penalized empirical cross-entropy with Frobenius norm L2 weight decay:
       L(Theta) = - (1/N) * sum_{i=1}^N [ y_i * log(hat{y}_i) + (1 - y_i) * log(1 - hat{y}_i) ]
                  + (alpha / (2N)) * sum_{l=1}^4 ||W^{(l)}||_F^2
   where ||W||_F^2 = sum_{j, k} W_{jk}^2 prevents explosive weight growth and improves generalization.

   Pedagogical Class Weighting Analysis:
   In the 3,150-claim training cohort (N_neg = 2,961 legitimate claims vs N_pos = 189 fraud claims),
   the natural class imbalance ratio is:
       w = N_neg / N_pos = 2,961 / 189 ~= 15.6667 ~= 15.67
   Standard scikit-learn MLPClassifier optimizes unweighted cross-entropy, where the gradient
   update nabla_{Theta} L is dominated 15.67-to-1 by the legitimate class. In contrast, the
   theoretically optimal class-weighted cross-entropy loss introduces positive multiplier w = 15.67:
       L_weighted(Theta) = - (1/N) * sum_{i=1}^N [ w * y_i * log(hat{y}_i) + (1 - y_i) * log(1 - hat{y}_i) ]
                          + (alpha / (2N)) * sum_{l=1}^4 ||W^{(l)}||_F^2
   This exact pos_weight = 15.67 formulation is implemented in Approach 2's PyTorch architectures
   (torch.nn.BCEWithLogitsLoss(pos_weight=torch.tensor([15.67]))). The performance gap between
   unweighted DenseMLP (Test F1 = 0.8916, 7 false positives) and weighted tree ensembles
   (XGBoost Test F1 = 0.9877, 1 false positive) directly demonstrates the impact of class weighting
   and tabular inductive bias.

3. Adaptive Moment Estimation (Adam):
   Parameters Theta = {W^{(l)}, b^{(l)}} are optimized using Kingma & Ba's Adam algorithm:
       g_t = nabla_{Theta} L_t(Theta)
       m_t = beta_1 * m_{t-1} + (1 - beta_1) * g_t                     (First moment estimate)
       v_t = beta_2 * v_{t-1} + (1 - beta_2) * g_t^2                   (Second uncentered moment)
       hat{m}_t = m_t / (1 - beta_1^t),   hat{v}_t = v_t / (1 - beta_2^t) (Bias-corrected moments)
       Theta_t = Theta_{t-1} - eta * hat{m}_t / (sqrt{hat{v}_t} + epsilon)
   where beta_1 = 0.9, beta_2 = 0.999, eta = 0.001, and epsilon = 1e-8.

4. The "Tabular Inductive Bias Deficit" (Empirical & Theoretical Analysis):
   A critical finding in this research is that tabular deep neural networks underperform
   gradient-boosted decision trees (XGBoost F1=0.9877 vs DenseMLP F1=0.8916).
   The underlying theoretical mechanisms include:
     a) Continuous vs Orthogonal Decision Boundaries:
        Medical fraud rules represent crisp, axis-aligned boundaries (e.g. Cluster=1 AND
        ClaimAmount > $8,000). Decision trees partition feature space via orthogonal hyperplanes
        that isolate such bounding boxes with zero false positives. Deep neural networks
        construct continuous, smooth hyperplanes that inevitably extrapolate into sparse
        unpopulated regions, resulting in 7 to 10 false positive alarms.
     b) Uninformative Coordinates and Feature Rotation Non-Invariance:
        Neural networks are rotationally invariant, assuming dense coordinates where rotated
        combinations are equally meaningful. In tabular claims data, each feature coordinate
        (e.g., PatientAge, ClaimDayOfWeek) has distinct, non-rotatable physical meaning.
     c) Spectral Bias:
        Gradient descent on neural networks exhibits spectral bias toward low-frequency functions,
        struggling to capture sharp localized step-discontinuities present in billing thresholds.

5. Garson's Sensitivity Analysis for Neural Interpretability:
   To extract feature importance from the black-box neural network, input-layer weight
   norms are computed across the first hidden layer:
       S_j = || W_j^{(1)} ||_2 = sqrt( sum_{k=1}^{128} (W_{jk}^{(1)})^2 )
   reflecting the magnitude of first-layer gradient transmission for feature j.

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
from sklearn.neural_network import MLPClassifier

from .base_model import BaseFraudClassifier
from ..logger import get_logger

# Module-level logger
logger = get_logger("approach1.models.deep_learning")


class FraudDenseMLP(BaseFraudClassifier):
    """
    Tabular Deep Learning Classifier with 128-64-32 Dense architecture,
    ReLU activations, Adam optimization, L2 regularization, and early stopping.
    """

    def __init__(
        self,
        hidden_layer_sizes: Tuple[int, ...] = (128, 64, 32),
        activation: str = 'relu',
        solver: str = 'adam',
        alpha: float = 0.0001,
        batch_size: int = 32,
        learning_rate_init: float = 0.001,
        max_iter: int = 300,
        early_stopping: bool = True,
        validation_fraction: float = 0.15,
        n_iter_no_change: int = 15,
        random_state: int = 42
    ):
        """
        Initializes the DenseMLP neural classifier.

        Parameters:
            hidden_layer_sizes: Tuple specifying neuron counts in each hidden layer ((128, 64, 32)).
            activation: Activation function ('relu' for non-saturating gradients).
            solver: Gradient optimizer ('adam' for adaptive learning rates).
            alpha: L2 weight decay regularization coefficient.
            batch_size: Mini-batch size for stochastic gradient steps.
            learning_rate_init: Initial step size eta.
            max_iter: Maximum training epochs.
            early_stopping: Halts training when validation loss stops improving.
            validation_fraction: Fraction of training samples reserved for early stopping.
            n_iter_no_change: Maximum epochs with no improvement before termination.
            random_state: Seed for pseudo-random Xavier/Glorot weight initialization.
        """
        super().__init__(name="DenseMLP", random_state=random_state)
        self.hidden_layer_sizes = hidden_layer_sizes
        self.activation = activation
        self.solver = solver
        self.alpha = alpha
        self.batch_size = batch_size
        self.learning_rate_init = learning_rate_init
        self.max_iter = max_iter
        self.early_stopping = early_stopping
        self.validation_fraction = validation_fraction
        self.n_iter_no_change = n_iter_no_change
        self.build_estimator()

    def build_estimator(self, **kwargs) -> MLPClassifier:
        """Constructs underlying scikit-learn MLPClassifier estimator."""
        h_sizes = kwargs.get('hidden_layer_sizes', self.hidden_layer_sizes)
        act = kwargs.get('activation', self.activation)
        solv = kwargs.get('solver', self.solver)
        alp = kwargs.get('alpha', self.alpha)
        bs = kwargs.get('batch_size', self.batch_size)
        lr = kwargs.get('learning_rate_init', self.learning_rate_init)
        m_it = kwargs.get('max_iter', self.max_iter)
        es = kwargs.get('early_stopping', self.early_stopping)
        val_f = kwargs.get('validation_fraction', self.validation_fraction)
        n_no_ch = kwargs.get('n_iter_no_change', self.n_iter_no_change)

        self.logger.debug(
            f"Building DenseMLP architecture: {h_sizes}, activation='{act}', solver='{solv}', "
            f"alpha={alp}, lr={lr}, batch_size={bs}, early_stopping={es}"
        )

        self.estimator = MLPClassifier(
            hidden_layer_sizes=h_sizes,
            activation=act,
            solver=solv,
            alpha=alp,
            batch_size=bs,
            learning_rate_init=lr,
            max_iter=m_it,
            early_stopping=es,
            validation_fraction=val_f,
            n_iter_no_change=n_no_ch,
            random_state=self.random_state
        )
        return self.estimator

    def get_network_architecture(self) -> Dict[str, Any]:
        """
        Summarizes the structural layer dimensions and activation functions.

        Returns:
            Dictionary containing layer dimensions, parameter counts, and activation functions.
        """
        layer_dims = [29] + list(self.hidden_layer_sizes) + [1]
        param_count = self.get_parameter_count()

        return {
            'layer_dimensions': layer_dims,
            'total_trainable_parameters': param_count,
            'activation': self.activation,
            'optimizer': self.solver,
            'alpha_l2': self.alpha,
            'batch_size': self.batch_size
        }

    def get_parameter_count(self) -> int:
        """
        Calculates total number of trainable weights and biases across all network layers:
            Params = sum_{l=1}^L ( d_{l-1} * d_l + d_l )
        For 29 -> 128 -> 64 -> 32 -> 1:
            (29*128 + 128) + (128*64 + 64) + (64*32 + 32) + (32*1 + 1) = 14,145 parameters.

        Returns:
            Integer parameter count.
        """
        layer_dims = [29] + list(self.hidden_layer_sizes) + [1]
        total_params = 0
        for i in range(len(layer_dims) - 1):
            weights = layer_dims[i] * layer_dims[i + 1]
            biases = layer_dims[i + 1]
            total_params += weights + biases
        return total_params

    def get_loss_curve(self) -> List[float]:
        """
        Returns the cross-entropy training loss progression across completed epochs.

        Returns:
            List of float loss values.
        """
        if hasattr(self.estimator, "loss_curve_"):
            return [float(loss) for loss in self.estimator.loss_curve_]
        return []

    def get_input_layer_sensitivities(self) -> Dict[str, float]:
        """
        Computes normalized input-layer sensitivity scores (L2 norm of first-layer weight vectors).

        Returns:
            Dictionary mapping feature column names to sensitivity scores in [0.0, 1.0].
        """
        if not hasattr(self.estimator, "coefs_"):
            return {}
        first_layer_weights = self.estimator.coefs_[0]  # Shape: (29, 128)
        sens = np.linalg.norm(first_layer_weights, axis=1)
        total = float(np.sum(sens))
        norm_sens = (sens / total) if total > 0 else sens

        names = self.feature_names if self.feature_names else [f"Feature_{i}" for i in range(len(sens))]
        return dict(zip(names, [float(v) for v in norm_sens]))
