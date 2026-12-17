"""Evaluation protocols: global stratified split and leave-one-subject-out
(LOSO) with per-subject calibration."""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass

import numpy as np
from sklearn.base import clone
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder

from .config import RANDOM_STATE
from .data import EEGDataset
from .models import build_model


@dataclass
class Scores:
    accuracy: float
    precision: float
    recall: float
    f1: float
    inference_ms: float

    def as_dict(self):
        return asdict(self)


def _timed_predict(model, X):
    """Predict and return the classifier forward-pass time per window in ms.

    For a Pipeline, feature extraction runs first and is excluded from the
    timing, so the number reflects the classifier alone.
    """
    if isinstance(model, Pipeline):
        X = model[:-1].transform(X)
        model = model[-1]
    start = time.perf_counter()
    y_pred = model.predict(X)
    return y_pred, (time.perf_counter() - start) / len(X) * 1000


def score(model, X_test, y_test) -> Scores:
    y_pred, ms = _timed_predict(model, X_test)
    return Scores(
        accuracy=accuracy_score(y_test, y_pred),
        precision=precision_score(y_test, y_pred, average="macro", zero_division=0),
        recall=recall_score(y_test, y_pred, average="macro", zero_division=0),
        f1=f1_score(y_test, y_pred, average="macro", zero_division=0),
        inference_ms=ms,
    )


def evaluate_global(dataset: EEGDataset, model_name: str, test_size: float = 0.25,
                    tune: bool = True, random_state: int = RANDOM_STATE) -> Scores:
    """Stratified split over all windows. Participants appear in both the
    training and test sets; see the paper for why this protocol was used."""
    y = LabelEncoder().fit_transform(dataset.y)
    X_tr, X_te, y_tr, y_te = train_test_split(
        dataset.X, y, test_size=test_size, stratify=y, random_state=random_state)
    model = build_model(model_name, tune=tune).fit(X_tr, y_tr)
    return score(model, X_te, y_te)


def evaluate_loso(dataset: EEGDataset, model_name: str = "fb_ts_svm",
                  calibration_ratio: float = 0.5, tune: bool = False,
                  random_state: int = RANDOM_STATE) -> dict[str, Scores]:
    """Leave-one-subject-out evaluation with optional calibration.

    For each held-out participant, the model is trained on every other
    participant plus ``calibration_ratio`` of the held-out participant's
    windows, and tested on the rest of that participant's windows. With
    ``calibration_ratio=0`` the model is tested on all of the held-out
    participant's windows. Each participant recorded at most four of the
    eight actions, so each fold is scored on that participant's classes.
    """
    y = LabelEncoder().fit_transform(dataset.y)
    results = {}

    for subject in np.unique(dataset.subjects):
        held_out = dataset.subjects == subject
        X_pop, y_pop = dataset.X[~held_out], y[~held_out]
        X_sub, y_sub = dataset.X[held_out], y[held_out]

        if calibration_ratio > 0:
            X_cal, X_test, y_cal, y_test = train_test_split(
                X_sub, y_sub, train_size=calibration_ratio, stratify=y_sub,
                random_state=random_state)
            X_train = np.concatenate([X_pop, X_cal])
            y_train = np.concatenate([y_pop, y_cal])
        else:
            X_train, y_train, X_test, y_test = X_pop, y_pop, X_sub, y_sub

        model = clone(build_model(model_name, tune=tune))
        if isinstance(model, Pipeline) and "features" in model.named_steps:
            # Tangent-space reference points come from the population only;
            # calibration windows update the scaler and the classifier.
            features = model.named_steps["features"].fit(X_pop, y_pop)
            rest = model[1:]
            rest.fit(features.transform(X_train), y_train)
            results[subject] = score(rest, features.transform(X_test), y_test)
        else:
            model.fit(X_train, y_train)
            results[subject] = score(model, X_test, y_test)

    return results


def summarise(results: dict[str, Scores]) -> dict[str, tuple[float, float]]:
    """Mean and standard deviation of each metric across LOSO folds."""
    table = np.array([[s.accuracy, s.precision, s.recall, s.f1, s.inference_ms]
                      for s in results.values()])
    keys = ["accuracy", "precision", "recall", "f1", "inference_ms"]
    return {k: (table[:, i].mean(), table[:, i].std()) for i, k in enumerate(keys)}
