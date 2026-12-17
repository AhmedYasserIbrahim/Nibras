"""Leave-one-subject-out evaluation with calibration (Table V of the paper).

Usage:
    python scripts/loso.py --data-root data/ --models fb_ts_svm fb_ts_logreg \
        --calibration 0 0.25 0.5
"""

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nibras import MODEL_NAMES, evaluate_loso, load_dataset, summarise  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data-root", required=True, type=Path)
    p.add_argument("--models", nargs="+", default=["fb_ts_logreg", "fb_ts_svm"])
    p.add_argument("--calibration", nargs="+", type=float, default=[0.0, 0.25, 0.5])
    p.add_argument("--tune", action="store_true",
                   help="select hyperparameters with 5-fold CV in every fold")
    p.add_argument("--out", type=Path, default=Path("results/loso.csv"))
    args = p.parse_args()

    dataset = load_dataset(args.data_root)
    print(dataset.summary(), "\n")

    rows = []
    for ratio in args.calibration:
        for name in args.models:
            per_subject = evaluate_loso(dataset, name, calibration_ratio=ratio,
                                        tune=args.tune)
            summary = summarise(per_subject)
            acc, f1 = summary["accuracy"], summary["f1"]
            print(f"LOSO {ratio:>4.0%} calibration | {MODEL_NAMES[name]:<20} "
                  f"Acc {acc[0]:.3f} ± {acc[1]:.3f}   F1 {f1[0]:.3f} ± {f1[1]:.3f}")
            for subject, s in per_subject.items():
                rows.append({"calibration": ratio, "model": name,
                             "subject": subject, **s.as_dict()})

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nPer-subject results saved to {args.out}")


if __name__ == "__main__":
    main()
