"""Model definitions for the six benchmarked classifiers.

Classical models are scikit-learn pipelines that take raw windows of shape
(n, channels, samples). The two CNNs live in ``nibras.deep`` because they
need TensorFlow.
"""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .config import RANDOM_STATE
from .features import FilterBankTangentSpace, Flatten

CLASSICAL_MODELS = ["logreg", "xgboost", "fb_ts_logreg", "fb_ts_svm"]
DEEP_MODELS = ["eegnet", "eeg_tcnet"]
ALL_MODELS = CLASSICAL_MODELS + DEEP_MODELS

MODEL_NAMES = {
    "logreg": "Logistic Regression",
    "xgboost": "XGBoost",
    "eegnet": "EEGNet",
    "eeg_tcnet": "EEG-TCNet",
    "fb_ts_logreg": "FB Riemann TS + LR",
    "fb_ts_svm": "FB Riemann TS + SVM",
}


def _cv():
    return StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)


def build_model(name: str, tune: bool = True):
    """Return an unfitted estimator.

    tune=True selects C (and kernel/gamma for the SVM) with 5-fold CV on the
    training data, as in the global benchmark. tune=False uses fixed
    settings (L2 logistic regression with C=1, RBF SVM with C=1 and
    gamma="scale"), as in the LOSO calibration experiments.
    """
    if name == "logreg":
        return Pipeline([
            ("flatten", Flatten()),
            ("scale", StandardScaler()),
            ("clf", LogisticRegression(max_iter=2000, class_weight="balanced",
                                       random_state=RANDOM_STATE)),
        ])

    if name == "xgboost":
        from xgboost import XGBClassifier
        return Pipeline([
            ("flatten", Flatten()),
            ("clf", XGBClassifier(
                n_estimators=200, max_depth=5, learning_rate=0.08,
                subsample=0.8, colsample_bytree=0.8, tree_method="hist",
                eval_metric="mlogloss", random_state=RANDOM_STATE,
            )),
        ])

    if name == "fb_ts_logreg":
        clf = LogisticRegression(max_iter=3000, class_weight="balanced",
                                 random_state=RANDOM_STATE)
        if tune:
            clf = GridSearchCV(clf, {"C": np.logspace(-2, 2, 7)}, cv=_cv())
        return Pipeline([
            ("features", FilterBankTangentSpace()),
            ("scale", StandardScaler()),
            ("clf", clf),
        ])

    if name == "fb_ts_svm":
        clf = SVC(kernel="rbf", C=1.0, gamma="scale", class_weight="balanced")
        if tune:
            grid = [
                {"kernel": ["linear"], "C": np.logspace(-2, 2, 7)},
                {"kernel": ["rbf"], "C": np.logspace(-2, 2, 7),
                 "gamma": np.logspace(-3, 1, 5)},
            ]
            clf = GridSearchCV(clf, grid, cv=_cv())
        return Pipeline([
            ("features", FilterBankTangentSpace()),
            ("scale", StandardScaler()),
            ("clf", clf),
        ])

    if name in DEEP_MODELS:
        from .deep import KerasEEGClassifier
        return KerasEEGClassifier(architecture=name)

    raise ValueError(f"Unknown model '{name}'. Choose from {ALL_MODELS}.")
