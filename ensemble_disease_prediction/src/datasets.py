"""
Dataset loaders for the ensemble-learning disease-prediction study.

Each loader returns a ``DatasetBundle`` holding the raw feature frame ``X``
(cleaned of obvious encoding problems but NOT imputed/scaled - that happens
inside the cross-validation pipeline to avoid information leakage), the
integer-encoded target ``y`` and metadata used by the report.

Dataset IDs follow Table 2 of Mahajan et al. (2024) so that results can be
compared with the reference article.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


@dataclass
class DatasetBundle:
    key: str                 # short id, e.g. "D01"
    name: str                # human readable name
    disease: str             # disease group
    source: str              # Kaggle / UCI
    X: pd.DataFrame
    y: np.ndarray
    class_names: list
    categorical: list = field(default_factory=list)
    notes: str = ""

    @property
    def n_classes(self) -> int:
        return len(np.unique(self.y))

    def summary(self) -> dict:
        counts = pd.Series(self.y).value_counts().sort_index()
        return {
            "ID": self.key,
            "Dataset": self.name,
            "Disease": self.disease,
            "Source": self.source,
            "Instances": len(self.y),
            "Features": self.X.shape[1],
            "Categorical": len(self.categorical),
            "Classes": self.n_classes,
            "Class counts": " / ".join(str(int(c)) for c in counts.values),
            "Missing cells": int(self.X.isna().sum().sum()),
            "Minority %": round(100 * counts.min() / counts.sum(), 1),
        }


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def _encode_target(series: pd.Series, positive=None):
    """Return y (0/1/...) and class names. If ``positive`` is given, binary."""
    if positive is not None:
        y = (series == positive).astype(int).to_numpy()
        return y, ["negative", "positive"]
    cats = sorted(series.unique())
    mapping = {c: i for i, c in enumerate(cats)}
    return series.map(mapping).to_numpy(), [str(c) for c in cats]


# --------------------------------------------------------------------------
# heart
# --------------------------------------------------------------------------
def load_d01() -> DatasetBundle:
    df = pd.read_csv(DATA_DIR / "D01_heart_comprehensive.csv")
    # Cholesterol == 0 and RestingBP == 0 are physiologically impossible:
    # they encode missing values in the source files.
    df.loc[df["Cholesterol"] == 0, "Cholesterol"] = np.nan
    df.loc[df["RestingBP"] == 0, "RestingBP"] = np.nan
    y = df.pop("HeartDisease").to_numpy()
    cat = ["Sex", "ChestPainType", "RestingECG", "ExerciseAngina", "ST_Slope"]
    return DatasetBundle("D01", "Heart Disease (Comprehensive)", "Heart", "Kaggle",
                         df, y, ["no disease", "disease"], cat,
                         "De-duplicated 918-row release of the 1190-row comprehensive "
                         "dataset (272 exact duplicates removed by the Kaggle curator). "
                         "Zero cholesterol / blood pressure treated as missing.")


def _load_cleveland_style(path, key, name, notes):
    df = pd.read_csv(path)
    y = df.pop("target").to_numpy()
    cat = ["cp", "restecg", "slope", "thal"]
    for c in cat:
        df[c] = df[c].astype(str)
    return DatasetBundle(key, name, "Heart", "Kaggle", df, y,
                         ["no disease", "disease"], cat, notes)


def load_d02() -> DatasetBundle:
    return _load_cleveland_style(DATA_DIR / "D02_heart_attack_possibility.csv", "D02",
                                 "Heart Attack Possibility",
                                 "Kaggle version of UCI Cleveland (303 patients).")


def load_d03(deduplicate: bool = False) -> DatasetBundle:
    b = _load_cleveland_style(DATA_DIR / "D03_heart_disease_1025.csv", "D03",
                              "Heart Disease Dataset (1025)",
                              "Only 302 of the 1025 rows are unique (723 exact duplicates of the "
                              "Cleveland records).")
    if deduplicate:
        full = b.X.copy()
        full["__y"] = b.y
        full = full.drop_duplicates().reset_index(drop=True)
        b.y = full.pop("__y").to_numpy()
        b.X = full
        b.key, b.name = "D03u", "Heart Disease Dataset (de-duplicated)"
        b.notes = "D03 after removing exact duplicate rows."
    return b


def load_d04(drop_time: bool = False) -> DatasetBundle:
    df = pd.read_csv(DATA_DIR / "D04_heart_failure.csv")
    y = df.pop("DEATH_EVENT").to_numpy()
    if drop_time:
        return DatasetBundle("D04t", "Heart Failure (without 'time')", "Heart",
                             "Kaggle/UCI", df.drop(columns=["time"]), y,
                             ["survived", "death"], [],
                             "D04 without the follow-up time feature (sensitivity run).")
    return DatasetBundle("D04", "Heart Failure Prediction", "Heart", "Kaggle/UCI",
                         df, y, ["survived", "death"], [],
                         "Target = death during follow-up. The 'time' (follow-up "
                         "period) feature is kept, as in the reference study, but it "
                         "is partly a consequence of the outcome.")


# --------------------------------------------------------------------------
# liver
# --------------------------------------------------------------------------
def load_d05() -> DatasetBundle:
    df = pd.read_csv(DATA_DIR / "D05_liver_disorders_bupa.tsv", sep="\t")
    y = df.pop("target").to_numpy()
    return DatasetBundle("D05", "Liver Disorders (BUPA)", "Liver", "UCI (via PMLB)",
                         df, y, ["class 0", "class 1"], [],
                         "PMLB release: target derived from the 'drinks' attribute "
                         "(176/169) rather than the 'selector' split column (200/145) "
                         "used by the reference article; 'selector' is a train/test "
                         "flag, not a diagnosis (McDermott & Forsyth, 2016).")


def load_d06() -> DatasetBundle:
    df = pd.read_csv(DATA_DIR / "D06_indian_liver_patient.csv")
    y = (df.pop("Dataset") == 1).astype(int).to_numpy()   # 1 = liver patient
    return DatasetBundle("D06", "Indian Liver Patient (ILPD)", "Liver", "UCI/Kaggle",
                         df, y, ["no liver disease", "liver disease"], ["Gender"],
                         "First 583 rows of a Kaggle mirror, identical to ILPD "
                         "(416 patients / 167 controls). Missing cells imputed in CV.")


# --------------------------------------------------------------------------
# diabetes
# --------------------------------------------------------------------------
def load_d08() -> DatasetBundle:
    df = pd.read_csv(DATA_DIR / "D08_early_stage_diabetes.csv")
    y = (df.pop("class") == "Positive").astype(int).to_numpy()
    cat = [c for c in df.columns if c != "Age"]
    return DatasetBundle("D08", "Early-Stage Diabetes Risk", "Diabetes", "UCI",
                         df, y, ["negative", "positive"], cat,
                         "Questionnaire data, Sylhet Diabetes Hospital (Bangladesh).")


def load_d09() -> DatasetBundle:
    cols = ["Pregnancies", "Glucose", "BloodPressure", "SkinThickness", "Insulin",
            "BMI", "DiabetesPedigreeFunction", "Age", "Outcome"]
    df = pd.read_csv(DATA_DIR / "D09_pima_diabetes.csv", header=None, names=cols)
    for c in ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"]:
        df.loc[df[c] == 0, c] = np.nan   # zeros encode missing measurements
    y = df.pop("Outcome").to_numpy()
    return DatasetBundle("D09", "Pima Indians Diabetes", "Diabetes", "Kaggle/UCI",
                         df, y, ["non-diabetic", "diabetic"], [],
                         "Zero glucose/BP/skin/insulin/BMI treated as missing.")


# --------------------------------------------------------------------------
# kidney
# --------------------------------------------------------------------------
def load_d12() -> DatasetBundle:
    df = pd.read_csv(DATA_DIR / "D12_chronic_kidney_disease.csv").drop(columns=["id"])
    # strip stray tabs / spaces and normalise '?' markers
    for c in df.columns:
        if not pd.api.types.is_numeric_dtype(df[c]):
            df[c] = df[c].astype(str).str.strip().replace({"?": np.nan, "nan": np.nan,
                                                           "": np.nan})
    for c in ["pcv", "wc", "rc"]:          # numeric columns stored as text
        df[c] = pd.to_numeric(df[c], errors="coerce")
    y = (df.pop("classification") == "ckd").astype(int).to_numpy()
    cat = ["sg", "al", "su", "rbc", "pc", "pcc", "ba", "htn", "dm", "cad", "appet",
           "pe", "ane"]
    for c in ["sg", "al", "su"]:
        df[c] = df[c].map(lambda v: np.nan if pd.isna(v) else str(v))
    return DatasetBundle("D12", "Chronic Kidney Disease", "Kidney", "Kaggle/UCI",
                         df, y, ["not CKD", "CKD"], cat,
                         "Heavy missingness (about 10% of cells); text artefacts "
                         "such as '\\tckd' cleaned.")


# --------------------------------------------------------------------------
# skin
# --------------------------------------------------------------------------
def load_d16() -> DatasetBundle:
    df = pd.read_csv(DATA_DIR / "D16_dermatology.tsv", sep="\t")
    y_raw = df.pop("target")
    y, names = _encode_target(y_raw)
    names = ["psoriasis", "seborrheic derm.", "lichen planus", "pityriasis rosea",
             "chronic derm.", "pityriasis rubra pilaris"]
    return DatasetBundle("D16", "Dermatology (Erythemato-squamous)", "Skin", "UCI (via PMLB)",
                         df, y, names, [],
                         "Six-class problem; metrics are macro-averaged.")


LOADERS = {
    "D01": load_d01, "D02": load_d02, "D03": load_d03, "D04": load_d04,
    "D05": load_d05, "D06": load_d06, "D08": load_d08, "D09": load_d09,
    "D12": load_d12, "D16": load_d16,
}


def load_all(keys=None) -> list[DatasetBundle]:
    keys = keys or list(LOADERS)
    return [LOADERS[k]() for k in keys]


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    print(pd.DataFrame([b.summary() for b in load_all()]).to_string(index=False))
