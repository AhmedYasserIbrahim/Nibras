# Design notes

Decisions made while building Nibras, and the evidence behind them.

## Minimal preprocessing

The initial plan was a conventional offline pipeline: 8–30 Hz band-pass, 50 Hz notch, ICA for ocular and muscle artefacts, and Artifact Subspace Reconstruction. The final system uses only per-window de-meaning and the filter bank, because:

- ICA needs manual or semi-automatic component review and does not run per window in real time.
- ASR needs a clean resting baseline per session, which adds setup time for users with severe disabilities.
- The filter-bank Riemannian features were already robust to the noise present in the recordings (92.8% accuracy on the global split).

Artefact-heavy trials were instead removed at recording time with the "Fail" marker.

## Letters instead of words

Mapping actions to words would limit the vocabulary to the number of classes. Mapping them to letters keeps the class count fixed at eight, and the language model described below recovers words that contain other letters. The eight letters (E, T, A, O, I, N, S, R) are the most frequent in written English, covering about 63% of letter occurrences (Table I of the paper).

## From spell-checkers to a language model

Letters arrive one at a time and each word is spoken as soon as it is complete, so correction has to work per word and within a few milliseconds. Five word-level spell-checkers were benchmarked first ([notebook](../notebooks/05_autocorrect_benchmark.ipynb)):

| Method | Time per word (short text) | Word accuracy (short text) | Accuracy on misspelled words only |
|---|---|---|---|
| autocorrect | 0.115 ms | 82.7% | 65.9% |
| pyspellchecker | 1.037 ms | 88.8% | 73.2% |
| SymSpell | 0.033 ms | 82.7% | 65.9% |
| Hunspell (spylls) | 4.500 ms | 83.7% | 48.8% |
| SymSpell + left-to-right context | 0.528 ms | 59.2% | 9.8% |

Spell-checkers assume the user knows the correct spelling and made a small typing error. Nibras output is different: letters outside the eight-letter set can never appear, so `NIGHT` arrives as something like `NITE`. Edit-distance correction cannot recover such words reliably. A few-shot prompted instruction-tuned model (Qwen2-0.5B-Instruct, about 1 GB, CPU) handles this case and replaced the spell-checker ([notebook](../notebooks/03_word_completion.ipynb)).

## Word-level correction

Sentence-level correction would be more accurate but would delay speech until the sentence ends and could change words that were already spoken. Correction therefore runs once per word, before text-to-speech.

## Evaluation protocol

Each volunteer recorded only four of the eight actions, so a subject-wise split cannot test all eight classes. The main benchmark therefore uses a stratified split in which volunteers appear in both training and test sets. Cross-subject performance is measured separately with leave-one-subject-out and 0%, 25% and 50% calibration. These two protocols answer different questions: how well the features separate the actions, and how much new-user data a deployed system needs.
