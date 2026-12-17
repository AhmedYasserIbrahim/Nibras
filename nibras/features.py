"""Filter-bank Riemannian tangent-space features."""

from __future__ import annotations

import numpy as np
from pyriemann.estimation import Covariances
from pyriemann.tangentspace import TangentSpace
from scipy.signal import butter, filtfilt
from sklearn.base import BaseEstimator, TransformerMixin

from .config import FILTER_BANK, SAMPLING_RATE


def demean(X: np.ndarray) -> np.ndarray:
    """Remove the per-window, per-channel mean. X: (n, channels, samples)."""
    return X - X.mean(axis=2, keepdims=True)


def bandpass(X: np.ndarray, low: float, high: float,
             fs: float = SAMPLING_RATE, order: int = 4) -> np.ndarray:
    """Zero-phase Butterworth band-pass along the time axis."""
    b, a = butter(order, [low / (fs / 2), high / (fs / 2)], btype="band")
    return filtfilt(b, a, X, axis=2)


class FilterBankTangentSpace(BaseEstimator, TransformerMixin):
    """Band-pass each window into several bands, estimate an OAS covariance
    matrix per band, project it onto the Riemannian tangent space, and
    concatenate the per-band feature vectors.

    With 14 channels each band yields 14 * 15 / 2 = 105 features, so the
    default four-band filter bank gives 420 features per window.
    """

    def __init__(self, bands=tuple(FILTER_BANK), fs: float = SAMPLING_RATE,
                 estimator: str = "oas"):
        self.bands = bands
        self.fs = fs
        self.estimator = estimator

    def _band_covariances(self, X, low, high):
        return Covariances(estimator=self.estimator).transform(
            bandpass(demean(X), low, high, self.fs)
        )

    def fit(self, X, y=None):
        self.tangent_spaces_ = []
        for low, high in self.bands:
            ts = TangentSpace()
            ts.fit(self._band_covariances(X, low, high), y)
            self.tangent_spaces_.append(ts)
        return self

    def transform(self, X):
        feats = [
            ts.transform(self._band_covariances(X, low, high))
            for (low, high), ts in zip(self.bands, self.tangent_spaces_)
        ]
        return np.concatenate(feats, axis=1)


class Flatten(BaseEstimator, TransformerMixin):
    """Flatten (n, channels, samples) windows into (n, channels * samples)."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return np.asarray(X, dtype=np.float32).reshape(len(X), -1)

    def __sklearn_is_fitted__(self):
        # Stateless transformer.
        return True
