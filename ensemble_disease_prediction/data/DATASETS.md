# Dataset and resource references

The reference article (Mahajan et al., 2024) used 16 disease datasets (D1–D16)
from Kaggle and the UCI Machine Learning Repository. This project reproduces the
study on the **10 datasets whose original files could be obtained and verified**.
IDs follow Table 2 of the article. All files are copied unchanged into `data/raw/`
(except D06, see note), so no download is needed to run the code.

| ID | Dataset | Original source | Instances × features | Classes | File in `data/raw/` |
|----|---------|-----------------|----------------------|---------|---------------------|
| D01 | Heart Disease Dataset (Comprehensive) | Kaggle – fedesoriano, *Heart Failure Prediction* (de-duplicated release of Siddhartha's 1190-row comprehensive set, IEEE DataPort doi:10.21227/dz4t-cm36) | 918 × 11 | 2 | `D01_heart_comprehensive.csv` |
| D02 | Heart Attack Possibility | Kaggle – nareshbhat/health-care-data-set-on-heart-attack-possibility (UCI Cleveland, doi:10.24432/C52P4X) | 303 × 13 | 2 | `D02_heart_attack_possibility.csv` |
| D03 | Heart Disease Dataset | Kaggle – johnsmith88/heart-disease-dataset | 1025 × 13 (302 unique rows) | 2 | `D03_heart_disease_1025.csv` |
| D04 | Heart Failure Prediction (clinical records) | UCI id 519, doi:10.24432/C5Z89R; Kaggle – andrewmvd/heart-failure-clinical-data | 299 × 12 | 2 | `D04_heart_failure.csv` |
| D05 | Liver Disorders (BUPA) | UCI id 60, doi:10.24432/C54G67 — via PMLB (EpistasisLab/pmlb, `bupa`) | 345 × 5 | 2 | `D05_liver_disorders_bupa.tsv` |
| D06 | Indian Liver Patient Dataset (ILPD) | UCI id 225; Kaggle – uciml/indian-liver-patient-records | 583 × 10 | 2 | `D06_indian_liver_patient.csv` |
| D08 | Early Stage Diabetes Risk Prediction | UCI id 529, doi:10.24432/C5VG8H | 520 × 16 | 2 | `D08_early_stage_diabetes.csv` |
| D09 | Pima Indians Diabetes | Kaggle – uciml/pima-indians-diabetes-database (NIDDK) | 768 × 8 | 2 | `D09_pima_diabetes.csv` |
| D12 | Chronic Kidney Disease | UCI id 336, doi:10.24432/C5G020; Kaggle – mansoordaku/ckdisease | 400 × 24 | 2 | `D12_chronic_kidney_disease.csv` |
| D16 | Dermatology | UCI id 33 — via PMLB (`dermatology`) | 366 × 34 | 6 | `D16_dermatology.tsv` |

**Not reproduced** (files not reachable from the build environment or not uniquely
identifiable): D07 COVID-19 Effect on Liver Cancer, D10 Diabetes Dataset 2019
(Tigga & Garg), D11 Diabetic Retinopathy Debrecen, D13 Chronic Kidney Disease
(13-attribute derived version of D12), D14 Kidney Stone, D15 HAM10000 metadata.
Adding one only requires a CSV in `data/raw/` and a loader in `src/datasets.py`.

## Notes on provenance and cleaning

* **D01** – the 918-row file is the comprehensive dataset after removal of its
  272 exact duplicates; zero cholesterol / resting BP values encode missing data.
* **D03** – only 302 of 1025 rows are unique. A sensitivity run on the
  de-duplicated version (`D03u`) is reported separately.
* **D05** – the PMLB target is derived from the *drinks* attribute (176/169);
  the article used the *selector* column (200/145), which the UCI maintainers
  describe as a train/test split flag, not a diagnosis (McDermott & Forsyth, 2016).
* **D06** – taken from the first 583 rows of a Kaggle mirror whose rows reproduce
  ILPD exactly (416 patients / 167 controls); 41 missing cells are imputed in CV.
* **D09** – zeros in glucose, blood pressure, skin thickness, insulin and BMI are
  treated as missing values.
* **D12** – text artefacts (`\tckd`, `\t?`) removed; numeric columns stored as text converted.

## Scientific references

1. Mahajan P., Uddin S., Hajati F., Moni M.A., Gide E. (2024). A comparative evaluation of machine learning ensemble approaches for disease prediction using multiple datasets. *Health and Technology*, 14(3), 597–613. https://doi.org/10.1007/s12553-024-00835-w
2. Mahajan P., Uddin S., Hajati F., Moni M.A. (2023). Ensemble learning for disease prediction: a review. *Healthcare*, 11(12), 1808. https://doi.org/10.3390/healthcare11121808
3. Breiman L. (1996). Bagging predictors. *Machine Learning*, 24, 123–140.
4. Breiman L. (2001). Random forests. *Machine Learning*, 45, 5–32.
5. Geurts P., Ernst D., Wehenkel L. (2006). Extremely randomized trees. *Machine Learning*, 63, 3–42.
6. Ho T.K. (1998). The random subspace method for constructing decision forests. *IEEE TPAMI*, 20(8), 832–844.
7. Freund Y., Schapire R.E. (1997). A decision-theoretic generalization of on-line learning and an application to boosting. *J. Computer and System Sciences*, 55(1), 119–139.
8. Friedman J.H. (2001). Greedy function approximation: a gradient boosting machine. *Annals of Statistics*, 29(5), 1189–1232.
9. Chen T., Guestrin C. (2016). XGBoost: a scalable tree boosting system. *Proc. KDD*, 785–794.
10. Ke G. et al. (2017). LightGBM: a highly efficient gradient boosting decision tree. *NeurIPS*, 30.
11. Wolpert D.H. (1992). Stacked generalization. *Neural Networks*, 5(2), 241–259.
12. Demšar J. (2006). Statistical comparisons of classifiers over multiple data sets. *JMLR*, 7, 1–30.
13. Cawley G.C., Talbot N.L.C. (2010). On over-fitting in model selection and subsequent selection bias in performance evaluation. *JMLR*, 11, 2079–2107.
14. McDermott J., Forsyth R.S. (2016). Diagnosing a disorder in a classification benchmark. *Pattern Recognition Letters*, 73, 41–43.
15. Chicco D., Jurman G. (2020). Machine learning can predict survival of patients with heart failure from serum creatinine and ejection fraction alone. *BMC Medical Informatics and Decision Making*, 20, 16.
16. Pedregosa F. et al. (2011). Scikit-learn: machine learning in Python. *JMLR*, 12, 2825–2830.
17. Olson R.S. et al. (2017). PMLB: a large benchmark suite for machine learning evaluation and comparison. *BioData Mining*, 10, 36.

## Technical documentation

* scikit-learn ensemble methods – https://scikit-learn.org/stable/modules/ensemble.html
* XGBoost – https://xgboost.readthedocs.io
* LightGBM – https://lightgbm.readthedocs.io
* Kaggle datasets – https://www.kaggle.com/datasets
* UCI Machine Learning Repository – https://archive.ics.uci.edu/
