"""Generate notebooks/ensemble_disease_prediction.ipynb (run once; then execute it)."""
from pathlib import Path

import nbformat as nbf

nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
md("""# Ensemble Learning for Disease Prediction — comparative study
**Advanced Machine Learning – Project 2 (Ensemble Learning, classification)**

Reference article: Mahajan P., Uddin S., Hajati F., Moni M.A., Gide E. (2024).
*A comparative evaluation of machine learning ensemble approaches for disease prediction
using multiple datasets.* Health and Technology 14, 597–613.
https://doi.org/10.1007/s12553-024-00835-w

This notebook walks through the full pipeline:

1. load and describe the 10 reproduced disease datasets,
2. define the preprocessing and the 14 models (2 baselines, 4 bagging, 4 boosting, 1 voting, 3 stacking),
3. run a small live demonstration of the nested cross-validation protocol,
4. load the results of the full experiment (`python run_experiments.py`) and analyse them:
   metric tables, average ranks, Friedman/Nemenyi tests, confusion matrices, cost."""),
code("""import sys, json, warnings
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")

import numpy as np, pandas as pd
from IPython.display import Image, display
pd.set_option("display.width", 200); pd.set_option("display.max_columns", 30)

from src.datasets import LOADERS, load_d03
from src.models import get_models, FAMILY, MODEL_ORDER
RESULTS = ROOT / "results"
print("project root:", ROOT)"""),
md("## 1. Datasets\nIDs follow Table 2 of the reference article. See `data/DATASETS.md` for sources and provenance notes."),
code("""bundles = {k: f() for k, f in LOADERS.items()}
pd.DataFrame([b.summary() for b in bundles.values()])"""),
code("""for b in bundles.values():
    print(f"{b.key}: {b.notes}")"""),
code("""display(Image(RESULTS / "figures" / "fig01_datasets.png", width=850))"""),
md("""### A data-quality check that matters: duplicates
Exact duplicate rows leak information between training and test folds, because the
same patient can appear on both sides of a split."""),
code("""for k, b in bundles.items():
    full = b.X.copy(); full["_y"] = b.y
    print(f"{k}: {full.duplicated().sum():4d} duplicated rows out of {len(full)}")"""),
md("""## 2. Preprocessing and models
Preprocessing lives **inside** the pipeline so it is re-fitted on each training fold:
numeric → median imputation + standardisation; categorical → most-frequent imputation + one-hot.

| Family | Models |
|---|---|
| Baseline | Decision Tree, Logistic Regression |
| Bagging | Bagging (DT), Random Forest, Extra Trees, Random Subspace |
| Boosting | AdaBoost (stumps), Gradient Boosting, XGBoost, LightGBM |
| Voting | Soft Voting (RF, XGB, LR, SVM, k-NN) |
| Stacking | Classical (DT, k-NN, SVM, NB, LR → LR), Ensemble (RF, ET, XGB, SVM, k-NN → LR), Multi-level (6 learners → [LR, RF, XGB] → LR) |"""),
code("""zoo = get_models(2)
pd.DataFrame([{"model": n, "family": FAMILY[n], "estimator": type(e).__name__,
               "grid": json.dumps(g)} for n, (e, g) in zoo.items()])"""),
