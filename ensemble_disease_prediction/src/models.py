"""
Model zoo: baselines + bagging, boosting, stacking and voting ensembles.

Every model is returned as ``(estimator, param_grid)``. The estimator is wrapped
in a scikit-learn ``Pipeline`` together with the dataset-specific preprocessing
so that imputation, scaling and one-hot encoding are fitted on training folds
only (no leakage). Grids are intentionally compact: the study compares *families*
of ensembles on ten datasets with nested cross-validation, so total compute must
stay reasonable on a laptop.
"""
from __future__ import annotations

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (AdaBoostClassifier, BaggingClassifier,
                              ExtraTreesClassifier, GradientBoostingClassifier,
                              RandomForestClassifier, StackingClassifier,
                              VotingClassifier)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier

SEED = 42

# Internal CV used by StackingClassifier to build the out-of-fold meta-features.
# It MUST be shuffled: scikit-learn's default (cv=5) uses contiguous, unshuffled
# folds, which breaks on row-ordered files such as D04 (sorted by follow-up time).
STACK_CV = StratifiedKFold(5, shuffle=True, random_state=SEED)

# family label used in plots / tables
FAMILY = {
    "Decision Tree": "Baseline", "Logistic Regression": "Baseline",
    "Bagging": "Bagging", "Random Forest": "Bagging", "Extra Trees": "Bagging",
    "Random Subspace": "Bagging",
    "AdaBoost": "Boosting", "Gradient Boosting": "Boosting", "XGBoost": "Boosting",
    "LightGBM": "Boosting",
    "Soft Voting": "Voting",
    "Classical Stacking": "Stacking", "Ensemble Stacking": "Stacking",
    "Multi-level Stacking": "Stacking",
}
MODEL_ORDER = list(FAMILY)


def make_preprocessor(X, categorical):
    numeric = [c for c in X.columns if c not in categorical]
    num_pipe = Pipeline([("impute", SimpleImputer(strategy="median")),
                         ("scale", StandardScaler())])
    cat_pipe = Pipeline([("impute", SimpleImputer(strategy="most_frequent")),
                         ("onehot", OneHotEncoder(handle_unknown="ignore",
                                                  sparse_output=False))])
    transformers = []
    if numeric:
        transformers.append(("num", num_pipe, numeric))
    if categorical:
        transformers.append(("cat", cat_pipe, list(categorical)))
    return ColumnTransformer(transformers)


# ---- building blocks shared by the heterogeneous ensembles ----------------
def _svc():
    return SVC(C=1.0, kernel="rbf", probability=True, random_state=SEED)


def _xgb(n_classes, **kw):
    params = dict(n_estimators=200, learning_rate=0.1, max_depth=4, subsample=0.8,
                  colsample_bytree=0.8, eval_metric="logloss", n_jobs=1,
                  random_state=SEED, verbosity=0)
    params.update(kw)
    if n_classes > 2:
        params["objective"] = "multi:softprob"
        params["eval_metric"] = "mlogloss"
    return XGBClassifier(**params)


def _lgbm(**kw):
    params = dict(n_estimators=200, learning_rate=0.05, num_leaves=15,
                  min_child_samples=10, subsample=0.8, subsample_freq=1,
                  colsample_bytree=0.8, random_state=SEED, n_jobs=1, verbose=-1)
    params.update(kw)
    return LGBMClassifier(**params)


