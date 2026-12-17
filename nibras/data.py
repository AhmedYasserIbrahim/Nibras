"""Loading Emotiv recordings and segmenting them into labelled windows.

Expected layout (one folder per anonymised participant)::

    data_root/
        p1/
            p1_rg_1.csv
            p1_lg_1.csv
            ...
        p2/
            ...

Each CSV is an EmotivPRO export: one metadata line, then a header row that
includes the 14 EEG channels and ``MarkerValueInt``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .config import (
    EEG_CHANNELS,
    FAIL_LABEL,
    MARKER_COLUMN,
    MARKER_TO_ACTION,
    POST_CUE_SECONDS,
    PRE_CUE_SECONDS,
    SAMPLING_RATE,
)


@dataclass
class EEGDataset:
    """Windowed dataset.

    X: array of shape (n_windows, n_channels, n_samples)
    y: action label per window
    subjects: participant ID per window
    """

    X: np.ndarray
    y: np.ndarray
    subjects: np.ndarray

    def __len__(self) -> int:
        return len(self.y)

    def summary(self) -> str:
        actions, counts = np.unique(self.y, return_counts=True)
        lines = [
            f"{len(self)} windows, {len(np.unique(self.subjects))} participants, "
            f"window shape {self.X.shape[1:]}"
        ]
        lines += [f"  {a}: {c}" for a, c in zip(actions, counts)]
        return "\n".join(lines)


def read_recording(path: str | Path) -> pd.DataFrame:
    """Read one EmotivPRO CSV export and attach action labels."""
    df = pd.read_csv(path, skiprows=1, usecols=EEG_CHANNELS + [MARKER_COLUMN])
    df["label"] = df[MARKER_COLUMN].map(MARKER_TO_ACTION)
    return df.drop(columns=[MARKER_COLUMN])


def segment_recording(
    df: pd.DataFrame,
    sampling_rate: int = SAMPLING_RATE,
    pre_seconds: float = PRE_CUE_SECONDS,
    post_seconds: float = POST_CUE_SECONDS,
) -> tuple[list[np.ndarray], list[str]]:
    """Cut a continuous recording into windows around each cue marker.

    A "Fail" marker discards the window created by the previous cue.
    Windows that would run past either end of the recording are skipped.
    """
    pre = int(pre_seconds * sampling_rate)
    post = int(post_seconds * sampling_rate)
    signal = df[EEG_CHANNELS].to_numpy(dtype=np.float32)

    windows: list[np.ndarray] = []
    labels: list[str] = []

    for idx in df.index[df["label"].notna()]:
        label = df.at[idx, "label"]
        if label == FAIL_LABEL:
            if windows:
                windows.pop()
                labels.pop()
            continue
        start, end = idx - pre, idx + post
        if start < 0 or end >= len(df):
            continue
        windows.append(signal[start:end].T)  # (channels, samples)
        labels.append(label)

    return windows, labels


def load_dataset(data_root: str | Path, **window_kwargs) -> EEGDataset:
    """Load every recording under ``data_root`` and return all windows."""
    data_root = Path(data_root)
    paths = sorted(data_root.glob("*/*.csv"))
    if not paths:
        raise FileNotFoundError(f"No CSV recordings found under {data_root}")

    X, y, subjects = [], [], []
    for path in paths:
        windows, labels = segment_recording(read_recording(path), **window_kwargs)
        X.extend(windows)
        y.extend(labels)
        subjects.extend([path.parent.name] * len(labels))

    return EEGDataset(np.stack(X), np.asarray(y), np.asarray(subjects))