md("""## 3. Live demonstration of the protocol
Nested CV: outer stratified 5-fold (performance estimate) × inner stratified 3-fold grid search
(hyper-parameter selection, macro-F1). Here we run three models on D02 to show the mechanics
(the full run takes ~1 h on 2 CPU cores and is executed by `run_experiments.py`)."""),
code("""import tempfile
from src.evaluate import evaluate_dataset
tmp = Path(tempfile.mkdtemp())
evaluate_dataset(bundles["D02"], tmp, models=["Decision Tree", "Random Forest", "XGBoost"], n_jobs=2)
demo = pd.read_csv(tmp / "fold_metrics.csv")
demo.groupby("model")[["accuracy", "precision", "recall", "f1", "roc_auc", "fit_time_s"]].agg(["mean", "std"]).round(3)"""),
code("""demo[["model", "fold", "best_params"]].head(10)"""),
md("## 4. Results of the full experiment\nMean over the 5 outer folds. Binary datasets: metrics for the positive (disease) class; D16 (6 classes): macro average."),
code("""T = RESULTS / "tables"
pd.read_csv(T / "matrix_accuracy.csv", index_col=0).round(3)"""),
code("""display(Image(RESULTS / "figures" / "fig02_heatmap_accuracy.png", width=950))
display(Image(RESULTS / "figures" / "fig03_heatmap_f1.png", width=950))"""),
md("### Mean performance and average ranks over the 10 datasets"),
code("""pd.read_csv(T / "mean_over_datasets.csv", index_col=0).round(4)"""),
code("""pd.read_csv(T / "average_ranks.csv", index_col=0)"""),
code("""display(Image(RESULTS / "figures" / "fig04_average_ranks.png", width=950))"""),
md("### How often is each model the best? (the reference article's tally)"),
code("""pd.read_csv(T / "best_counts.csv", index_col=0)"""),
md("### Relative percentage improvement (RPI) over a single decision tree"),
code("""pd.read_csv(T / "rpi_vs_decision_tree.csv", index_col=0)"""),
md("### Statistical significance (Demšar, 2006)"),
code("""pd.read_csv(T / "friedman_nemenyi.csv")"""),
code("""display(Image(RESULTS / "figures" / "fig05_cd_f1.png", width=950))
display(Image(RESULTS / "figures" / "fig06_cd_accuracy.png", width=950))"""),
code("""w = pd.read_csv(T / "wilcoxon_best_vs_rest.csv")
w[w.metric == "F1-score"].sort_values("p_holm")"""),
md("### Families, variability and confusion matrices"),
code("""display(pd.read_csv(T / "family_summary.csv", index_col=0))
display(Image(RESULTS / "figures" / "fig08_family_bars.png", width=700))
display(Image(RESULTS / "figures" / "fig07_box_accuracy.png", width=950))"""),
code("""display(Image(RESULTS / "figures" / "fig09_confusion_best.png", width=1000))
display(Image(RESULTS / "figures" / "fig10_confusion_D06.png", width=1000))"""),
md("### Cost and selected hyper-parameters"),
code("""display(pd.read_csv(T / "fit_time_seconds.csv", index_col=0))
display(Image(RESULTS / "figures" / "fig11_cost_tradeoff.png", width=750))"""),
code("""pd.read_csv(T / "selected_hyperparameters.csv")[["model", "parameter", "most_selected", "share"]]"""),
md("### Sensitivity analysis: duplicated rows in D03"),
code("""display(pd.read_csv(T / "sensitivity_duplicates_D03.csv", index_col=0).round(3))
display(Image(RESULTS / "figures" / "fig12_duplicates_D03.png", width=900))"""),
md("### Sensitivity analysis: the leakage-prone `time` feature in D04"),
code("""pd.read_csv(T / "sensitivity_time_D04.csv", index_col=0).round(3)"""),
md("### Clinical view: sensitivity, specificity, balanced accuracy"),
code("""ss = pd.read_csv(T / "oof_sensitivity_specificity.csv")
display(ss[ss.dataset == "D06"].round(3))
pd.read_csv(T / "matrix_balanced_accuracy.csv", index_col=0).mean().sort_values(ascending=False).round(3)"""),
md("""## 5. Take-aways
* Every ensemble beats the single decision tree on average (about +4 % accuracy, +6 % F1, +7.5 % ROC-AUC).
* **Ensemble stacking** (RF + ET + XGB + SVM + k-NN → LR) has the best average rank on accuracy, F1 and ROC-AUC;
  multi-level stacking is second — consistent with the reference article.
* The five leading models (ensemble stacking, multi-level stacking, Extra Trees, soft voting, Random Forest) are within
  0.4 points of mean accuracy and are **not significantly different** (Nemenyi CD = 6.27); they are significantly
  better than the decision tree.
* Logistic regression is a strong baseline on weak-signal datasets (best accuracy on D05 and D09); AdaBoost with stumps
  fails on the 6-class D16.
* Data issues dominate: duplicates inflate D03 accuracy by 15–21 points for tree ensembles; removing `time` from D04
  costs 0.17–0.30 F1; on imbalanced D06 the highest-F1 models have very low specificity."""),
]
nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = Path(__file__).with_name("ensemble_disease_prediction.ipynb")
nbf.write(nb, out)
print("wrote", out)
