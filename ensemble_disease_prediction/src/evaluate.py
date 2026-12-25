"""
Nested cross-validation runner.

Protocol (per dataset, per model)
---------------------------------
* Outer loop: stratified 5-fold CV (shuffled, fixed seed) -> unbiased estimate.
* Inner loop: stratified 3-fold GridSearchCV on the outer-training part only,
  optimising macro-F1 (robust to the class imbalance present in D04/D06/D09).
* Preprocessing is part of the pipeline, so it is re-fitted inside every fold.
* For every outer test fold we store accuracy, precision, recall, F1, ROC-AUC,
  training time, the selected hyper-parameters and the out-of-fold predictions
  (used for pooled confusion matrices).

Results are appended to CSV files so an interrupted run can be resumed.
"""
from __future__ import annotations

import json
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.base import clone
from sklearn.metrics import (accuracy_score, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold

from .models import SEED, build_pipeline, get_models

warnings.filterwarnings("ignore")

OUTER_FOLDS = 5
INNER_FOLDS = 3


def _scores(y_true, y_pred, proba, n_classes):
    avg = "binary" if n_classes == 2 else "macro"
    out = {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, average=avg, zero_division=0),
        "recall": recall_score(y_true, y_pred, average=avg, zero_division=0),
        "f1": f1_score(y_true, y_pred, average=avg, zero_division=0),
    }
    try:
        if n_classes == 2:
            out["roc_auc"] = roc_auc_score(y_true, proba[:, 1])
        else:
            out["roc_auc"] = roc_auc_score(y_true, proba, multi_class="ovr",
                                           average="macro", labels=np.arange(n_classes))
    except ValueError:
        out["roc_auc"] = np.nan
    return out


def _run_fold(fold, train_idx, test_idx, bundle, name, estimator, grid):
    X, y = bundle.X, bundle.y
    pipe = build_pipeline(clone(estimator), X, bundle.categorical)
    Xtr, Xte, ytr, yte = X.iloc[train_idx], X.iloc[test_idx], y[train_idx], y[test_idx]
    t0 = time.perf_counter()
    if grid:
        search = GridSearchCV(pipe, {f"clf__{k}": v for k, v in grid.items()},
                              cv=StratifiedKFold(INNER_FOLDS, shuffle=True,
                                                 random_state=SEED),
                              scoring="f1_macro", n_jobs=1, refit=True)
        search.fit(Xtr, ytr)
        model = search.best_estimator_
        best = {k.replace("clf__", ""): v for k, v in search.best_params_.items()}
    else:
        model = pipe.fit(Xtr, ytr)
        best = {}
    fit_time = time.perf_counter() - t0
    y_pred = model.predict(Xte)
    proba = model.predict_proba(Xte)
    row = {"dataset": bundle.key, "model": name, "fold": fold,
           "fit_time_s": fit_time, "best_params": json.dumps(best, default=str)}
    row.update(_scores(yte, y_pred, proba, bundle.n_classes))
    oof = pd.DataFrame({"dataset": bundle.key, "model": name, "fold": fold,
                        "index": test_idx, "y_true": yte, "y_pred": y_pred})
    return row, oof


def evaluate_dataset(bundle, results_dir: Path, models=None, n_jobs: int = 2,
                     verbose: bool = True):
    results_dir.mkdir(parents=True, exist_ok=True)
    fold_csv = results_dir / "fold_metrics.csv"
    oof_csv = results_dir / "oof_predictions.csv"
    done = set()
    if fold_csv.exists():
        prev = pd.read_csv(fold_csv)
        done = set(zip(prev.dataset, prev.model))

    zoo = get_models(bundle.n_classes)
    names = models or list(zoo)
    outer = StratifiedKFold(OUTER_FOLDS, shuffle=True, random_state=SEED)
    splits = list(outer.split(bundle.X, bundle.y))

    for name in names:
        if (bundle.key, name) in done:
            continue
        est, grid = zoo[name]
        t0 = time.perf_counter()
        out = Parallel(n_jobs=n_jobs)(
            delayed(_run_fold)(f, tr, te, bundle, name, est, grid)
            for f, (tr, te) in enumerate(splits))
        rows = pd.DataFrame([o[0] for o in out])
        oofs = pd.concat([o[1] for o in out])
        rows.to_csv(fold_csv, mode="a", header=not fold_csv.exists(), index=False)
        oofs.to_csv(oof_csv, mode="a", header=not oof_csv.exists(), index=False)
        if verbose:
            print(f"[{bundle.key}] {name:<22s} acc={rows.accuracy.mean():.3f} "
                  f"f1={rows.f1.mean():.3f} auc={rows.roc_auc.mean():.3f} "
                  f"({time.perf_counter() - t0:.0f}s)", flush=True)
