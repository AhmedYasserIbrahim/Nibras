# Nibras

**A non-invasive EEG brain–computer interface for assistive communication in non-verbal individuals.**

Nibras decodes imagined movements from a 14-channel consumer EEG headset and turns them into text and speech. Each of eight motor-imagery actions maps to one of the eight most frequent letters in English. A small local language model completes and corrects the resulting letter sequence. The system needs no visual stimulus and no physical movement, so it remains usable for people who cannot see a flashing speller or control their muscles.

Published at the 2026 IEEE International Conference on AI and Data Analytics (ICAD 2026), Boston, oral presentation. [IEEE Xplore](https://ieeexplore.ieee.org/document/11691955)

![Nibras pipeline](docs/figures/pipeline.png)

## Results

The filter-bank Riemannian tangent-space model with an SVM classifier reached **92.8% accuracy** on eight motor-imagery classes, with a classifier inference time of **0.29 ms per window**.

### Global stratified split (Table IV)

| Model | Accuracy | Precision | Recall | Macro F1 | Inference (ms) |
|---|---|---|---|---|---|
| Logistic regression | 0.301 | 0.312 | 0.311 | 0.312 | 0.079 |
| XGBoost | 0.501 | 0.523 | 0.512 | 0.513 | 0.043 |
| EEGNet | 0.338 | 0.440 | 0.345 | 0.354 | 1.659 |
| EEG-TCNet | 0.284 | 0.376 | 0.315 | 0.274 | 1.151 |
| FB Riemann TS + LR | 0.830 | 0.835 | 0.831 | 0.831 | 0.003 |
| **FB Riemann TS + SVM** | **0.928** | **0.932** | **0.925** | **0.927** | 0.294 |

Inference time is the classifier forward pass per window and excludes feature extraction.

<img src="docs/figures/performance_tradeoff.png" width="560" alt="Macro F1 against inference time for the six classifiers">

### Cross-subject generalisation with calibration (Table V)

Leave-one-subject-out: the model is trained on all other participants plus a fraction of the held-out participant's windows, then tested on the rest of that participant's windows.

| Calibration | Model | Accuracy | Precision | Recall | Macro F1 |
|---|---|---|---|---|---|
| 0% | FB Riemann TS + LR | 0.124 | 0.197 | 0.061 | 0.070 |
| 0% | FB Riemann TS + SVM | 0.090 | 0.117 | 0.048 | 0.042 |
| 25% | FB Riemann TS + LR | 0.668 | 0.413 | 0.373 | 0.387 |
| 25% | FB Riemann TS + SVM | 0.813 | 0.679 | 0.647 | 0.649 |
| 50% | FB Riemann TS + LR | 0.773 | 0.542 | 0.516 | 0.525 |
| 50% | FB Riemann TS + SVM | 0.925 | 0.909 | 0.899 | 0.899 |

Neither model generalises to an unseen user without calibration. With 50% of a new user's data for calibration, the SVM recovers a macro F1 of 0.90. This matches the usual deployment pattern for assistive BCIs: pretrain on a population, then calibrate per user.

## Method

**Data collection.** 11 healthy volunteers wore an Emotiv EPOC X (14 channels, 10-20 placement, 256 Hz). Each volunteer recorded four of the eight actions, with at least 50 trials per action. A moderator gave the cue and marked failed trials during recording. After quality control the dataset contains 1,716 labelled windows. See [docs/dataset.md](docs/dataset.md).

**Windows.** Each window is 5 s long: 2 s before the cue and 3 s after it (14 × 1280 samples).

**Features.** Each window is de-meaned and band-pass filtered into four bands: μ (8–12 Hz), low β (13–20 Hz), high β (20–30 Hz) and θ (4–7 Hz). An OAS-shrunk covariance matrix is estimated per band and projected onto the Riemannian tangent space. The four band vectors are concatenated (420 features) and standardised.

**Classifiers.** Six models were compared under the same split: logistic regression and XGBoost on flattened raw windows, EEGNet and EEG-TCNet on raw windows, and logistic regression and an RBF SVM on the filter-bank tangent-space features.

**Letters and words.** Predicted actions map to letters as follows:

| Action | Letter | Action | Letter |
|---|---|---|---|
| Right hand grasp | E | Shoulder shrug | I |
| Left hand grasp | T | Eyebrow raise | N |
| Foot dorsiflexion | A | Lip purse | S |
| Knee extension | O | Jaw clench | R |

A few-shot prompted Qwen2-0.5B-Instruct model running on CPU turns the eight-letter sequence into the intended word (for example `NITE` → `NIGHT`, `ASSISTAN` → `ASSISTANT`). A text-to-speech stage then speaks the result.

## Repository structure

```
nibras/                 Python package
  config.py             channels, marker codes, filter bank, action-to-letter map
  data.py               EmotivPRO CSV loading and cue-locked windowing
  features.py           filter-bank Riemannian tangent-space transformer
  models.py             the six benchmarked classifiers
  deep.py               EEGNet and EEG-TCNet (TensorFlow)
  evaluation.py         global split and LOSO-with-calibration protocols
  speller.py            action-to-letter mapping and LLM word completion
scripts/
  benchmark.py          reproduces Table IV
  loso.py               reproduces Table V
  complete_word.py      word completion demo
notebooks/              the experiment notebooks behind the paper
docs/                   dataset description, design notes, figures
tests/                  tests on synthetic EEG
```

## Usage

```bash
git clone https://github.com/AhmedYasserIbrahim/Nibras.git
cd Nibras
pip install -r requirements.txt
```

Arrange recordings as one folder per participant, each holding EmotivPRO CSV exports:

```
data/
  p1/  p1_rg_1.csv  p1_lg_1.csv  ...
  p2/  ...
```

Run the experiments:

```bash
python scripts/benchmark.py --data-root data/                         # Table IV
python scripts/loso.py --data-root data/ --calibration 0 0.25 0.5     # Table V
python scripts/complete_word.py NITE STORI ASSISTAN                   # word completion
```

Use the package directly:

```python
from nibras import load_dataset, evaluate_global, evaluate_loso, summarise

data = load_dataset("data/")
print(evaluate_global(data, "fb_ts_svm"))
print(summarise(evaluate_loso(data, "fb_ts_svm", calibration_ratio=0.5)))
```

Run the tests with `pytest tests/`. They use synthetic EEG, so they run without the dataset.

## Data availability

The EEG recordings are not included. They were collected from volunteers for this study and are withheld to protect participant privacy.

## Citation

```bibtex
@inproceedings{ibrahim2026nibras,
  title     = {Nibras: A Non-Invasive {EEG} Brain--Computer Interface for Assistive Communication in Non-Verbal Individuals},
  author    = {Ibrahim, Ahmed and Ghazi, Tareq and Houri, Anas and Nagoudi, ElMoatez Billah},
  booktitle = {2026 IEEE International Conference on AI and Data Analytics (ICAD)},
  address   = {Boston, MA, USA},
  year      = {2026},
  url       = {https://ieeexplore.ieee.org/document/11691955}
}
```

## Authors

Ahmed Ibrahim, Tareq Ghazi and Anas Houri, Prince Sultan University, Riyadh. Supervised by Dr. ElMoatez Billah Nagoudi.

## License

MIT. See [LICENSE](LICENSE).
