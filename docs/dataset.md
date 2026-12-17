# Dataset

The recordings are not distributed with this repository. This page documents the collection protocol and file format so the code can be run on similar data.

## Hardware

| Item | Value |
|---|---|
| Headset | Emotiv EPOC X (saline sensors, wireless) |
| Channels | 14: AF3, F7, F3, FC5, T7, P7, O1, O2, P8, T8, FC6, F4, F8, AF4 |
| Placement | International 10-20 system |
| Sampling rate | 256 Hz |
| Acquisition software | EmotivPRO, exported to CSV |

![Emotiv EPOC X headset and electrode placement](figures/headset.jpg)

The EPOC X was chosen over cheaper consumer headbands because eight-class motor imagery needs spatial coverage over motor and orofacial areas, and 1 to 5 channel devices do not provide it. It also sets up in minutes without gel, which made it practical to record many volunteers.

## Participants and protocol

- 11 healthy volunteers.
- Each volunteer recorded four of the eight actions, to limit fatigue and session length.
- Before each recording the moderator told the volunteer which single action to imagine for the whole recording.
- The moderator cued each trial and inserted a marker at the cue. A trial spoiled by movement or signal loss was followed by a "Fail" marker, and the preceding window was discarded.
- The moderator watched signal quality in EmotivPRO and adjusted the headset when needed.
- Each volunteer contributed at least 50 trials per action. After quality control the dataset holds 1,716 windows.

## Actions

| Action | Marker code | Letter | Main cortical area |
|---|---|---|---|
| Right hand grasp | 9 | E | left motor cortex, hand area |
| Left hand grasp | 23 | T | right motor cortex, hand area |
| Foot dorsiflexion | 82 | A | medial motor cortex, foot area |
| Knee extension | 5 | O | medial motor cortex, leg area |
| Shoulder shrug | 25 | I | motor cortex, shoulder area |
| Eyebrow raise | 24 | N | lateral motor cortex, face area |
| Lip purse | 7 | S | lateral motor cortex, face area |
| Jaw clench | 2 | R | lateral motor cortex, face area |
| Fail (discard previous trial) | 1 | | |

Brain-region illustrations for each action are in [figures/brain_regions](figures/brain_regions).

## Windowing

Each window covers 2 s before the cue and 3 s after it, so the full imagined movement and the signal around it fall inside the window. A window is 14 channels × 1280 samples.

## File layout

```
data/
  p1/
    p1_rg_1.csv      # participant 1, right hand grasp, session 1
    p1_lg_1.csv
  p2/
    ...
```

Participant folders use anonymous IDs. Each CSV is a standard EmotivPRO export: one metadata line, then a header row containing `EEG.AF3` ... `EEG.AF4` and `MarkerValueInt`. `nibras.data.load_dataset` reads this layout directly.
