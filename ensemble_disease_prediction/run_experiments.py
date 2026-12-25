#!/usr/bin/env python3
"""
Run the full comparative study, then build all tables and figures.

Usage
-----
    python run_experiments.py                 # all datasets, all models
    python run_experiments.py --datasets D02 D09 --models "Random Forest" XGBoost
    python run_experiments.py --analyse-only  # rebuild tables/figures from CSVs
    python run_experiments.py --fresh         # delete previous results first
    python run_experiments.py --datasets D02 --models XGBoost --results-dir results_test

The run is resumable: (dataset, model) pairs already present in
results/fold_metrics.csv are skipped.
"""
import argparse
import shutil
import time
from pathlib import Path

from src.analysis import run_analysis
from src.datasets import LOADERS, load_d03, load_d04
from src.evaluate import evaluate_dataset

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datasets", nargs="*", default=list(LOADERS),
                    help="dataset ids (default: all)")
    ap.add_argument("--models", nargs="*", default=None,
                    help="model names (default: all 14)")
    ap.add_argument("--jobs", type=int, default=2, help="parallel outer folds")
    ap.add_argument("--no-sensitivity", action="store_true",
                    help="skip the sensitivity runs (D03 de-duplicated, D04 without time)")
    ap.add_argument("--analyse-only", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--results-dir", default=str(RESULTS),
                    help="where to write results (default: results/)")
    args = ap.parse_args()

    results = Path(args.results_dir)
    if args.fresh and results.exists():
        shutil.rmtree(results)

    if not args.analyse_only:
        t0 = time.perf_counter()
        bundles = [LOADERS[k]() for k in args.datasets]
        if not args.no_sensitivity and "D03" in args.datasets:
            bundles.append(load_d03(deduplicate=True))     # duplicates removed
        if not args.no_sensitivity and "D04" in args.datasets:
            bundles.append(load_d04(drop_time=True))       # leakage-prone feature removed
        for b in bundles:
            print(f"\n=== {b.key}: {b.name}  ({len(b.y)} x {b.X.shape[1]}) ===",
                  flush=True)
            evaluate_dataset(b, results, models=args.models, n_jobs=args.jobs)
        print(f"\nTotal experiment time: {(time.perf_counter() - t0) / 60:.1f} min")

    run_analysis(results)


if __name__ == "__main__":
    main()
