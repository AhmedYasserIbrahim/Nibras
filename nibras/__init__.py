"""Nibras: a non-invasive EEG brain-computer interface for assistive
communication, using motor imagery on a consumer-grade headset."""

from .config import ACTION_TO_LETTER, ACTIONS, EEG_CHANNELS, SAMPLING_RATE
from .data import EEGDataset, load_dataset
from .evaluation import evaluate_global, evaluate_loso, summarise
from .features import FilterBankTangentSpace
from .models import ALL_MODELS, MODEL_NAMES, build_model
from .speller import actions_to_letters

__version__ = "1.0.0"

__all__ = [
    "ACTION_TO_LETTER", "ACTIONS", "EEG_CHANNELS", "SAMPLING_RATE",
    "EEGDataset", "load_dataset", "evaluate_global", "evaluate_loso",
    "summarise", "FilterBankTangentSpace", "ALL_MODELS", "MODEL_NAMES",
    "build_model", "actions_to_letters",
]
