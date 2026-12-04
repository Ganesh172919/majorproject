"""Reject invalid model evidence before any score or verdict is emitted."""
from __future__ import annotations

import numpy as np


class InferenceIntegrityError(RuntimeError):
    """An artifact or its output cannot support an inference result."""


def finite_scalar(value, *, nonnegative: bool = False, positive: bool = False) -> float:
    """Accept exactly one finite value; never let sigmoid conceal infinity."""
    try:
        values = np.asarray(value, dtype=np.float64)
        if values.size != 1:
            raise ValueError("Expected one model output")
        result = float(values.reshape(-1)[0])
        if not np.isfinite(result) or (nonnegative and result < 0) or (positive and result <= 0):
            raise ValueError("Invalid model output")
        return result
    except (ValueError, TypeError, OverflowError) as exc:
        raise InferenceIntegrityError("Invalid model scalar") from exc
