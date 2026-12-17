"""Constants shared across the Nibras pipeline."""

# Emotiv EPOC X: 14 channels, 10-20 placement, 256 Hz.
SAMPLING_RATE = 256

EEG_CHANNELS = [
    "EEG.AF3", "EEG.F7", "EEG.F3", "EEG.FC5", "EEG.T7", "EEG.P7", "EEG.O1",
    "EEG.O2", "EEG.P8", "EEG.T8", "EEG.FC6", "EEG.F4", "EEG.F8", "EEG.AF4",
]

MARKER_COLUMN = "MarkerValueInt"

# Marker codes written by the session moderator during recording.
# Code 1 ("Fail") marks the preceding trial as unusable.
MARKER_TO_ACTION = {
    9: "Right Hand Grasp",
    23: "Left Hand Grasp",
    82: "Foot Dorsiflexion",
    5: "Knee Extension",
    25: "Shoulder Shrug",
    24: "Eyebrow Raise",
    7: "Lip Purse",
    2: "Jaw Clench",
    1: "Fail",
}
FAIL_LABEL = "Fail"

ACTIONS = [a for a in MARKER_TO_ACTION.values() if a != FAIL_LABEL]

# Each window spans 2 s before the cue and 3 s after it (5 s, 1280 samples).
PRE_CUE_SECONDS = 2
POST_CUE_SECONDS = 3

# Filter bank used for the Riemannian tangent-space features (Hz).
FILTER_BANK = [
    (8, 12),   # mu
    (13, 20),  # low beta
    (20, 30),  # high beta
    (4, 7),    # theta
]

# Motor-imagery action to letter mapping (Table II of the ICAD 2026 paper).
# The eight letters are the most frequent letters in written English.
ACTION_TO_LETTER = {
    "Right Hand Grasp": "E",
    "Left Hand Grasp": "T",
    "Foot Dorsiflexion": "A",
    "Knee Extension": "O",
    "Shoulder Shrug": "I",
    "Eyebrow Raise": "N",
    "Lip Purse": "S",
    "Jaw Clench": "R",
}

RANDOM_STATE = 42
