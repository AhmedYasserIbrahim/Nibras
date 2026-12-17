"""Smoke tests on synthetic EEG. Run with: pytest tests/"""

import numpy as np
import pandas as pd
import pytest

from nibras.config import ACTION_TO_LETTER, EEG_CHANNELS, MARKER_COLUMN, SAMPLING_RATE
from nibras.data import EEGDataset, load_dataset, segment_recording
from nibras.evaluation import evaluate_global, evaluate_loso, summarise
from nibras.features import FilterBankTangentSpace
from nibras.speller import actions_to_letters

N_CH = len(EEG_CHANNELS)
N_T = 5 * SAMPLING_RATE


def synthetic_dataset(n_subjects=4, per_class=12, classes=("Right Hand Grasp",
                      "Left Hand Grasp", "Jaw Clench"), seed=0):
    """Each class gets a distinct spatial covariance so it is separable."""
    rng = np.random.default_rng(seed)
    mixing = {c: rng.normal(size=(N_CH, N_CH)) for c in classes}
    X, y, s = [], [], []
    for subj in range(n_subjects):
        for c in classes:
            for _ in range(per_class):
                X.append(mixing[c] @ rng.normal(size=(N_CH, N_T)))
                y.append(c)
                s.append(f"p{subj + 1}")
    return EEGDataset(np.asarray(X, dtype=np.float32), np.asarray(y), np.asarray(s))


def test_feature_shape():
    ds = synthetic_dataset(n_subjects=1, per_class=6)
    feats = FilterBankTangentSpace().fit(ds.X, ds.y).transform(ds.X)
    assert feats.shape == (len(ds), 4 * N_CH * (N_CH + 1) // 2)


@pytest.mark.parametrize("model", ["logreg", "fb_ts_logreg", "fb_ts_svm"])
def test_global_split_runs(model):
    scores = evaluate_global(synthetic_dataset(), model, tune=False)
    assert 0.0 <= scores.accuracy <= 1.0
    if model.startswith("fb_ts"):
        assert scores.accuracy > 0.9


@pytest.mark.parametrize("ratio", [0.0, 0.5])
def test_loso_runs(ratio):
    results = evaluate_loso(synthetic_dataset(), "fb_ts_svm", calibration_ratio=ratio)
    assert set(results) == {"p1", "p2", "p3", "p4"}
    assert summarise(results)["accuracy"][0] > 0.8


def test_segmentation_and_fail_marker():
    n = 30 * SAMPLING_RATE
    df = pd.DataFrame(np.zeros((n, N_CH)), columns=EEG_CHANNELS)
    df["label"] = None
    df.loc[5 * SAMPLING_RATE, "label"] = "Right Hand Grasp"
    df.loc[12 * SAMPLING_RATE, "label"] = "Jaw Clench"
    df.loc[13 * SAMPLING_RATE, "label"] = "Fail"   # discards the Jaw Clench window
    df.loc[20 * SAMPLING_RATE, "label"] = "Lip Purse"
    windows, labels = segment_recording(df)
    assert labels == ["Right Hand Grasp", "Lip Purse"]
    assert windows[0].shape == (N_CH, N_T)


def test_load_dataset(tmp_path):
    rng = np.random.default_rng(1)
    n = 20 * SAMPLING_RATE
    df = pd.DataFrame(rng.normal(size=(n, N_CH)), columns=EEG_CHANNELS)
    df[MARKER_COLUMN] = np.nan
    df.loc[5 * SAMPLING_RATE, MARKER_COLUMN] = 9    # Right Hand Grasp
    df.loc[12 * SAMPLING_RATE, MARKER_COLUMN] = 2   # Jaw Clench
    (tmp_path / "p1").mkdir()
    path = tmp_path / "p1" / "p1_rg_1.csv"
    path.write_text("metadata line\n")
    df.to_csv(path, mode="a", index=False)
    ds = load_dataset(tmp_path)
    assert ds.X.shape == (2, N_CH, N_T)
    assert list(ds.subjects) == ["p1", "p1"]


def test_letter_mapping():
    assert len(set(ACTION_TO_LETTER.values())) == 8
    assert actions_to_letters(["Eyebrow Raise", "Foot Dorsiflexion"]) == "NA"
