"""Global stratified-split benchmark (Table IV of the paper).

Usage:
    python scripts/benchmark.py --data-root data/ --models fb_ts_svm fb_ts_logreg
"""

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nibras import ALL_MODELS, MODEL_NAMES, evaluate_global, load_dataset  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data-root", required=True, type=Path)
    p.add_argument("--models", nargs="+", default=ALL_MODELS, choices=ALL_MODELS)
    p.add_argument("--test-size", type=float, default=0.25)
    p.add_argument("--no-tune", action="store_true",
                   help="use fixed hyperparameters instead of 5-fold CV")
    p.add_argument("--out", type=Path, default=Path("results/benchmark.csv"))
    args = p.parse_args()

    dataset = load_dataset(args.data_root)
    print(dataset.summary(), "\n")

    rows = []
    header = f"{'Model':<22}{'Acc':>7}{'Prec':>7}{'Rec':>7}{'F1':>7}{'Inf (ms)':>10}"
    print(header)
    print("-" * len(header))
    for name in args.models:
        s = evaluate_global(dataset, name, test_size=args.test_size, tune=not args.no_tune)
        print(f"{MODEL_NAMES[name]:<22}{s.accuracy:>7.3f}{s.precision:>7.3f}"
              f"{s.recall:>7.3f}{s.f1:>7.3f}{s.inference_ms:>10.3f}")
        rows.append({"model": name, **s.as_dict()})

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nSaved to {args.out}")


if __name__ == "__main__":
    main()
