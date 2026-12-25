"""
Post-hoc analysis: summary tables, statistical tests and figures.

Reads results/fold_metrics.csv and results/oof_predictions.csv produced by
src/evaluate.py and writes:

results/tables/*.csv   - metric matrices, ranks, best counts, RPI, timings,
                         statistical tests, selected hyper-parameters
results/figures/*.png  - heatmaps, rank charts, critical-difference diagram,
                         confusion matrices, cost/accuracy trade-off, etc.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from scipy import stats
from sklearn.metrics import confusion_matrix

from .datasets import LOADERS, load_d03
from .models import FAMILY, MODEL_ORDER

METRICS = ["accuracy", "precision", "recall", "f1", "roc_auc"]
METRIC_LABEL = {"accuracy": "Accuracy", "precision": "Precision", "recall": "Recall",
                "f1": "F1-score", "roc_auc": "ROC-AUC"}
MAIN = list(LOADERS)                       # datasets used for ranking / tests

# ---- visual identity (validated categorical slots + neutral baseline) -------
FAM_COLOR = {"Baseline": "#9a9a9a", "Bagging": "#257de0", "Boosting": "#f47230",
             "Stacking": "#00b894", "Voting": "#f2a600"}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
BLUES = LinearSegmentedColormap.from_list(
    "seq_blue", ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac",
                 "#0e3d7e"])

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#bdbdbd",
    "axes.labelcolor": TEXT, "xtick.color": TEXT2, "ytick.color": TEXT2,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlecolor": TEXT,
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 110,
    "savefig.dpi": 200, "savefig.bbox": "tight",
})


def _save(fig, path):
    fig.savefig(path, facecolor="white")
    plt.close(fig)


# ============================================================================
# tables
# ============================================================================
def summarise(folds: pd.DataFrame) -> pd.DataFrame:
    g = folds.groupby(["dataset", "model"])
    mean = g[METRICS + ["fit_time_s"]].mean()
    std = g[METRICS].std().add_suffix("_std")
    return pd.concat([mean, std], axis=1).reset_index()


def metric_matrix(summary, metric, datasets=MAIN):
    m = summary.pivot(index="dataset", columns="model", values=metric)
    m = m.reindex(index=[d for d in datasets if d in m.index],
                  columns=[c for c in MODEL_ORDER if c in m.columns])
    return m


def ranks(matrix):
    """Rank models within each dataset (1 = best, ties averaged)."""
    return matrix.rank(axis=1, ascending=False, method="average")


def nemenyi_cd(k, n, alpha=0.05):
    q = stats.studentized_range.ppf(1 - alpha, k, np.inf) / np.sqrt(2)
    return q * np.sqrt(k * (k + 1) / (6.0 * n)), q


def holm(pvals):
    p = np.asarray(pvals)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0
    m = len(p)
    for i, idx in enumerate(order):
        running = max(running, (m - i) * p[idx])
        adj[idx] = min(1.0, running)
    return adj


def build_tables(folds, summary, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    summary.round(4).to_csv(out / "summary_long.csv", index=False)

    # dataset description
    bundles = [LOADERS[k]() for k in MAIN] + [load_d03(True)]
    pd.DataFrame([b.summary() for b in bundles]).to_csv(out / "datasets.csv", index=False)

    tabs = {}
    for m in METRICS:
        mat = metric_matrix(summary, m)
        mat.round(4).to_csv(out / f"matrix_{m}.csv")
        # mean +- std formatted table
        sd = metric_matrix(summary, m + "_std")
        fmt = mat.combine(sd, lambda a, b: a.map(lambda v: f"{v:.3f}") + " ± " +
                          b.map(lambda v: f"{v:.3f}"))
        fmt.to_csv(out / f"matrix_{m}_formatted.csv")
        tabs[m] = mat

    # average ranks + overall mean per metric
    rank_tab = pd.DataFrame({METRIC_LABEL[m]: ranks(tabs[m]).mean() for m in METRICS})
    rank_tab["Mean rank (all metrics)"] = rank_tab.mean(axis=1)
    rank_tab.insert(0, "Family", [FAMILY[i] for i in rank_tab.index])
    rank_tab = rank_tab.sort_values("Mean rank (all metrics)")
    rank_tab.round(2).to_csv(out / "average_ranks.csv")

    mean_tab = pd.DataFrame({METRIC_LABEL[m]: tabs[m].mean() for m in METRICS})
    mean_tab.insert(0, "Family", [FAMILY[i] for i in mean_tab.index])
    mean_tab = mean_tab.loc[rank_tab.index]
    mean_tab.round(4).to_csv(out / "mean_over_datasets.csv")

    # best-count tally (how many datasets each model wins, ties shared) - this
    # mirrors the "count of best performance" table of the reference article
    best = pd.DataFrame(0, index=tabs["accuracy"].columns, columns=[METRIC_LABEL[m] for m in METRICS])
    for m in METRICS:
        mat = tabs[m].round(4)
        for d, row in mat.iterrows():
            for model in row[row == row.max()].index:
                best.loc[model, METRIC_LABEL[m]] += 1
    best["Total"] = best.sum(axis=1)
    best = best.sort_values("Total", ascending=False)
    best.to_csv(out / "best_counts.csv")

    # relative percentage improvement over the single decision tree
    rpi = None
    if "Decision Tree" in tabs["f1"].columns:          # baseline may be absent in subset runs
        rpi = pd.DataFrame({METRIC_LABEL[m]: ((tabs[m].sub(tabs[m]["Decision Tree"], axis=0))
                                              .div(tabs[m]["Decision Tree"], axis=0) * 100).mean()
                            for m in METRICS}).drop(index="Decision Tree")
        rpi = rpi.sort_values("F1-score", ascending=False)
        rpi.round(2).to_csv(out / "rpi_vs_decision_tree.csv")

    # family level
    fam = mean_tab.groupby("Family")[[METRIC_LABEL[m] for m in METRICS]].mean()
    fam["Mean rank"] = rank_tab.groupby("Family")["Mean rank (all metrics)"].mean()
    fam.sort_values("Mean rank").round(4).to_csv(out / "family_summary.csv")

    # statistics: Friedman + Nemenyi CD + Wilcoxon(best vs rest, Holm)
    stat_rows, wil_rows = [], []
    for m in ["accuracy", "f1", "roc_auc"]:
        mat = tabs[m].dropna(axis=1)
        if mat.shape[1] < 3 or mat.shape[0] < 2:       # Friedman needs >= 3 models, >= 2 datasets
            print(f"[analysis] {m}: too few models/datasets for statistical tests - skipped")
            continue
        chi2, p = stats.friedmanchisquare(*[mat[c].values for c in mat.columns])
        k, n = mat.shape[1], mat.shape[0]
        cd, q = nemenyi_cd(k, n)
        avg = ranks(mat).mean()
        # Iman-Davenport correction (less conservative than raw Friedman)
        ff = (n - 1) * chi2 / (n * (k - 1) - chi2)
        p_ff = 1 - stats.f.cdf(ff, k - 1, (k - 1) * (n - 1))
        stat_rows.append({"metric": METRIC_LABEL[m], "datasets": n, "models": k,
                          "friedman_chi2": chi2, "friedman_p": p,
                          "iman_davenport_F": ff, "iman_davenport_p": p_ff,
                          "nemenyi_q0.05": q, "critical_difference": cd,
                          "best_model": avg.idxmin(), "best_avg_rank": avg.min()})
        top = avg.idxmin()
        others = [c for c in mat.columns if c != top]
        ps = []
        for c in others:
            diff = mat[top] - mat[c]
            if np.allclose(diff, 0):
                ps.append(1.0)
            else:
                ps.append(stats.wilcoxon(mat[top], mat[c], zero_method="zsplit").pvalue)
        for c, pr, pa in zip(others, ps, holm(ps)):
            wil_rows.append({"metric": METRIC_LABEL[m], "reference": top, "versus": c,
                             "mean_diff": (mat[top] - mat[c]).mean(), "p_raw": pr,
                             "p_holm": pa})
    pd.DataFrame(stat_rows).round(5).to_csv(out / "friedman_nemenyi.csv", index=False)
    pd.DataFrame(wil_rows).round(5).to_csv(out / "wilcoxon_best_vs_rest.csv", index=False)

    # training cost
    t = summary[summary.dataset.isin(MAIN)].groupby("model")["fit_time_s"].agg(["mean", "median", "max"])
    t = t.loc[[m for m in MODEL_ORDER if m in t.index]]
    t.round(2).to_csv(out / "fit_time_seconds.csv")

    # most frequently selected hyper-parameters (over all datasets x folds)
    hp = []
    for model, g in folds[folds.dataset.isin(MAIN)].groupby("model"):
        params = [json.loads(s) for s in g.best_params]
        if not params or not params[0]:
            continue
        for key in params[0]:
            cnt = Counter(str(p[key]) for p in params)
            val, c = cnt.most_common(1)[0]
            hp.append({"model": model, "parameter": key, "most_selected": val,
                       "share": f"{c}/{len(params)}",
                       "all_values": "; ".join(f"{v}:{n}" for v, n in cnt.most_common())})
    pd.DataFrame(hp).to_csv(out / "selected_hyperparameters.csv", index=False)

    # sensitivity: duplicated vs de-duplicated D03
    if {"D03", "D03u"} <= set(summary.dataset.values):
        s = summary[summary.dataset.isin(["D03", "D03u"])].pivot(
            index="model", columns="dataset", values="accuracy")
        s = s.loc[[m for m in MODEL_ORDER if m in s.index]]
        s["drop (pp)"] = (s["D03"] - s["D03u"]) * 100
        s.round(4).to_csv(out / "sensitivity_duplicates_D03.csv")
    if {"D04", "D04t"} <= set(summary.dataset.values):
        rows = []
        for metric in ["accuracy", "f1", "roc_auc"]:
            s = summary[summary.dataset.isin(["D04", "D04t"])].pivot(
                index="model", columns="dataset", values=metric)
            s.columns = [f"{metric} {c}" for c in s.columns]
            rows.append(s)
        s = pd.concat(rows, axis=1)
        s = s.loc[[m for m in MODEL_ORDER if m in s.index]]
        s.round(4).to_csv(out / "sensitivity_time_D04.csv")

    return tabs, rank_tab, best, rpi


# ============================================================================
# figures
# ============================================================================
def fig_heatmap(mat, metric, path):
    fig, ax = plt.subplots(figsize=(12.5, 5.2))
    vmin = np.floor(mat.min().min() * 20) / 20
    im = ax.imshow(mat.values, cmap=BLUES, vmin=vmin, vmax=1.0, aspect="auto")
    ax.set_xticks(range(mat.shape[1]), mat.columns, rotation=40, ha="right")
    ax.set_yticks(range(mat.shape[0]), mat.index)
    rounded = np.round(mat.values, 3)
    best = rounded.max(axis=1)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat.values[i, j]
            dark = (v - vmin) / (1 - vmin) > 0.55
            ax.text(j, i, f"{v:.3f}", ha="center", va="center", fontsize=7.5,
                    color="white" if dark else TEXT,
                    fontweight="bold" if rounded[i, j] == best[i] else "normal")
    ax.set_title(f"Mean {METRIC_LABEL[metric]} per dataset and model (nested 5-fold CV; "
                 f"bold = best on the dataset, ties included)", loc="left")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-.5, mat.shape[1]), minor=True)
    ax.set_yticks(np.arange(-.5, mat.shape[0]), minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", length=0)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.outline.set_visible(False)
    _save(fig, path)


def _family_legend(ax, families=("Baseline", "Bagging", "Boosting", "Voting", "Stacking"),
                   loc="lower right"):
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=FAM_COLOR[f], label=f) for f in families],
              frameon=False, loc=loc, fontsize=9)


def fig_avg_rank(rank_tab, path):
    r = rank_tab.sort_values("F1-score")
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True)
    for ax, col in zip(axes, ["Accuracy", "F1-score"]):
        vals = r[col]
        y = np.arange(len(r))
        ax.barh(y, vals, color=[FAM_COLOR[FAMILY[m]] for m in r.index], height=0.7,
                edgecolor="white", linewidth=2)
        for yi, v in zip(y, vals):
            ax.text(v + 0.1, yi, f"{v:.2f}", va="center", fontsize=8.5, color=TEXT)
        ax.set_yticks(y, r.index)
        ax.invert_yaxis()
        ax.set_xlabel("Average rank over 10 datasets (1 = best)")
        ax.set_title(f"Average rank - {col}", loc="left")
        ax.xaxis.grid(True, color=GRID)
        ax.set_axisbelow(True)
        ax.set_xlim(0, 14.5)
    _family_legend(axes[1])
    _save(fig, path)


def fig_cd_diagram(mat, metric, path):
    """Demšar-style critical-difference diagram (Nemenyi, alpha=0.05)."""
    avg = ranks(mat).mean().sort_values()
    k, n = mat.shape[1], mat.shape[0]
    cd, _ = nemenyi_cd(k, n)
    lo, hi = 1, k
    fig, ax = plt.subplots(figsize=(12, 4.6))
    ax.set_xlim(lo - 0.5, hi + 0.5)
    ax.set_ylim(0, 1.12)
    ax.axis("off")
    yaxis = 0.82
    ax.plot([lo, hi], [yaxis, yaxis], color=TEXT2, lw=1)
    for t in range(lo, hi + 1):
        ax.plot([t, t], [yaxis, yaxis + 0.025], color=TEXT2, lw=1)
        ax.text(t, yaxis + 0.05, str(t), ha="center", fontsize=9, color=TEXT2)
    # CD bar
    ax.plot([lo, lo + cd], [0.98, 0.98], color=TEXT, lw=2)
    ax.plot([lo, lo], [0.965, 0.995], color=TEXT, lw=2)
    ax.plot([lo + cd, lo + cd], [0.965, 0.995], color=TEXT, lw=2)
    ax.text(lo + cd + 0.15, 0.98, f"Critical difference CD = {cd:.2f}", ha="left",
            va="center", fontsize=9)
    names = list(avg.index)
    half = (len(names) + 1) // 2
    for i, name in enumerate(names):
        r = avg[name]
        left = i < half
        row = i if left else len(names) - 1 - i
        ytxt = yaxis - 0.08 - row * 0.105
        xtxt = lo - 0.3 if left else hi + 0.3
        c = FAM_COLOR[FAMILY[name]]
        ax.plot([r, r, xtxt], [yaxis, ytxt, ytxt], color=c, lw=1.6)
        ax.plot(r, yaxis, "o", color=c, ms=6, mec="white", mew=1.5, zorder=3)
        ax.text(xtxt + (-0.08 if left else 0.08), ytxt, f"{name} ({r:.2f})",
                ha="right" if left else "left", va="center", fontsize=9, color=TEXT)
    # cliques: groups of models not significantly different
    cliques = []
    vals = avg.values
    for i in range(len(vals)):
        j = i
        while j + 1 < len(vals) and vals[j + 1] - vals[i] <= cd:
            j += 1
        if j > i and not any(a <= i and j <= b for a, b in cliques):
            cliques.append((i, j))
    for c_i, (a, b) in enumerate(cliques):
        yy = yaxis - 0.035 - c_i * 0.03
        ax.plot([vals[a] - 0.05, vals[b] + 0.05], [yy, yy], color=TEXT, lw=3,
                solid_capstyle="round")
    ax.set_title(f"Critical-difference diagram - {METRIC_LABEL[metric]} "
                 f"(Nemenyi, α = 0.05; models joined by a bar are not significantly different)",
                 loc="left", fontsize=11, pad=4)
    _save(fig, path)


def fig_family_box(mat, metric, path):
    order = list(mat.mean().sort_values(ascending=False).index)
    fig, ax = plt.subplots(figsize=(12, 5))
    data = [mat[m].values for m in order]
    bp = ax.boxplot(data, patch_artist=True, widths=0.55, showmeans=True,
                    medianprops=dict(color=TEXT, lw=1.5),
                    meanprops=dict(marker="D", mfc="white", mec=TEXT, ms=5),
                    flierprops=dict(marker="o", mfc="none", mec=TEXT2, ms=5))
    for patch, m in zip(bp["boxes"], order):
        patch.set_facecolor(FAM_COLOR[FAMILY[m]])
        patch.set_alpha(0.85)
        patch.set_edgecolor("white")
    ax.set_xticks(range(1, len(order) + 1), order, rotation=40, ha="right")
    ax.set_ylabel(METRIC_LABEL[metric])
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.set_title(f"Distribution of {METRIC_LABEL[metric]} across the 10 datasets "
                 "(diamond = mean)", loc="left")
    _family_legend(ax, loc="lower left")
    _save(fig, path)


def fig_family_bars(rank_tab, mean_tab, path):
    fam = mean_tab.groupby("Family")[["Accuracy", "F1-score", "ROC-AUC"]].mean()
    fam = fam.loc[[f for f in ["Baseline", "Bagging", "Boosting", "Voting", "Stacking"]
                   if f in fam.index]]
    fig, ax = plt.subplots(figsize=(9, 4.4))
    x = np.arange(len(fam))
    w = 0.26
    metric_colors = ["#257de0", "#f47230", "#00b894"]
    for i, (col, c) in enumerate(zip(fam.columns, metric_colors)):
        b = ax.bar(x + (i - 1) * w, fam[col], w - 0.02, color=c, label=col)
        for xi, v in zip(x + (i - 1) * w, fam[col]):
            ax.text(xi, v + 0.003, f"{v:.3f}", ha="center", fontsize=7.5, color=TEXT)
    ax.set_xticks(x, fam.index)
    ax.set_ylim(0.8, 0.95)
    ax.set_ylabel("Mean over datasets and members")
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, ncol=3, loc="upper left")
    ax.set_title("Average performance by ensemble family (y-axis starts at 0.80)", loc="left")
    _save(fig, path)


def fig_confusions(oof, best_by_ds, bundles, path):
    n = len(best_by_ds)
    cols = 5
    rows = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(15, 3.3 * rows))
    for ax, (ds, model) in zip(axes.flat, best_by_ds.items()):
        sub = oof[(oof.dataset == ds) & (oof.model == model)]
        b = bundles[ds]
        labels = list(range(b.n_classes))
        cm = confusion_matrix(sub.y_true, sub.y_pred, labels=labels)
        ax.imshow(cm, cmap=BLUES)
        for i in range(cm.shape[0]):
            for j in range(cm.shape[1]):
                ax.text(j, i, cm[i, j], ha="center", va="center",
                        fontsize=9 if b.n_classes == 2 else 7,
                        color="white" if cm[i, j] > cm.max() * 0.55 else TEXT)
        short = ["Neg", "Pos"] if b.n_classes == 2 else [str(i + 1) for i in labels]
        ax.set_xticks(labels, short, fontsize=8)
        ax.set_yticks(labels, short, fontsize=8)
        ax.set_xlabel("Predicted", fontsize=8)
        ax.set_ylabel("True", fontsize=8)
        ax.set_title(f"{ds} - {model}", fontsize=9, loc="left")
        for s in ax.spines.values():
            s.set_visible(False)
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    fig.suptitle("Pooled out-of-fold confusion matrices of the best model (by F1) "
                 "on each dataset", x=0.01, ha="left", fontweight="bold", color=TEXT)
    fig.tight_layout()
    _save(fig, path)


def fig_confusion_models(oof, ds, models, bundles, path):
    fig, axes = plt.subplots(1, len(models), figsize=(3.1 * len(models), 3.2))
    b = bundles[ds]
    for ax, m in zip(axes, models):
        sub = oof[(oof.dataset == ds) & (oof.model == m)]
        cm = confusion_matrix(sub.y_true, sub.y_pred, labels=[0, 1])
        ax.imshow(cm, cmap=BLUES)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=11,
                        color="white" if cm[i, j] > cm.max() * 0.55 else TEXT)
        ax.set_xticks([0, 1], b.class_names, fontsize=8)
        ax.set_yticks([0, 1], b.class_names, fontsize=8, rotation=90, va="center")
        ax.set_xlabel("Predicted", fontsize=8)
        ax.set_title(m, fontsize=10, loc="left")
        for s in ax.spines.values():
            s.set_visible(False)
    axes[0].set_ylabel("True", fontsize=8)
    fig.suptitle(f"{ds} ({b.name}): confusion matrices by family representative",
                 x=0.01, ha="left", fontweight="bold", color=TEXT)
    fig.tight_layout()
    _save(fig, path)


def fig_cost(summary, mat_f1, path):
    t = summary[summary.dataset.isin(MAIN)].groupby("model")["fit_time_s"].mean()
    f = mat_f1.mean()
    fig, ax = plt.subplots(figsize=(9.5, 5.4))
    # hand-placed offsets for the crowded top-right cluster
    offs = {"Ensemble Stacking": (-112, 2), "Multi-level Stacking": (-40, 10),
            "Random Forest": (7, -3), "Extra Trees": (6, -15),
            "XGBoost": (6, 6), "LightGBM": (-20, -16), "Classical Stacking": (6, -12),
            "Logistic Regression": (6, 5)}
    for m in f.index:
        ax.scatter(t[m], f[m], s=80, color=FAM_COLOR[FAMILY[m]], edgecolor="white",
                   linewidth=2, zorder=3)
        ax.annotate(m, (t[m], f[m]), xytext=offs.get(m, (6, 4)), textcoords="offset points",
                    fontsize=8.5, color=TEXT)
    ax.set_xscale("log")
    from matplotlib.ticker import FuncFormatter, FixedLocator
    ax.xaxis.set_major_locator(FixedLocator([0.1, 0.2, 0.5, 1, 2, 5]))
    ax.xaxis.set_minor_locator(FixedLocator([]))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.set_xlim(0.12, 7)
    ax.set_xlabel("Mean training time per outer fold, incl. inner grid search (s, log scale)")
    ax.set_ylabel("Mean F1-score over datasets")
    ax.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.set_title("Accuracy / cost trade-off", loc="left")
    _family_legend(ax, loc="lower right")
    _save(fig, path)


def fig_duplicates(summary, path):
    s = summary[summary.dataset.isin(["D03", "D03u"])].pivot(index="model", columns="dataset",
                                                               values="accuracy")
    s = s.loc[[m for m in MODEL_ORDER if m in s.index]]
    fig, ax = plt.subplots(figsize=(11, 4.4))
    x = np.arange(len(s))
    ax.bar(x - 0.2, s["D03"], 0.38, color="#257de0", label="D03 as distributed (1025 rows)")
    ax.bar(x + 0.2, s["D03u"], 0.38, color="#f47230", label="D03 de-duplicated (302 rows)")
    ax.set_xticks(x, s.index, rotation=40, ha="right")
    ax.set_ylim(0.6, 1.0)
    ax.set_ylabel("Accuracy")
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(0, 1.0))
    ax.set_title("Duplicate rows inflate cross-validated accuracy (y-axis starts at 0.60)",
                 loc="left", pad=28)
    _save(fig, path)


def fig_datasets(bundles, path):
    keys = MAIN
    fig, ax = plt.subplots(figsize=(10, 4.4))
    y = np.arange(len(keys))
    for yi, k in zip(y, keys):
        b = bundles[k]
        counts = pd.Series(b.y).value_counts().sort_index().values
        left = 0
        cols = ["#9dc8f7", "#257de0", "#1757ac", "#f9b98f", "#f47230", "#b8501b"]
        for ci, c in enumerate(counts):
            share = c / counts.sum()
            ax.barh(yi, share, left=left, color=cols[ci] if b.n_classes > 2 else
                    ["#9dc8f7", "#257de0"][ci], edgecolor="white", linewidth=2, height=0.7)
            if share > 0.08:
                ax.text(left + share / 2, yi, str(c), ha="center", va="center", fontsize=8,
                        color="white" if (ci == 1 or ci == 2 or ci >= 4) else TEXT)
            left += share
        ax.text(1.01, yi, f"n={len(b.y)}, p={b.X.shape[1]}", va="center", fontsize=8.5,
                color=TEXT2)
    ax.set_yticks(y, [f"{k} {bundles[k].name}" for k in keys])
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("Class share (light = negative / first class, dark = positive)")
    ax.set_title("Datasets: class balance, size (n) and number of features (p)", loc="left")
    _save(fig, path)


def build_figures(folds, oof, summary, tabs, rank_tab, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    bundles = {k: LOADERS[k]() for k in MAIN}
    fig_datasets(bundles, out / "fig01_datasets.png")
    fig_heatmap(tabs["accuracy"], "accuracy", out / "fig02_heatmap_accuracy.png")
    fig_heatmap(tabs["f1"], "f1", out / "fig03_heatmap_f1.png")
    fig_avg_rank(rank_tab, out / "fig04_average_ranks.png")
    if tabs["f1"].shape[1] >= 3 and tabs["f1"].shape[0] >= 2:
        fig_cd_diagram(tabs["f1"], "f1", out / "fig05_cd_f1.png")
        fig_cd_diagram(tabs["accuracy"], "accuracy", out / "fig06_cd_accuracy.png")
    fig_family_box(tabs["accuracy"], "accuracy", out / "fig07_box_accuracy.png")
    mean_tab = pd.DataFrame({METRIC_LABEL[m]: tabs[m].mean() for m in METRICS})
    mean_tab.insert(0, "Family", [FAMILY[i] for i in mean_tab.index])
    fig_family_bars(rank_tab, mean_tab, out / "fig08_family_bars.png")
    best_by_ds = tabs["f1"].idxmax(axis=1).to_dict()
    fig_confusions(oof, best_by_ds, bundles, out / "fig09_confusion_best.png")
    reps = [m for m in ["Decision Tree", "Random Forest", "XGBoost", "Soft Voting",
                        "Multi-level Stacking"] if ((oof.dataset == "D06") & (oof.model == m)).any()]
    if len(reps) >= 2:
        fig_confusion_models(oof, "D06", reps, bundles, out / "fig10_confusion_D06.png")
    fig_cost(summary, tabs["f1"], out / "fig11_cost_tradeoff.png")
    if {"D03", "D03u"} <= set(summary.dataset.values):
        fig_duplicates(summary, out / "fig12_duplicates_D03.png")


def oof_clinical_table(oof, out: Path):
    """Sensitivity, specificity and balanced accuracy from pooled OOF predictions."""
    rows = []
    for (ds, m), g in oof[oof.dataset.isin(MAIN)].groupby(["dataset", "model"]):
        if g.y_true.nunique() != 2:
            continue
        tn, fp, fn, tp = confusion_matrix(g.y_true, g.y_pred, labels=[0, 1]).ravel()
        sens, spec = tp / (tp + fn), tn / (tn + fp)
        rows.append({"dataset": ds, "model": m, "sensitivity": sens, "specificity": spec,
                     "balanced_accuracy": (sens + spec) / 2, "TN": tn, "FP": fp,
                     "FN": fn, "TP": tp})
    df = pd.DataFrame(rows)
    df.round(4).to_csv(out / "oof_sensitivity_specificity.csv", index=False)
    piv = df.pivot(index="dataset", columns="model", values="balanced_accuracy")
    piv = piv[[c for c in MODEL_ORDER if c in piv.columns]]
    piv.round(4).to_csv(out / "matrix_balanced_accuracy.csv")
    spec = df.pivot(index="dataset", columns="model", values="specificity")
    spec = spec[[c for c in MODEL_ORDER if c in spec.columns]]
    spec.round(4).to_csv(out / "matrix_specificity.csv")
    return piv


def run_analysis(results_dir: Path):
    results_dir = Path(results_dir)
    folds = pd.read_csv(results_dir / "fold_metrics.csv")
    oof = pd.read_csv(results_dir / "oof_predictions.csv")
    summary = summarise(folds)
    tabs, rank_tab, best, rpi = build_tables(folds, summary, results_dir / "tables")
    oof_clinical_table(oof, results_dir / "tables")
    build_figures(folds, oof, summary, tabs, rank_tab, results_dir / "figures")
    print("\nAverage ranks:\n", rank_tab.round(2).to_string())
    print("\nBest counts:\n", best.to_string())
    print(f"\nTables  -> {results_dir / 'tables'}\nFigures -> {results_dir / 'figures'}")
