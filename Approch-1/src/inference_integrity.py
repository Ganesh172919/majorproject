"""Validate model evidence before portal scores, explanations or review routing."""
import numpy as np
from scipy.special import expit


class InferenceIntegrityError(RuntimeError):
    """Model evidence is unavailable; no normal verdict should be emitted."""


def classifier_scores(model, features):
    """Return one fraud score per row under the frozen binary class contract."""
    values = np.asarray(features)
    if values.ndim != 2 or not len(values) or not np.isfinite(values).all():
        raise InferenceIntegrityError('Invalid model feature matrix')
    if not np.array_equal(getattr(model, 'classes_', None), [0, 1]):
        raise InferenceIntegrityError('Unexpected classifier class contract')
    try:
        if hasattr(model, 'predict_proba'):
            probabilities = np.asarray(model.predict_proba(values), dtype=float)
            if (probabilities.shape != (len(values), 2) or not np.isfinite(probabilities).all()
                    or np.any(probabilities < 0) or np.any(probabilities > 1)
                    or not np.allclose(probabilities.sum(axis=1), 1., rtol=0, atol=1e-5)):
                raise InferenceIntegrityError('Invalid classifier probabilities')
            return probabilities[:, 1]
        if hasattr(model, 'decision_function'):
            margins = np.asarray(model.decision_function(values), dtype=float)
            if margins.shape != (len(values),) or not np.isfinite(margins).all():
                raise InferenceIntegrityError('Invalid classifier margins')
            return expit(margins)
    except (ValueError, TypeError, OverflowError) as exc:
        raise InferenceIntegrityError('Invalid classifier output') from exc
    raise InferenceIntegrityError('No supported classifier score method')


def require_finite_logit(logit):
    """A single finite raw logit is required before applying sigmoid."""
    if logit.numel() != 1 or not np.isfinite(logit.detach().cpu().numpy()).all():
        raise InferenceIntegrityError('Invalid neural logit')
