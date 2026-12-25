# Ensemble Learning for Disease Prediction — a comparative study

Advanced Machine Learning · Project 2 (Ensemble Learning – Classification)

Reproduction and extension of **Mahajan et al. (2024)**, *A comparative evaluation of
machine learning ensemble approaches for disease prediction using multiple datasets*,
Health and Technology 14, 597–613 — https://doi.org/10.1007/s12553-024-00835-w

Fourteen classifiers — 2 baselines, 4 bagging, 4 boosting, 1 voting and 3 stacking
ensembles — are compared on 10 public heart, liver, diabetes, kidney and skin disease
datasets (Kaggle / UCI) with **nested cross-validation**, five metrics (accuracy,
precision, recall, F1, ROC-AUC), confusion matrices and Friedman / Nemenyi / Wilcoxon
statistical tests.

## Project structure

```
ensemble_disease_prediction/
├── README.md                  <- this file
├── requirements.txt
├── run_experiments.py         <- single entry point (experiments + analysis)
├── src/
│   ├── datasets.py            <- loaders + dataset-specific cleaning (D01 … D16)
│   ├── models.py              <- preprocessing pipeline, 14 models, hyper-parameter grids
│   ├── evaluate.py            <- nested CV runner (outer 5-fold, inner 3-fold grid search)
│   └── analysis.py            <- tables, statistical tests, figures
├── notebooks/
│   ├── ensemble_disease_prediction.ipynb   <- narrated walkthrough (executed, with outputs)
│   └── build_notebook.py                   <- regenerates the notebook
├── report/
│   ├── Ensemble_Learning_Disease_Prediction_Report.pdf
│   └── build_report.py        <- rebuilds the PDF from results/ (ReportLab)
├── presentation/
│   ├── Ensemble_Learning_Disease_Prediction.pptx
│   └── build_deck.js          <- rebuilds the deck (pptxgenjs, optional)
├── data/
│   ├── raw/                   <- the 10 dataset files (no download needed)
│   └── DATASETS.md            <- dataset sources, provenance notes, references
└── results/
    ├── fold_metrics.csv       <- one row per dataset × model × outer fold
    ├── oof_predictions.csv    <- out-of-fold predictions (confusion matrices)
    ├── tables/                <- all summary tables (CSV)
    └── figures/               <- all figures (PNG)
```

## Installation

Python ≥ 3.10 is required (developed with Python 3.13, scikit-learn 1.9, XGBoost 3.4,
LightGBM 4.7).

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Running

```bash
# full study: 10 datasets + 2 sensitivity runs (D03 de-duplicated, D04 without 'time'), 14 models
python run_experiments.py

# only rebuild tables and figures from the stored CSV results (seconds)
python run_experiments.py --analyse-only

# subset, e.g. two datasets and three models, 4 parallel jobs
python run_experiments.py --datasets D02 D09 --models "Random Forest" XGBoost "Multi-level Stacking" --jobs 4

# start from scratch (deletes results/)
python run_experiments.py --fresh
```

The full run takes about 15–20 minutes on 2 CPU cores (`--jobs` sets how many
outer folds run in parallel; use more on a bigger machine). It is **resumable**: dataset × model pairs already stored
in `results/fold_metrics.csv` are skipped, so an interrupted run continues where it stopped.

To view the notebook: `jupyter notebook notebooks/ensemble_disease_prediction.ipynb`.
It loads the stored results and also runs a short live demo of the protocol.

## Reproducibility

* Fixed seed (`SEED = 42`) for fold splits and every stochastic learner.
* All preprocessing (imputation, scaling, one-hot encoding) is fitted inside the CV
  pipeline on training folds only.
* Hyper-parameters are tuned in an inner CV that never sees the outer test fold, so
  the reported scores are not optimistically biased by model selection.
* Raw data files are shipped with the code; `data/DATASETS.md` documents their origin.

## Evaluation protocol (summary)

| Item | Choice |
|---|---|
| Outer CV | Stratified 5-fold, shuffled, seed 42 |
| Inner CV | Stratified 3-fold `GridSearchCV`, scoring = macro-F1 |
| Metrics | Accuracy, Precision, Recall, F1 (positive class; macro for D16), ROC-AUC |
| Confusion matrix | Pooled over the 5 outer test folds (each patient predicted once) |
| Statistics | Average ranks, Friedman + Iman–Davenport, Nemenyi critical difference, Wilcoxon (Holm) |

## Key results (mean over the 10 datasets)

| Model | Avg. rank F1 | Accuracy | F1 | ROC-AUC |
|---|---|---|---|---|
| Ensemble Stacking | **4.65** | 0.854 | 0.844 | 0.893 |
| Multi-level Stacking | 4.70 | 0.854 | 0.843 | 0.891 |
| Extra Trees | 5.80 | 0.854 | 0.842 | 0.893 |
| Soft Voting | 6.00 | 0.853 | 0.841 | 0.892 |
| Random Forest | 6.10 | 0.850 | 0.843 | 0.893 |
| Decision Tree (baseline) | 12.40 | 0.821 | 0.802 | 0.836 |

Friedman test p < 0.001; Nemenyi critical difference 6.27 ranks — the top ensembles are
statistically tied, all significantly better than the decision tree. Full tables in
`results/tables/`, discussion in the report.

## Rebuilding the report and slides (optional)

```bash
pip install reportlab nbformat nbconvert
python report/build_report.py                 # PDF report from results/
python notebooks/build_notebook.py            # regenerate the notebook, then run it in Jupyter
node presentation/build_deck.js               # needs Node with pptxgenjs, react-icons, sharp
```

## Datasets

See `data/DATASETS.md`. Ten of the article's sixteen datasets are reproduced
(D01–D06, D08, D09, D12, D16); the remaining six could not be obtained in verified form.