def get_models(n_classes: int = 2) -> dict:
    """Return {name: (estimator, grid)}; grid keys refer to the 'clf' step."""
    lr = lambda: LogisticRegression(max_iter=2000, random_state=SEED)
    dt = lambda **k: DecisionTreeClassifier(random_state=SEED, **k)

    models = {
        # ---------------- baselines ----------------
        "Decision Tree": (dt(), {"max_depth": [3, 5, None],
                                 "min_samples_leaf": [1, 5]}),
        "Logistic Regression": (lr(), {"C": [0.1, 1.0, 10.0]}),

        # ---------------- bagging family -----------
        "Bagging": (BaggingClassifier(estimator=dt(), random_state=SEED, n_jobs=1),
                    {"n_estimators": [50, 100], "max_samples": [0.7, 1.0]}),
        "Random Forest": (RandomForestClassifier(random_state=SEED, n_jobs=1),
                          {"n_estimators": [100, 200], "max_features": ["sqrt", 0.5],
                           "min_samples_leaf": [1, 3]}),
        "Extra Trees": (ExtraTreesClassifier(random_state=SEED, n_jobs=1),
                        {"n_estimators": [100, 200], "max_features": ["sqrt", 0.5],
                         "min_samples_leaf": [1, 3]}),
        # Random subspace method (Ho, 1998): no bootstrap, random feature subsets
        "Random Subspace": (BaggingClassifier(estimator=dt(), bootstrap=False,
                                              max_samples=1.0, random_state=SEED,
                                              n_jobs=1),
                            {"n_estimators": [50, 100], "max_features": [0.5, 0.7]}),

        # ---------------- boosting family ----------
        "AdaBoost": (AdaBoostClassifier(estimator=dt(max_depth=1), random_state=SEED),
                     {"n_estimators": [50, 200], "learning_rate": [0.1, 1.0]}),
        "Gradient Boosting": (GradientBoostingClassifier(random_state=SEED),
                              {"n_estimators": [100, 200], "learning_rate": [0.05, 0.1],
                               "max_depth": [2, 3]}),
        "XGBoost": (_xgb(n_classes),
                    {"n_estimators": [100, 300], "learning_rate": [0.05, 0.1],
                     "max_depth": [3, 5]}),
        "LightGBM": (_lgbm(),
                     {"n_estimators": [100, 300], "learning_rate": [0.05, 0.1],
                      "num_leaves": [7, 15]}),

        # ---------------- voting -------------------
        "Soft Voting": (VotingClassifier(
            estimators=[("rf", RandomForestClassifier(n_estimators=200, random_state=SEED)),
                        ("xgb", _xgb(n_classes)),
                        ("lr", lr()), ("svc", _svc()),
                        ("knn", KNeighborsClassifier(n_neighbors=7))],
            voting="soft"), {}),

        # ---------------- stacking -----------------
        # Classical stacking (Wolpert, 1992): heterogeneous *weak/simple* learners,
        # out-of-fold class probabilities fed to a logistic-regression meta-learner.
        "Classical Stacking": (StackingClassifier(
            estimators=[("dt", dt(max_depth=5)), ("knn", KNeighborsClassifier(n_neighbors=7)),
                        ("svc", _svc()), ("nb", GaussianNB()), ("lr", lr())],
            final_estimator=lr(), stack_method="predict_proba", cv=STACK_CV), {}),
        # Stacking of strong ensembles (bagging + boosting + kernel + instance-based)
        "Ensemble Stacking": (StackingClassifier(
            estimators=[("rf", RandomForestClassifier(n_estimators=200, random_state=SEED)),
                        ("et", ExtraTreesClassifier(n_estimators=200, random_state=SEED)),
                        ("xgb", _xgb(n_classes)), ("svc", _svc()),
                        ("knn", KNeighborsClassifier(n_neighbors=7))],
            final_estimator=lr(), stack_method="predict_proba", cv=STACK_CV), {}),
        # Multi-level stacking: level-1 learners -> level-2 stack of meta-learners
        # -> final logistic regression (three layers in total).
        "Multi-level Stacking": (StackingClassifier(
            estimators=[("rf", RandomForestClassifier(n_estimators=200, random_state=SEED)),
                        ("et", ExtraTreesClassifier(n_estimators=200, random_state=SEED)),
                        ("lgbm", _lgbm()), ("svc", _svc()),
                        ("knn", KNeighborsClassifier(n_neighbors=7)), ("nb", GaussianNB())],
            final_estimator=StackingClassifier(
                estimators=[("lr2", lr()),
                            ("rf2", RandomForestClassifier(n_estimators=100, max_depth=3,
                                                           random_state=SEED)),
                            ("xgb2", _xgb(n_classes, n_estimators=100, max_depth=2))],
                final_estimator=lr(), stack_method="predict_proba", cv=STACK_CV),
            stack_method="predict_proba", cv=STACK_CV), {}),
    }
    return models


def build_pipeline(estimator, X, categorical):
    return Pipeline([("prep", make_preprocessor(X, categorical)), ("clf", estimator)])
