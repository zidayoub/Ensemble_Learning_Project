"""Build the project report (PDF) from the stored results. Run from the project root:
    python report/build_report.py
"""
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parent.parent
T = ROOT / "results" / "tables"
F = ROOT / "results" / "figures"
OUT = ROOT / "report" / "Ensemble_Learning_Disease_Prediction_Report.pdf"

FD = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", FD + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DV-B", FD + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DV-I", FD + "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("DV-BI", FD + "DejaVuSans-BoldOblique.ttf"))
pdfmetrics.registerFont(TTFont("DVS", FD + "DejaVuSerif.ttf"))
pdfmetrics.registerFont(TTFont("DVS-B", FD + "DejaVuSerif-Bold.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")

INK = colors.HexColor("#191919")
MUTED = colors.HexColor("#5c5c5c")
ACCENT = colors.HexColor("#0f4a96")
HEAD_BG = colors.HexColor("#e8f1fc")
RULE = colors.HexColor("#c9d6e6")

body = ParagraphStyle("body", fontName="DV", fontSize=10.5, leading=15, textColor=INK,
                      alignment=TA_JUSTIFY, spaceAfter=7)
bullet = ParagraphStyle("bullet", parent=body, leftIndent=14, bulletIndent=3, spaceAfter=3)
h1 = ParagraphStyle("h1", fontName="DVS-B", fontSize=17, leading=22, textColor=ACCENT,
                    spaceBefore=6, spaceAfter=10)
h2 = ParagraphStyle("h2", fontName="DV-B", fontSize=12.5, leading=17, textColor=INK,
                    spaceBefore=10, spaceAfter=5)
h3 = ParagraphStyle("h3", fontName="DV-B", fontSize=10.5, leading=14, textColor=INK,
                    spaceBefore=6, spaceAfter=3)
cap = ParagraphStyle("cap", fontName="DV-I", fontSize=9, leading=12, textColor=MUTED,
                     alignment=TA_LEFT, spaceBefore=3, spaceAfter=10)
cell = ParagraphStyle("cell", fontName="DV", fontSize=8, leading=10, textColor=INK)
cellb = ParagraphStyle("cellb", parent=cell, fontName="DV-B")
small = ParagraphStyle("small", parent=body, fontSize=9, leading=12.5)
ref = ParagraphStyle("ref", parent=body, fontSize=9.5, leading=13, leftIndent=18,
                     firstLineIndent=-18, alignment=TA_LEFT, spaceAfter=4)

ABBR = {"Decision Tree": "DT", "Logistic Regression": "LR", "Bagging": "Bag",
        "Random Forest": "RF", "Extra Trees": "ET", "Random Subspace": "RSub",
        "AdaBoost": "Ada", "Gradient Boosting": "GB", "XGBoost": "XGB",
        "LightGBM": "LGBM", "Soft Voting": "Vote", "Classical Stacking": "CStk",
        "Ensemble Stacking": "EStk", "Multi-level Stacking": "MStk"}


class Doc(SimpleDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ("h1", "h2"):
            lvl = 0 if f.style.name == "h1" else 1
            key = f"h{id(f)}"
            self.canv.bookmarkPage(key)
            self.notify("TOCEntry", (lvl, f.getPlainText(), self.page, key))


def on_page(c, d):
    if d.page == 1:
        return
    c.saveState()
    c.setFont("DV", 8)
    c.setFillColor(MUTED)
    c.drawString(2 * cm, 1.2 * cm, "Ensemble learning for disease prediction — comparative study")
    c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"{d.page}")
    c.restoreState()


def P(t, s=body):
    return Paragraph(t, s)


def B(items):
    return [Paragraph(i, bullet, bulletText="•") for i in items]


def fig(name, caption, width=16.5):
    from PIL import Image as PI
    im = PI.open(F / name)
    w, h = im.size
    img = Image(str(F / name), width=width * cm, height=width * cm * h / w)
    return KeepTogether([img, P(caption, cap)])


def table(data, col_widths=None, header_rows=1, font=8, zebra=True, bold_max=None,
          align_right_from=1):
    rows = []
    for r_i, row in enumerate(data):
        st = cellb if r_i < header_rows else cell
        rows.append([Paragraph(str(v), ParagraphStyle("c", parent=st, fontSize=font,
                                                      leading=font + 2.2)) for v in row])
    t = Table(rows, colWidths=col_widths, repeatRows=header_rows, hAlign="LEFT")
    style = [("BACKGROUND", (0, 0), (-1, header_rows - 1), HEAD_BG),
             ("LINEBELOW", (0, header_rows - 1), (-1, header_rows - 1), 0.8, ACCENT),
             ("LINEBELOW", (0, -1), (-1, -1), 0.6, RULE),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
             ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    if zebra:
        for i in range(header_rows, len(data)):
            if (i - header_rows) % 2 == 1:
                style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f6f8fb")))
    if bold_max:
        for (r, c) in bold_max:
            style.append(("BACKGROUND", (c, r), (c, r), colors.HexColor("#cce3fd")))
    t.setStyle(TableStyle(style))
    return t


def matrix_table(name, fmt="{:.3f}", font=7.2):
    m = pd.read_csv(T / name, index_col=0)
    head = ["Data"] + [ABBR[c] for c in m.columns]
    data = [head]
    marks = []
    for i, (ds, row) in enumerate(m.iterrows(), start=1):
        rr = row.round(3)
        data.append([ds] + [fmt.format(v) for v in row.values])
        for j, v in enumerate(rr.values, start=1):
            if v == rr.max():
                marks.append((i, j))
    mean = m.mean()
    data.append(["Mean"] + [fmt.format(v) for v in mean.values])
    w = [1.1 * cm] + [1.12 * cm] * len(m.columns)
    t = table(data, w, font=font, bold_max=marks)
    t.setStyle(TableStyle([("LINEABOVE", (0, len(data) - 1), (-1, len(data) - 1), 0.8, ACCENT),
                           ("FONTNAME", (0, len(data) - 1), (-1, len(data) - 1), "DV-B")]))
    return t


ABBR_NOTE = ("DT = Decision Tree, LR = Logistic Regression, Bag = Bagging, RF = Random Forest, "
             "ET = Extra Trees, RSub = Random Subspace, Ada = AdaBoost, GB = Gradient Boosting, "
             "XGB = XGBoost, LGBM = LightGBM, Vote = Soft Voting, CStk = Classical Stacking, "
             "EStk = Ensemble Stacking, MStk = Multi-level Stacking. Shaded cells: best value on "
             "the dataset (ties included).")


# ============================================================================
story = []

# ---------------------------------------------------------------- cover
story += [Spacer(1, 3.2 * cm),
          P("Advanced Machine Learning — Project 2", ParagraphStyle(
              "k", fontName="DV-B", fontSize=11, textColor=MUTED, spaceAfter=14)),
          P("Ensemble Learning for Disease Prediction", ParagraphStyle(
              "t", fontName="DVS-B", fontSize=28, leading=34, textColor=ACCENT, spaceAfter=10)),
          P("A comparative evaluation of bagging, boosting, voting and stacking on ten "
            "Kaggle / UCI disease datasets", ParagraphStyle(
                "st", fontName="DVS", fontSize=15, leading=20, textColor=INK, spaceAfter=30)),
          P("Reproduction and extension of: Mahajan P., Uddin S., Hajati F., Moni M.A., Gide E. "
            "(2024). <i>A comparative evaluation of machine learning ensemble approaches for disease "
            "prediction using multiple datasets.</i> Health and Technology 14(3), 597–613. "
            "doi:10.1007/s12553-024-00835-w", small),
          Spacer(1, 2.5 * cm),
          table([["Course", "Advanced Machine Learning"],
                 ["Project", "Project 2 — Ensemble Learning (classification)"],
                 ["Group members", "[Name 1] · [Name 2] · [Name 3]"],
                 ["Supervisor", "[Professor name]"],
                 ["Date", "December 2026"],
                 ["Deliverables", "Report (this PDF) · source code (.py + .ipynb) · "
                                  "presentation (.pptx) · README · dataset references"]],
                [3.5 * cm, 12.5 * cm], header_rows=0, font=9.5, zebra=False),
          PageBreak()]

# ---------------------------------------------------------------- abstract + toc
story += [P("Abstract", h2),
          P("Ensemble methods combine several classifiers to obtain predictions that are more "
            "accurate and more stable than those of any single model. Following Mahajan et al. "
            "(2024), we compare 12 ensemble variants — four bagging methods (Bagging, Random Forest, "
            "Extra Trees, Random Subspace), four boosting methods (AdaBoost, Gradient Boosting, "
            "XGBoost, LightGBM), soft voting and three stacking architectures (classical, "
            "ensemble-of-ensembles and multi-level) — against a decision tree and a logistic "
            "regression baseline on ten public heart, liver, diabetes, kidney and skin disease "
            "datasets. Unlike the reference article, which reports win counts on a single split, "
            "we use nested cross-validation (5 outer × 3 inner folds), report accuracy, precision, "
            "recall, F1, ROC-AUC and confusion matrices, and test significance with the "
            "Friedman, Nemenyi and Wilcoxon procedures."),
          P("Stacking of strong, heterogeneous ensembles obtains the best average rank on accuracy "
            "(4.55 of 14), F1 (4.65) and ROC-AUC (4.80), followed by multi-level stacking, Extra "
            "Trees, soft voting and Random Forest. This agrees with the reference article's main "
            "conclusion. However, the leading five models differ by less than 0.4 percentage "
            "points of mean accuracy and are statistically indistinguishable (Nemenyi critical "
            "difference = 6.27 ranks). What the tests do support is that these ensembles "
            "significantly outperform a single decision tree. Two sensitivity analyses show that "
            "data problems matter more than the choice of ensemble: duplicated rows inflate the "
            "accuracy of tree ensembles on one heart dataset by 15–21 points, and a leakage-prone "
            "follow-up-time feature accounts for roughly 0.25 of F1 on the heart-failure data."),
          Spacer(1, 6)]
toc = TableOfContents()
toc.levelStyles = [ParagraphStyle("t1", fontName="DV-B", fontSize=10, leading=15, leftIndent=0),
                   ParagraphStyle("t2", fontName="DV", fontSize=9.5, leading=13, leftIndent=14,
                                  textColor=MUTED)]
story += [P("Contents", h2), toc, PageBreak()]

# ---------------------------------------------------------------- 1 introduction
story += [P("1. Introduction", h1),
          P("1.1 Problem definition and context", h2),
          P("Chronic diseases such as coronary heart disease, diabetes, chronic kidney disease and "
            "liver disease are among the leading causes of death and disability worldwide. Most "
            "of them progress silently, so the earlier they are detected the cheaper and more "
            "effective the treatment. Routinely collected clinical data — laboratory results, vital "
            "signs, symptoms and demographics — contain much of the information a clinician uses to "
            "decide whether a patient is at risk. Supervised machine learning can turn such records "
            "into a decision-support tool: given a patient's feature vector <b>x</b>, predict the "
            "probability that the patient has (or will develop) the disease, <i>y</i> = 1."),
          P("Formally each dataset is a set of <i>n</i> labelled patients {(<b>x</b><sub>i</sub>, "
            "<i>y</i><sub>i</sub>)}, with <b>x</b><sub>i</sub> mixing numeric and categorical "
            "attributes and <i>y</i><sub>i</sub> a binary diagnosis (one dataset has six classes). "
            "The task is to learn a classifier <i>f</i> that generalises to unseen patients, measured "
            "with accuracy, precision, recall, F1-score and the confusion matrix."),
          P("1.2 Motivation", h2),
          P("Single classifiers have well-known weaknesses on clinical tabular data: decision trees "
            "have high variance (small changes in the sample change the tree), linear models have "
            "high bias when relationships are non-linear, and medical datasets are usually small, "
            "noisy, partly missing and imbalanced. <b>Ensemble learning</b> addresses these problems "
            "by training several base learners and combining them. Bagging averages models trained "
            "on bootstrap samples to reduce variance; boosting fits learners sequentially to the "
            "errors of their predecessors to reduce bias; stacking learns how to combine "
            "heterogeneous models with a meta-learner."),
          P("Many disease-prediction papers report that \"their\" ensemble wins, but they use "
            "different datasets, splits and metrics, so the results cannot be compared. Mahajan et "
            "al. (2024) addressed this gap by comparing 15 ensemble variants on 16 datasets under one "
            "protocol. Their study is the reference for this project."),
          P("1.3 Objectives", h2)] + B([
            "Analyse the reference article and its related work (Section 2).",
            "Rebuild a comparable benchmark from the article's public datasets, document every "
            "data-quality problem and clean the data reproducibly (Section 3).",
            "Implement and justify 14 models covering the bagging, boosting, voting and stacking "
            "families, including the multi-level stacking variant highlighted by the article "
            "(Sections 4–5).",
            "Evaluate them with a protocol that avoids the optimistic bias of tuning and testing "
            "on the same data (nested cross-validation), with accuracy, precision, recall, F1, "
            "ROC-AUC and confusion matrices (Section 6).",
            "Compare the methods statistically (Friedman, Nemenyi, Wilcoxon), relate the findings "
            "to the article, and analyse when ensembles help and when they do not (Section 7)."]) + [
          PageBreak()]

# ---------------------------------------------------------------- 2 literature
story += [P("2. Literature Review", h1),
          P("2.1 The reference article", h2),
          P("Mahajan, Uddin, Hajati, Moni and Gide (CQUniversity, University of Sydney, Victoria "
            "University, University of Queensland) published <i>A comparative evaluation of machine "
            "learning ensemble approaches for disease prediction using multiple datasets</i> in "
            "<i>Health and Technology</i> (vol. 14, no. 3, pp. 597–613, 2024). It extends the "
            "authors' earlier systematic review (Mahajan et al., 2023), which surveyed 45 articles "
            "(2016–2023) applying bagging, boosting, stacking and voting to five common diseases and "
            "found stacking most often reported as the most accurate approach."),
          P("<b>Data.</b> Sixteen datasets from Kaggle and the UCI repository: four heart datasets "
            "(D1–D4), three liver (D5–D7), four diabetes (D8–D11), three kidney (D12–D14) and two "
            "skin-disease datasets (D15–D16), from 90 to 10 015 instances and 6 to 35 attributes."),
          P("<b>Methods.</b> Fifteen ensemble variants grouped in three families: "
            "<i>bagging</i> (classical bagging, decision tree, random forest, extra trees, dagging, "
            "random subspace), <i>boosting</i> (classical boosting, AdaBoost, CatBoost, XGBoost, "
            "LightGBM, LogitBoost) and <i>stacking</i> (classical, two-level and multi-level). "
            "Categorical features were label-encoded, data were cleaned and normalised, split into "
            "training, validation and test sets, and hyper-parameters were tuned with GridSearchCV "
            "using five-fold cross-validation. Stacking fed first-level <i>predict_proba</i> outputs "
            "to a meta-model."),
          P("<b>Evaluation and findings.</b> Six measures were used: accuracy, precision, recall, F1, "
            "AUC and AUPRC. Rather than averages, the article tallies how often each variant is "
            "the best: multi-level stacking ranks first (50 wins), classical stacking second (48) "
            "and LogitBoost last (20). Classical stacking shows the largest relative percentage "
            "improvement (RPI) in accuracy (11.31 %), precision (16.81 %) and recall (21.50 %); "
            "multi-level stacking the largest RPI in AUC (9.56 %) and AUPRC (12.69 %); classical "
            "boosting the largest F1 RPI (7.06 %). The authors conclude that stacking outperforms "
            "bagging and boosting for disease prediction."),
          P("<b>Limitations stated by the authors.</b> The datasets are mostly balanced and may "
            "not represent real clinical data. Stacking and boosting are costly to compute and can "
            "overfit. Future work should cover real-world validation, interpretability, feature "
            "engineering, privacy and fairness."),
          P("2.2 Critical analysis of the article", h2),
          P("The article is a useful benchmark, but several methodological choices limit how "
            "strongly its ranking can be trusted, and they motivate our design:"),
          ] + B([
            "<b>Win counts instead of statistical tests.</b> Counting first places ignores the size "
            "of the differences: a variant that wins by 0.001 and one that wins by 0.10 score the "
            "same. Demšar (2006) recommends average ranks with the Friedman test and a post-hoc "
            "procedure such as Nemenyi; we apply them.",
            "<b>A single train/validation/test split.</b> With datasets of 90–600 patients one split "
            "gives a high-variance estimate. Nested cross-validation (Cawley &amp; Talbot, 2010) "
            "uses every patient for testing exactly once and keeps tuning separate from testing.",
            "<b>Unexamined data quality.</b> Several of the Kaggle datasets are known to contain "
            "duplicated rows or labels that are not diagnoses (Section 3.3). Such issues can change "
            "accuracy more than the choice of algorithm; we measure this explicitly.",
            "<b>Variant definitions.</b> \"Two-level\" and \"multi-level\" stacking, dagging and "
            "classical boosting are described only briefly, which makes an exact replication "
            "impossible. We give the exact composition of every ensemble (Table 3)."]) + [
          P("2.3 Related work and foundations", h2),
          P("<b>Bagging</b> (Breiman, 1996) trains <i>B</i> models on bootstrap samples and averages "
            "them, reducing the variance of unstable learners. <b>Random forests</b> (Breiman, 2001) "
            "add a random feature subset at each split to decorrelate the trees; <b>extremely "
            "randomized trees</b> (Geurts et al., 2006) also randomise the split thresholds; the "
            "<b>random subspace method</b> (Ho, 1998) trains each tree on a random subset of the "
            "features without bootstrapping."),
          P("<b>Boosting</b> builds an additive model sequentially. <b>AdaBoost</b> (Freund &amp; "
            "Schapire, 1997) re-weights misclassified samples; <b>gradient boosting</b> (Friedman, "
            "2001) fits each new tree to the negative gradient of a differentiable loss; "
            "<b>XGBoost</b> (Chen &amp; Guestrin, 2016) adds second-order optimisation and explicit "
            "regularisation; <b>LightGBM</b> (Ke et al., 2017) uses histogram-based, leaf-wise tree "
            "growth for speed."),
          P("<b>Stacked generalisation</b> (Wolpert, 1992) trains a meta-learner on out-of-fold "
            "predictions of diverse base learners, so that the combination itself is learned. "
            "<b>Voting</b> is the simplest combination: averaging predicted probabilities (soft "
            "voting) or majority labels (hard voting)."),
          P("In disease prediction, ensembles are popular because clinical tabular data are small "
            "and heterogeneous. The review by Mahajan et al. (2023) found stacking most accurate in "
            "most of the 45 studies it covered, while also noting strong variability across "
            "datasets. Chicco &amp; Jurman (2020) showed on the heart-failure dataset (our D04) that "
            "a random forest on just two features, serum creatinine and ejection fraction, performs "
            "almost as well as models using all features — a reminder that simple models can be "
            "competitive on such data. Methodologically, our study follows Demšar (2006) for the "
            "comparison of classifiers over many datasets and Cawley &amp; Talbot (2010) on selection "
            "bias in performance evaluation."),
          PageBreak()]

# ---------------------------------------------------------------- 3 datasets
ds = pd.read_csv(T / "datasets.csv")
rows = [["ID", "Dataset", "Disease", "Source", "n", "p", "cat.", "Classes (counts)", "Missing",
         "Minority %"]]
for _, r in ds.iterrows():
    rows.append([r.ID, r.Dataset, r.Disease, r.Source, r.Instances, r.Features, r.Categorical,
                 f"{r.Classes} ({r['Class counts']})", r["Missing cells"], r["Minority %"]])
story += [P("3. Dataset Description", h1),
          P("3.1 Datasets used", h2),
          P("Ten of the article's sixteen datasets could be obtained in verified original form and "
            "are used in this study. Their identifiers follow Table 2 of the article. D03u is a "
            "de-duplicated copy of D03 used only for a sensitivity analysis. Exact sources, file "
            "names and licences are listed in <i>data/DATASETS.md</i>; all files are shipped with "
            "the code, so no download is needed."),
          table(rows, [1.0 * cm, 3.7 * cm, 1.5 * cm, 2.0 * cm, 0.9 * cm, 0.7 * cm, 0.8 * cm,
                       2.6 * cm, 1.5 * cm, 1.7 * cm], font=7.5),
          P("Table 1 — Characteristics of the datasets (n = instances, p = features, cat. = "
            "categorical features; class counts are negative / positive for binary problems).", cap),
          fig("fig01_datasets.png", "Figure 1 — Class balance, size and dimensionality of the ten "
              "datasets. D04, D06 and D09 are the most imbalanced; D16 is the only multi-class "
              "problem (six erythemato-squamous diseases)."),
          P("3.2 Features and classes", h2)] + B([
            "<b>Heart (D01–D04).</b> D01–D03 contain the classical Cleveland-style attributes: age, "
            "sex, chest-pain type, resting blood pressure, cholesterol, fasting blood sugar, resting "
            "ECG, maximum heart rate, exercise-induced angina, ST depression (oldpeak), ST slope and, "
            "for D02/D03, number of major vessels and thalassemia. The target is the presence of "
            "coronary heart disease. D04 records 12 clinical variables of heart-failure patients "
            "(ejection fraction, serum creatinine, serum sodium, platelets, CPK, comorbidities, "
            "follow-up time); the target is death during follow-up.",
            "<b>Liver (D05, D06).</b> D05 (BUPA) has five blood tests (MCV, alkaline phosphatase, "
            "SGPT, SGOT, gamma-GT). D06 (ILPD) has age, gender, bilirubin, enzymes, proteins and "
            "albumin ratios; the target is liver disease.",
            "<b>Diabetes (D08, D09).</b> D08 contains 16 yes/no symptoms (polyuria, polydipsia, "
            "sudden weight loss, ...) plus age, collected by questionnaire at Sylhet Diabetes "
            "Hospital. D09 (Pima) has eight clinical measurements (glucose, BMI, insulin, pedigree "
            "function, ...) of Pima women.",
            "<b>Kidney (D12).</b> 24 laboratory and clinical attributes (specific gravity, albumin, "
            "blood urea, serum creatinine, haemoglobin, hypertension, ...) — 13 categorical, 11 "
            "numeric — for 400 patients; target: chronic kidney disease.",
            "<b>Skin (D16).</b> 12 clinical and 22 histopathological attributes rated 0–3, plus "
            "age; six disease classes."]) + [
          P("3.3 Data-quality problems found and how they were handled", h2),
          table([["Dataset", "Problem", "Treatment"],
                 ["D01", "Zero cholesterol / blood pressure (impossible values encoding \"missing\"); "
                         "the 1190-row release contains 272 exact duplicates",
                  "Zeros → missing, imputed in CV; the de-duplicated 918-row release is used"],
                 ["D03", "Only 302 of 1025 rows are unique (723 duplicates of Cleveland records)",
                  "Kept as in the article; sensitivity run on the de-duplicated version (D03u)"],
                 ["D04", "'time' (follow-up period) is partly a consequence of the outcome "
                         "(patients who die early have short follow-up); the file is sorted by time",
                  "Kept as in the article; sensitivity run without 'time' (D04t); shuffled CV "
                  "everywhere"],
                 ["D05", "The UCI 'selector' column used as label in the article is a train/test "
                         "flag, not a diagnosis (McDermott &amp; Forsyth, 2016)",
                  "PMLB release used: target derived from the 'drinks' attribute (176/169)"],
                 ["D06", "Missing values (41 cells in the mirror used); 2.5:1 class imbalance",
                  "Imputation in CV; macro-F1 used for tuning; specificity reported"],
                 ["D09", "Zeros for glucose, blood pressure, skin thickness, insulin, BMI (652 cells)",
                  "Zeros → missing, median-imputed inside CV"],
                 ["D12", "≈ 10 % missing cells; text artefacts ('\\tckd', '\\t?'); numbers stored "
                         "as text", "Cleaning in the loader; imputation in CV"]],
                [1.8 * cm, 7.8 * cm, 7.0 * cm], font=8),
          P("Table 2 — Data-quality issues and their treatment.", cap),
          P("<b>Not reproduced.</b> D07 (COVID-19 effect on liver cancer), D10 (Diabetes 2019), "
            "D11 (Diabetic Retinopathy Debrecen), D13 (a 13-attribute derivative of D12), D14 "
            "(kidney stone) and D15 (HAM10000 metadata) could not be obtained in a verified form "
            "from the build environment. The code is data-driven: adding a dataset only requires a "
            "file in <i>data/raw/</i> and a ten-line loader."),
          PageBreak()]

# ---------------------------------------------------------------- 4 methodology
story += [P("4. Methodology", h1),
          P("4.1 Overview", h2),
          P("For every dataset and every model the same pipeline is applied: (1) dataset-specific "
            "cleaning in the loader (Table 2); (2) a preprocessing step fitted on training data "
            "only; (3) the classifier, whose hyper-parameters are selected in an inner "
            "cross-validation; (4) evaluation on the outer test fold. Results are then aggregated "
            "over folds and datasets and compared statistically."),
          P("4.2 Preprocessing", h2),
          P("Numeric features are median-imputed and standardised (z-scores); categorical "
            "features are imputed with the most frequent value and one-hot encoded. Both steps are "
            "inside a scikit-learn <i>Pipeline</i> so that medians, means and categories are learned "
            "from the training folds only — fitting them on the full dataset would leak test "
            "information. Standardisation is irrelevant for trees but required for logistic "
            "regression, SVM and k-NN, which appear inside the voting and stacking ensembles. No "
            "resampling (e.g. SMOTE) is used, to stay close to the article and to keep the "
            "metrics interpretable at the natural prevalence; imbalance is handled through the "
            "choice of tuning metric (macro-F1) and through the reported metrics."),
          P("4.3 Algorithms", h2),
          P("<b>Baselines.</b> A CART decision tree (the base learner of most ensembles, hence the "
            "natural reference for the relative improvement) and an L2-regularised logistic "
            "regression (a strong, well-calibrated linear model)."),
          P("<b>Bagging family — variance reduction.</b> Given <i>B</i> models "
            "<i>f</i><sub>b</sub> trained on bootstrap samples, bagging predicts "
            "<i>f</i>(<b>x</b>) = (1/<i>B</i>) Σ<sub>b</sub> <i>f</i><sub>b</sub>(<b>x</b>). If the "
            "models have variance σ² and pairwise correlation ρ, the variance of the average is "
            "ρσ² + (1 − ρ)σ²/<i>B</i>: averaging helps most when the models are unstable and weakly "
            "correlated. Random Forest decorrelates the trees with random feature subsets at each "
            "split; Extra Trees additionally draws split thresholds at random (more bias, less "
            "variance); Random Subspace trains each tree on a fixed random subset of features "
            "without bootstrapping; classical Bagging uses full-feature trees."),
          P("<b>Boosting family — bias reduction.</b> Boosting builds "
            "<i>F</i><sub>M</sub>(<b>x</b>) = Σ<sub>m</sub> ν·<i>h</i><sub>m</sub>(<b>x</b>) "
            "stage-wise. AdaBoost (SAMME) re-weights misclassified samples and uses decision "
            "stumps. Gradient Boosting fits each tree <i>h</i><sub>m</sub> to the negative gradient "
            "of the log-loss. XGBoost uses a second-order Taylor expansion of the loss with L2 "
            "penalties on leaf weights; LightGBM grows trees leaf-wise on histogram-binned features. "
            "Learning rate ν, number of stages and tree size control the bias–variance trade-off."),
          P("<b>Voting.</b> Soft voting averages the class probabilities of five diverse models "
            "(random forest, XGBoost, logistic regression, RBF-SVM, k-NN). It needs no extra "
            "training and is a strong reference for stacking: stacking should only be preferred if "
            "<i>learning</i> the combination beats simple averaging."),
          P("<b>Stacking.</b> The base learners' out-of-fold class probabilities form a new feature "
            "matrix on which a meta-learner is trained. Three architectures are compared, mirroring "
            "the article's classical, two-level and multi-level variants:"),
          ] + B([
            "<b>Classical Stacking</b> — simple heterogeneous learners (depth-5 tree, k-NN, SVM, "
            "Gaussian naive Bayes, logistic regression) → logistic-regression meta-learner.",
            "<b>Ensemble Stacking</b> — strong ensembles and complementary learners (random forest, "
            "extra trees, XGBoost, SVM, k-NN) → logistic regression. This is a two-level "
            "stack of ensembles.",
            "<b>Multi-level Stacking</b> — six level-1 learners (RF, ET, LightGBM, SVM, k-NN, NB) "
            "→ a level-2 stack of three meta-learners (logistic regression, shallow random forest, "
            "shallow XGBoost) → a final logistic regression (three layers)."]) + [
          P("A logistic-regression meta-learner is used because the meta-features are few, "
            "strongly correlated probabilities; a regularised linear combiner is less prone to "
            "overfitting than a flexible one. Out-of-fold meta-features are produced with an "
            "internal stratified, <b>shuffled</b> 5-fold split (see Section 5.3 for why shuffling "
            "matters)."),
          P("4.4 Hyper-parameters", h2),
          P("Table 3 lists the configuration of every model. Grids are deliberately compact (2–8 "
            "combinations) and centred on the parameters that matter most for each family: "
            "ensemble size and learning rate, tree depth or leaves, and the amount of feature "
            "randomisation. Voting and stacking ensembles use fixed, sensible member settings and "
            "are not tuned: tuning every member inside a stack multiplies the cost by the size of "
            "the grid and, with a few hundred patients, mainly adds selection variance."),
          table([["Model", "Family", "Fixed configuration", "Grid searched (inner CV)"],
                 ["Decision Tree", "Baseline", "CART, Gini", "max_depth ∈ {3, 5, None}; min_samples_leaf ∈ {1, 5}"],
                 ["Logistic Regression", "Baseline", "L2, lbfgs", "C ∈ {0.1, 1, 10}"],
                 ["Bagging", "Bagging", "base = CART, bootstrap", "n_estimators ∈ {50, 100}; max_samples ∈ {0.7, 1.0}"],
                 ["Random Forest", "Bagging", "bootstrap", "n_estimators ∈ {100, 200}; max_features ∈ {√p, 0.5}; min_samples_leaf ∈ {1, 3}"],
                 ["Extra Trees", "Bagging", "random thresholds", "same grid as Random Forest"],
                 ["Random Subspace", "Bagging", "no bootstrap, CART", "n_estimators ∈ {50, 100}; max_features ∈ {0.5, 0.7}"],
                 ["AdaBoost", "Boosting", "SAMME, stumps", "n_estimators ∈ {50, 200}; learning_rate ∈ {0.1, 1}"],
                 ["Gradient Boosting", "Boosting", "log-loss", "n_estimators ∈ {100, 200}; learning_rate ∈ {0.05, 0.1}; max_depth ∈ {2, 3}"],
                 ["XGBoost", "Boosting", "subsample = colsample = 0.8", "n_estimators ∈ {100, 300}; learning_rate ∈ {0.05, 0.1}; max_depth ∈ {3, 5}"],
                 ["LightGBM", "Boosting", "min_child_samples = 10, bagging 0.8", "n_estimators ∈ {100, 300}; learning_rate ∈ {0.05, 0.1}; num_leaves ∈ {7, 15}"],
                 ["Soft Voting", "Voting", "RF(200) + XGB + LR + SVM + k-NN(7)", "— (not tuned)"],
                 ["Classical Stacking", "Stacking", "DT(5) + k-NN + SVM + NB + LR → LR", "—"],
                 ["Ensemble Stacking", "Stacking", "RF(200) + ET(200) + XGB + SVM + k-NN → LR", "—"],
                 ["Multi-level Stacking", "Stacking", "RF + ET + LGBM + SVM + k-NN + NB → [LR, RF(d3), XGB(d2)] → LR", "—"]],
                [3.1 * cm, 1.7 * cm, 5.4 * cm, 6.4 * cm], font=7.6),
          P("Table 3 — Models, fixed settings and hyper-parameter grids.", cap),
          P("4.5 Evaluation design", h2),
          P("<b>Nested cross-validation.</b> The outer loop is a stratified, shuffled 5-fold split; "
            "each outer training part (80 %) is searched with a stratified 3-fold GridSearchCV, the "
            "best configuration is refitted on the whole outer training part and scored once on "
            "the outer test fold. Hyper-parameters are thus never chosen on the data used to "
            "report performance, which removes the optimistic selection bias described by Cawley "
            "&amp; Talbot (2010). Stratification keeps the class ratio in every fold, which matters "
            "for the small minority classes of D04, D06 and D16."),
          P("<b>Tuning metric.</b> Macro-F1 (the unweighted mean of the F1 of each class) is used in "
            "the inner search. Accuracy would favour models that predict the majority class on "
            "imbalanced data; macro-F1 rewards models that are good on both classes."),
          P("<b>Reported metrics.</b> With TP, TN, FP, FN the confusion-matrix counts (positive = "
            "disease): Accuracy = (TP+TN)/n; Precision = TP/(TP+FP); Recall (sensitivity) = "
            "TP/(TP+FN); F1 = 2·Precision·Recall/(Precision+Recall); ROC-AUC = probability that a "
            "random diseased patient receives a higher score than a random healthy one. For the "
            "six-class D16, precision, recall and F1 are macro-averaged and AUC is one-vs-rest. "
            "Confusion matrices are pooled over the five outer test folds, so each patient is "
            "predicted exactly once; from them we also derive specificity = TN/(TN+FP) and "
            "balanced accuracy = (sensitivity + specificity)/2."),
          P("4.6 Statistical comparison", h2),
          P("Following Demšar (2006), models are ranked on each dataset (1 = best, ties averaged) and "
            "the ranks averaged over the <i>N</i> = 10 datasets. The Friedman test checks whether "
            "all <i>k</i> = 14 models have equal average rank; we also report the less conservative "
            "Iman–Davenport F statistic. If the null hypothesis is rejected, the Nemenyi post-hoc "
            "test declares two models different when their average ranks differ by more than the "
            "critical difference CD = q<sub>α</sub>·√(k(k+1)/(6N)), with q<sub>0.05</sub> = 3.354 "
            "for k = 14, giving CD = 6.27. As a complementary, more powerful pairwise check, the "
            "best model is compared with each other model with the Wilcoxon signed-rank test, with "
            "Holm correction for 13 comparisons. Finally, to relate to the article, we report the "
            "number of datasets on which each model is best and the relative percentage improvement "
            "over the decision tree: RPI = 100·(m<sub>model</sub> − m<sub>DT</sub>)/m<sub>DT</sub>, "
            "averaged over datasets."),
          PageBreak()]

# ---------------------------------------------------------------- 5 implementation
story += [P("5. Implementation", h1),
          P("5.1 Tools and libraries", h2),
          table([["Component", "Library (version used)", "Role"],
                 ["Language", "Python 3.13", "—"],
                 ["Data handling", "pandas 3.0, NumPy 2.5", "loading, cleaning, result tables"],
                 ["Models & CV", "scikit-learn 1.9", "pipelines, CART, LR, SVM, k-NN, NB, bagging, RF, ET, "
                  "AdaBoost, GB, voting, stacking, GridSearchCV"],
                 ["Gradient boosting", "XGBoost 3.4, LightGBM 4.7", "XGBoost and LightGBM classifiers"],
                 ["Statistics", "SciPy", "Friedman, Wilcoxon, studentized range (Nemenyi)"],
                 ["Parallelism", "joblib", "outer folds run in parallel"],
                 ["Figures", "matplotlib", "all charts (validated colour-blind-safe palette)"],
                 ["Notebook / report", "Jupyter, nbformat, ReportLab", "walkthrough and this report"]],
                [3.2 * cm, 4.6 * cm, 8.8 * cm], font=8),
          P("Table 4 — Software stack.", cap),
          P("5.2 Architecture", h2),
          P("The code is organised as a small package with one responsibility per module; a single "
            "command-line entry point runs everything:"),
          table([["File", "Responsibility"],
                 ["src/datasets.py", "One loader per dataset: reads the raw file, applies the cleaning of "
                  "Table 2, declares the categorical columns, returns a DatasetBundle (X, y, metadata)."],
                 ["src/models.py", "Preprocessing (ColumnTransformer) and the 14 models with their grids; "
                  "FAMILY mapping used for colours and family statistics."],
                 ["src/evaluate.py", "Nested CV runner: for each model, the 5 outer folds run in parallel; each "
                  "fold tunes, refits, predicts and stores metrics, chosen parameters and out-of-fold "
                  "predictions. Results are appended to CSV, so an interrupted run resumes."],
                 ["src/analysis.py", "Aggregation, ranks, Friedman/Nemenyi/Wilcoxon, RPI, sensitivity tables, "
                  "all figures."],
                 ["run_experiments.py", "CLI: --datasets, --models, --jobs, --analyse-only, --fresh."],
                 ["notebooks/*.ipynb", "Narrated, executed walkthrough with a live demo of the protocol."]],
                [3.6 * cm, 13.0 * cm], font=8),
          P("Table 5 — Code architecture.", cap),
          P("Data flow: <i>loader → Pipeline(preprocess, classifier) → GridSearchCV (inner) → "
            "outer-fold scoring → fold_metrics.csv / oof_predictions.csv → analysis → tables and "
            "figures</i>. Every random component uses seed 42, so a re-run reproduces the numbers "
            "in this report exactly."),
          P("5.3 An implementation pitfall worth reporting", h2),
          P("The first complete run produced surprisingly poor stacking results on D04 (F1 = 0.38 "
            "for multi-level stacking against 0.75 for a random forest). The cause was "
            "scikit-learn's default <i>cv=5</i> inside <i>StackingClassifier</i>, which creates "
            "<b>unshuffled</b> stratified folds. The D04 file is sorted by follow-up time, and "
            "deaths are concentrated among short follow-ups (87 % of the first 60 rows versus 14 % "
            "of the last 150). Unshuffled internal folds therefore produced meta-features from "
            "base models trained on a differently distributed part of the data, and the "
            "meta-learner learned a wrong combination. Replacing the default with a shuffled "
            "StratifiedKFold fixed the problem (multi-level F1 0.38 → 0.75, ensemble stacking "
            "0.54 → 0.74, classical stacking 0.58 → 0.68) and only marginally changed the other "
            "datasets. Lesson: stacking depends on its internal CV and is fragile with ordered data."),
          P("5.4 Running time", h2),
          P("The complete study (10 datasets + 2 sensitivity variants × 14 models × 5 outer folds, "
            "with inner grid searches) runs in under 20 minutes on two CPU cores. Mean training "
            "time per outer fold is reported in Section 7.7."),
          Spacer(1, 8)]

# ---------------------------------------------------------------- 6 experiments
hp = pd.read_csv(T / "selected_hyperparameters.csv")
hp_rows = [["Model", "Parameter", "Most selected value", "Share of the 50 folds"]]
for _, r in hp.iterrows():
    v = "None" if pd.isna(r.most_selected) else r.most_selected
    hp_rows.append([r.model, r.parameter, v, r.share])
story += [P("6. Experiments", h1),
          P("6.1 Experimental protocol", h2),
          table([["Item", "Setting"],
                 ["Datasets", "10 main (D01–D06, D08, D09, D12, D16) + 2 sensitivity variants (D03u, D04t)"],
                 ["Models", "14 (2 baselines, 4 bagging, 4 boosting, 1 voting, 3 stacking)"],
                 ["Outer validation", "Stratified 5-fold, shuffled, seed 42 → 50 test folds per model over the 10 datasets"],
                 ["Inner validation", "Stratified 3-fold GridSearchCV on the outer training part, scoring = macro-F1"],
                 ["Stacking internal CV", "Stratified 5-fold, shuffled, seed 42 (out-of-fold predict_proba)"],
                 ["Metrics", "Accuracy, precision, recall, F1, ROC-AUC (mean ± std over outer folds); pooled "
                  "confusion matrices; sensitivity, specificity, balanced accuracy; training time"],
                 ["Statistics", "Average ranks, Friedman + Iman–Davenport, Nemenyi CD (α = 0.05), Wilcoxon + Holm"],
                 ["Hardware", "2 CPU cores, no GPU"]],
                [3.6 * cm, 13.0 * cm], font=8),
          P("Table 6 — Experimental protocol.", cap),
          P("6.2 Sensitivity experiments", h2)] + B([
            "<b>Duplicates (D03 vs D03u).</b> The same 14 models are evaluated on D03 after removing "
            "exact duplicate rows. Any drop in performance measures how much duplicated patients "
            "appearing in both training and test folds inflate the scores.",
            "<b>Leakage-prone feature (D04 vs D04t).</b> The follow-up time is removed from D04. "
            "Follow-up is only known after the event, so it cannot be used for prediction at "
            "admission; the drop measures how much of the performance it explains."]) + [
          P("6.3 Hyper-parameters selected by the inner search", h2),
          P("Table 7 shows, for each tuned model, the value selected most often across the 50 "
            "outer training sets. The search consistently prefers <b>smaller, more regularised</b> "
            "models — 100 rather than 200–300 estimators, depth-3 XGBoost trees, 7 leaves for "
            "LightGBM, learning rate 0.05, √p features for the random forest. This is expected with a "
            "few hundred patients: extra capacity mostly fits noise. Selections are not unanimous "
            "(typically 25–38 of 50), which shows that the performance surface is flat around the "
            "optimum and that tuning matters less than model family on these data."),
          table(hp_rows, [3.6 * cm, 3.4 * cm, 3.6 * cm, 3.6 * cm], font=7.8),
          P("Table 7 — Most frequently selected hyper-parameter values (inner 3-fold GridSearchCV, "
            "50 outer training sets). For the decision tree, None = unlimited depth.", cap),
          Spacer(1, 8)]

# ---------------------------------------------------------------- 7 results
rk = pd.read_csv(T / "average_ranks.csv", index_col=0)
mean = pd.read_csv(T / "mean_over_datasets.csv", index_col=0)
rk_rows = [["Model", "Family", "Acc.", "Prec.", "Rec.", "F1", "AUC", "Mean rank", "Mean acc.",
            "Mean F1", "Mean AUC"]]
for m, r in rk.iterrows():
    rk_rows.append([m, r.Family, f"{r.Accuracy:.2f}", f"{r.Precision:.2f}", f"{r.Recall:.2f}",
                    f"{r['F1-score']:.2f}", f"{r['ROC-AUC']:.2f}",
                    f"{r['Mean rank (all metrics)']:.2f}", f"{mean.loc[m, 'Accuracy']:.3f}",
                    f"{mean.loc[m, 'F1-score']:.3f}", f"{mean.loc[m, 'ROC-AUC']:.3f}"])
best = pd.read_csv(T / "best_counts.csv", index_col=0)
best_rows = [["Model", "Acc.", "Prec.", "Rec.", "F1", "AUC", "Total"]] + \
    [[m] + [int(v) for v in r.values] for m, r in best.iterrows()]
fr = pd.read_csv(T / "friedman_nemenyi.csv")
fr_rows = [["Metric", "Friedman χ²", "p-value", "Iman–Davenport F", "p-value", "CD (α=0.05)",
            "Best model (avg rank)"]]
for _, r in fr.iterrows():
    fr_rows.append([r.metric, f"{r.friedman_chi2:.2f}", f"{r.friedman_p:.4f}",
                    f"{r.iman_davenport_F:.2f}", f"{r.iman_davenport_p:.5f}",
                    f"{r.critical_difference:.2f}", f"{r.best_model} ({r.best_avg_rank:.2f})"])
rpi = pd.read_csv(T / "rpi_vs_decision_tree.csv", index_col=0)
rpi_rows = [["Model", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC"]] + \
    [[m] + [f"{v:+.2f} %" for v in r.values] for m, r in rpi.iterrows()]
fam = pd.read_csv(T / "family_summary.csv", index_col=0)
fam_rows = [["Family", "Accuracy", "Precision", "Recall", "F1", "ROC-AUC", "Mean rank"]] + \
    [[f] + [f"{v:.3f}" for v in r.values[:-1]] + [f"{r.values[-1]:.2f}"] for f, r in fam.iterrows()]
ft = pd.read_csv(T / "fit_time_seconds.csv", index_col=0)
ft_rows = [["Model", "Mean (s)", "Median (s)", "Max (s)", "Tuned?"]] + \
    [[m, f"{r['mean']:.2f}", f"{r['median']:.2f}", f"{r['max']:.2f}",
      "no" if m in ("Soft Voting", "Classical Stacking", "Ensemble Stacking",
                    "Multi-level Stacking") else "yes (grid)"] for m, r in ft.iterrows()]
dup = pd.read_csv(T / "sensitivity_duplicates_D03.csv", index_col=0)
dup_rows = [["Model", "D03 (1025 rows)", "D03u (302 unique)", "Drop (points)"]] + \
    [[m, f"{r.D03:.3f}", f"{r.D03u:.3f}", f"{r['drop (pp)']:.1f}"] for m, r in dup.iterrows()]
tim = pd.read_csv(T / "sensitivity_time_D04.csv", index_col=0)
tim_rows = [["Model", "Acc. D04", "Acc. D04t", "F1 D04", "F1 D04t", "AUC D04", "AUC D04t"]] + \
    [[m] + [f"{v:.3f}" for v in r.values] for m, r in tim.iterrows()]
spec = pd.read_csv(T / "matrix_specificity.csv", index_col=0)
bal = pd.read_csv(T / "matrix_balanced_accuracy.csv", index_col=0)
sb_rows = [["Model", "D06 sensitivity", "D06 specificity", "D06 balanced acc.",
            "Mean balanced acc. (9 binary datasets)"]]
oo = pd.read_csv(T / "oof_sensitivity_specificity.csv")
for m in bal.columns:
    g = oo[(oo.dataset == "D06") & (oo.model == m)].iloc[0]
    sb_rows.append([m, f"{g.sensitivity:.3f}", f"{g.specificity:.3f}",
                    f"{g.balanced_accuracy:.3f}", f"{bal[m].mean():.3f}"])

story += [P("7. Results and Discussion", h1),
          P("7.1 Performance on each dataset", h2),
          P("Table 8 and Figure 2 give the mean accuracy of every model on every dataset (mean over "
            "the five outer test folds). Three groups of datasets stand out:"),
          ] + B([
            "<b>Easy, nearly separable problems</b> (D03, D08, D12, D16): most ensembles reach "
            "0.96–1.00. The differences are within one or two patients per fold and carry little "
            "information.",
            "<b>Moderate problems</b> (D01, D02, D04): the best ensembles gain 4–6 points of "
            "accuracy over the tree, and the winner changes from dataset to dataset.",
            "<b>Hard, noisy problems</b> (D05, D06, D09): every model stays below 0.78 accuracy. "
            "By accuracy, the best model on D05 and D09 is <i>logistic regression</i>: when the signal is "
            "weak and close to linear, ensembles of trees have nothing extra to exploit."]) + [
          matrix_table("matrix_accuracy.csv"),
          P("Table 8 — Mean accuracy (nested 5-fold CV). " + ABBR_NOTE, cap),
          fig("fig02_heatmap_accuracy.png", "Figure 2 — Accuracy heatmap (darker = higher; bold = "
              "best on the dataset)."),
          matrix_table("matrix_f1.csv"),
          P("Table 9 — Mean F1-score of the positive (disease) class; macro-F1 for D16. Standard "
            "deviations, precision, recall and ROC-AUC matrices are in Appendix A and in "
            "<i>results/tables/</i>.", cap),
          P("Two notable failures appear in Table 9. AdaBoost with decision stumps collapses on "
            "the six-class D16 (accuracy 0.784, macro-F1 0.594 against 0.97–0.99 for the other "
            "ensembles): one-split stumps cannot separate six classes that need interactions of "
            "several histopathological features, so boosting stalls. Random Subspace is weakest on "
            "D04 (F1 0.606): with only 12 features, half-feature subsets often omit both key "
            "predictors (ejection fraction and serum creatinine, Chicco &amp; Jurman, 2020)."),
          P("7.2 Aggregate comparison and average ranks", h2),
          table(rk_rows, [3.4 * cm, 1.5 * cm, 1.0 * cm, 1.0 * cm, 1.0 * cm, 1.0 * cm, 1.0 * cm,
                          1.4 * cm, 1.4 * cm, 1.4 * cm, 1.4 * cm], font=7.6),
          P("Table 10 — Average rank over the 10 datasets per metric (1 = best) and mean score. "
            "Sorted by mean rank over the five metrics.", cap),
          fig("fig04_average_ranks.png", "Figure 3 — Average ranks for accuracy and F1, coloured by "
              "family."),
          P("<b>Ensemble stacking is the best model on average</b>: it has the best average rank on "
            "accuracy (4.55), F1 (4.65) and ROC-AUC (4.80), and the highest mean accuracy (0.854) "
            "and F1 (0.844). Multi-level stacking is a close second (accuracy rank 4.90, F1 rank "
            "4.70), followed by Extra Trees, soft voting and Random Forest. The single decision tree "
            "is last on every metric (rank 12.4). Logistic regression is surprisingly competitive "
            "(rank 6.4 on accuracy, ahead of all boosting methods) — further evidence that several "
            "of these clinical datasets are close to linearly separable."),
          P("Two points temper the ranking. First, the absolute differences at the top are tiny: "
            "the five leading models are within <b>0.4 percentage points</b> of mean accuracy "
            "(0.850–0.854) and 0.3 points of mean F1. Second, classical stacking of <i>weak</i> "
            "learners (rank 7.0–7.5) does not benefit from the meta-learner nearly as much as "
            "stacking of <i>strong</i> ensembles: the quality and diversity of the base learners "
            "matter more than the stacking mechanism itself."),
          P("7.3 How often is each model the best?", h2),
          P("Table 11 reproduces the article's counting approach. Extra Trees (12 wins over 5 "
            "metrics × 10 datasets) and multi-level stacking (11) collect the most first places, "
            "followed by logistic regression (9) and XGBoost (8). Ensemble stacking, best on "
            "average rank, wins only 6 times: it is rarely the very best but almost never poor. "
            "This illustrates why win counts and average ranks can disagree, and why the latter "
            "are preferred for conclusions."),
          table(best_rows, [4.0 * cm] + [1.6 * cm] * 6, font=8),
          P("Table 11 — Number of datasets on which each model is best (ties counted for every "
            "tied model).", cap),
          P("7.4 Statistical significance", h2),
          table(fr_rows, [1.9 * cm, 2.0 * cm, 1.6 * cm, 2.6 * cm, 1.6 * cm, 2.0 * cm, 4.9 * cm],
                font=7.8),
          P("Table 12 — Friedman and Iman–Davenport tests (k = 14 models, N = 10 datasets) and the "
            "Nemenyi critical difference.", cap),
          P("The Friedman test rejects the hypothesis that all 14 models perform equally on every "
            "metric (p ≤ 0.001). The Nemenyi post-hoc test, however, has a critical difference of "
            "6.27 ranks — large because 14 models are compared on only 10 datasets. On F1, "
            "ensemble stacking, multi-level stacking, Extra Trees, soft voting and Random Forest "
            "are significantly better than the decision tree. On accuracy the same holds for the "
            "first four. On ROC-AUC, logistic regression and XGBoost are also significantly "
            "better. No two ensembles differ significantly from each other (Figure 4)."),
          fig("fig05_cd_f1.png", "Figure 4 — Critical-difference diagram for F1. Models joined by "
              "a black bar are not significantly different (Nemenyi, α = 0.05). Only the decision "
              "tree is separated from the leading group."),
          P("The Wilcoxon signed-rank test confirms the picture: ensemble stacking is better than the "
            "decision tree and random subspace on 9 datasets and tied on the 10th, for both "
            "accuracy and F1 (raw p = "
            "0.004; Holm-adjusted p = 0.051), and beats the decision tree and plain bagging on "
            "ROC-AUC (Holm-adjusted p = 0.025). All its other pairwise comparisons have Holm-"
            "adjusted p = 1. <b>The data therefore support \"ensembles beat a single tree\", but "
            "not \"stacking beats random forest / extra trees / soft voting\".</b> Confirming the "
            "latter would require many more datasets."),
          P("7.5 Families and relative improvement", h2),
          table(fam_rows, [2.6 * cm] + [2.2 * cm] * 6, font=8),
          P("Table 13 — Mean scores by family (members averaged).", cap),
          fig("fig08_family_bars.png", "Figure 5 — Mean accuracy, F1 and ROC-AUC per family. Note "
              "the truncated y-axis: all differences are within 0.03.", width=12.5),
          P("At the family level, voting and stacking lead (mean rank 5.8 and 6.1), ahead of bagging "
            "and boosting (≈ 7.7) and the baselines (9.6). Boosting's average is dragged down by "
            "AdaBoost; XGBoost and LightGBM alone are on par with Random Forest. Relative to the "
            "decision tree (Table 14), the best ensembles improve accuracy by about 4–4.5 %, F1 by "
            "about 6 % and ROC-AUC by about 7.5 %. These RPIs are smaller than the article's "
            "(e.g. 11.31 % for accuracy). The two figures are not directly comparable, because the "
            "article does not state its reference model; still, our nested protocol and our "
            "decision-tree baseline, which is itself tuned, both lead to more conservative gains."),
          table(rpi_rows, [4.0 * cm] + [2.3 * cm] * 5, font=8),
          P("Table 14 — Relative percentage improvement over the tuned decision tree, averaged over "
            "the 10 datasets.", cap),
          fig("fig07_box_accuracy.png", "Figure 6 — Spread of accuracy across datasets. The "
              "dataset, not the model, explains most of the variance; AdaBoost and the tree have "
              "the lowest lower whiskers."),
          P("7.6 Confusion matrices and the clinical view", h2),
          fig("fig09_confusion_best.png", "Figure 7 — Pooled out-of-fold confusion matrices of the "
              "best model (by F1) on each dataset. Each patient is predicted exactly once."),
          P("The confusion matrices show where errors occur. On D01, D02 and D09 errors are spread "
            "over both classes; on D09 the best model still misses 96 of 268 diabetic patients "
            "(recall 0.64). D03, D08 and D12 are almost error-free, and D16 has only five "
            "misclassifications out of 366, four of them between the clinically similar "
            "seborrhoeic dermatitis (class 2) and pityriasis rosea (class 4)."),
          P("D06 deserves a closer look (Figure 8, Table 15). The models with the highest F1 on "
            "D06 — classical and multi-level stacking, soft voting — reach it by labelling almost "
            "every patient as diseased: multi-level stacking identifies 396 of 416 patients but "
            "only 25 of 167 healthy controls (specificity 0.15). The single decision tree has the "
            "worst F1 but the best balanced accuracy (0.625). With a 2.5:1 imbalance, the F1 of "
            "the positive class rewards a near-trivial \"everyone is sick\" rule. For a screening "
            "tool that may be acceptable; for a diagnostic tool it is not. Model choice must "
            "therefore follow the clinical cost of false positives and false negatives, and "
            "decision thresholds should be tuned for the target sensitivity or specificity."),
          fig("fig10_confusion_D06.png", "Figure 8 — D06 (ILPD): confusion matrices of one "
              "representative per family."),
          table(sb_rows, [3.8 * cm, 2.6 * cm, 2.6 * cm, 2.8 * cm, 4.6 * cm], font=7.8),
          P("Table 15 — Sensitivity / specificity on D06 and mean balanced accuracy over the nine "
            "binary datasets. Under balanced accuracy, Extra Trees and Random Forest (0.817) "
            "edge out the stacking models (0.811–0.814).", cap),
          P("7.7 Computational cost", h2),
          table(ft_rows, [4.0 * cm, 2.2 * cm, 2.2 * cm, 2.2 * cm, 2.6 * cm], font=8),
          P("Table 16 — Training time per outer fold (inner grid search included for tuned "
            "models), averaged over datasets.", cap),
          fig("fig11_cost_tradeoff.png", "Figure 9 — F1 versus training time. Soft voting is the "
              "best value for money: it matches the top models at a fraction of the cost.",
              width=13.5),
          P("All models train in seconds on these small datasets, so cost is not a practical "
            "barrier here. The comparison is not like-for-like, because the voting and stacking "
            "ensembles are not tuned. A single untuned multi-level stacking fit, however, already "
            "costs as much as a full grid search over Extra Trees (3.3 s per fold), and tuning its members would "
            "multiply that cost. Soft voting reaches 99.7 % of the best mean F1 in 0.27 s. On "
            "larger clinical datasets this difference would decide which method is practical."),
          P("7.8 Sensitivity analyses: data problems dominate", h2),
          table(dup_rows, [4.4 * cm, 3.2 * cm, 3.2 * cm, 3.0 * cm], font=8),
          P("Table 17 — Accuracy on D03 with and without duplicate rows.", cap),
          fig("fig12_duplicates_D03.png", "Figure 10 — Removing duplicates from D03 lowers the "
              "accuracy of tree-based models by 15–21 points."),
          P("<b>Duplicates.</b> On D03 as distributed, eight models reach accuracy 0.996–1.000. "
            "After removing the duplicates (302 unique patients), the same models score "
            "0.79–0.84 — almost exactly their level on D02, which contains the same Cleveland "
            "patients. The models that can memorise individual records (fully grown trees and "
            "their ensembles) gain the most from duplicates, while logistic regression barely "
            "changes (−1.6 points). Any near-perfect result on D03 reported in the literature, "
            "including the article's, should therefore be read as leakage, not as model quality."),
          table(tim_rows, [3.8 * cm] + [2.1 * cm] * 6, font=7.8),
          P("Table 18 — D04 with and without the follow-up time feature.", cap),
          P("<b>Leakage-prone feature.</b> Without 'time', the F1 of every model on D04 falls by "
            "0.17–0.30 and ROC-AUC from 0.84–0.91 to 0.71–0.78. The ranking also changes: the stacking "
            "models fall to the bottom (F1 0.43–0.47), while XGBoost and logistic regression are "
            "best (F1 0.55 and 0.54). Once the strong feature is gone, the problem becomes small "
            "and noisy, and the flexible meta-learners overfit."),
          P("7.9 Comparison with the reference article", h2),
          table([["Aspect", "Mahajan et al. (2024)", "This study"],
                 ["Datasets", "16 (Kaggle/UCI)", "10 of the 16 (+2 sensitivity variants)"],
                 ["Variants", "15 (6 bagging, 6 boosting, 3 stacking)", "14 (2 baselines, 4 bagging, 4 boosting, voting, 3 stacking)"],
                 ["Validation", "train/validation/test split; 5-fold GridSearchCV", "nested CV: 5 outer × 3 inner folds"],
                 ["Aggregation", "win counts, RPI", "average ranks, Friedman/Nemenyi/Wilcoxon, win counts, RPI"],
                 ["Best method", "Multi-level stacking (50 wins), classical stacking (48)", "Ensemble stacking (best avg. rank), multi-level stacking 2nd"],
                 ["Worst ensemble", "LogitBoost", "AdaBoost (stumps)"],
                 ["Significance", "not tested", "top ensembles not significantly different; all beat the tree"],
                 ["Data issues", "not discussed", "duplicates (D03), leakage (D04), label validity (D05) quantified"]],
                [3.0 * cm, 6.4 * cm, 7.2 * cm], font=8),
          P("Table 19 — Reference article versus this study.", cap),
          P("Our results <b>confirm the article's qualitative conclusion</b>: stacking — in "
            "particular stacking of diverse, strong learners and the multi-level variant — is the "
            "most consistently good approach, and the simplest boosting variant is the weakest "
            "ensemble. They <b>qualify its strength</b>: with a nested protocol and significance "
            "tests, stacking's advantage over random forest, extra trees and soft voting is small "
            "and not significant, and it disappears or reverses when the data are noisy (D04t) "
            "or imbalanced and judged on specificity (D06). Classical stacking of weak learners, "
            "ranked second in the article, is mid-table in our study."),
          P("7.10 Discussion", h2),
          P("<b>Why do stacking and randomised bagging work best?</b> Both exploit diversity. "
            "Extra Trees and Random Forest reduce the variance of deep trees, which is the main "
            "source of error on small tabular datasets. Ensemble stacking combines models whose "
            "errors are only weakly correlated (tree ensembles, a kernel method, an instance-based "
            "method), and the logistic meta-learner learns which to trust. Soft voting does almost "
            "the same with fixed equal weights, which explains why it is so close."),
          P("<b>When do ensembles not help?</b> When the signal is weak or linear (D05, D09, "
            "D04t), logistic regression matches or beats every ensemble. When the data are "
            "near-separable (D08, D12, D16), every reasonable model is at the ceiling. The gain from "
            "ensembling is largest on medium-difficulty, non-linear problems (D01, D02, D04)."),
          P("<b>Threats to validity.</b> (i) Only 10 of the 16 datasets were available, and all of "
            "them are small; (ii) the hyper-parameter grids are compact, and better tuning could "
            "reorder close competitors; (iii) voting and stacking ensembles are not tuned; "
            "(iv) dagging, CatBoost, LogitBoost and classical boosting from the article were not "
            "implemented; (v) all datasets are public benchmarks of uncertain provenance, not "
            "prospective clinical cohorts."),
          PageBreak()]

# ---------------------------------------------------------------- 8 conclusion
story += [P("8. Conclusion", h1),
          P("8.1 Main findings", h2)] + B([
            "All ensemble families improve on a single decision tree, by about 4 % in accuracy, "
            "6 % in F1 and 7.5 % in ROC-AUC on average. The improvement is statistically "
            "significant for the leading ensembles.",
            "Stacking of strong, diverse ensembles has the best average rank on accuracy, F1 and "
            "ROC-AUC, with multi-level stacking second. This agrees with the reference article.",
            "The leading five models (ensemble stacking, multi-level stacking, Extra Trees, soft "
            "voting, Random Forest) are within 0.4 points of mean accuracy and are not "
            "significantly different. Soft voting and Extra Trees give essentially the same "
            "performance at lower complexity and cost.",
            "AdaBoost with stumps is the weakest ensemble and fails on the multi-class problem; "
            "logistic regression remains a strong baseline on weak-signal datasets.",
            "Data issues outweigh algorithm choice: duplicates inflate D03 accuracy by up to 21 "
            "points, and the follow-up-time feature explains about 0.25 of F1 on D04. With "
            "imbalanced data, F1 can reward models with very low specificity (D06).",
            "Stacking depends on its internal cross-validation; unshuffled internal folds on ordered "
            "data halved its F1 on D04."]) + [
          P("8.2 Limitations", h2),
          P("Six of the article's datasets could not be reproduced, all datasets are small public "
            "benchmarks, the grids are compact, voting/stacking members are not tuned and several "
            "of the article's variants (dagging, CatBoost, LogitBoost) are missing. With ten "
            "datasets and fourteen models the Nemenyi test has low power, so small true "
            "differences may go undetected. Probabilities were not calibrated, and decision "
            "thresholds were left at 0.5."),
          P("8.3 Future work", h2)] + B([
            "Add the remaining datasets and the missing variants (CatBoost, LogitBoost, dagging), "
            "and increase the number of datasets to give the statistical tests more power.",
            "Tune the stacking members and the meta-learner in a nested fashion, and compare "
            "meta-learners (logistic regression vs gradient boosting).",
            "Optimise decision thresholds for a target sensitivity and report calibration (Brier "
            "score, reliability curves). These matter more than accuracy for clinical use.",
            "Address imbalance explicitly (class weights, SMOTE inside the CV) and report AUPRC.",
            "Add interpretability (SHAP values, permutation importance) and fairness checks across "
            "sex and age groups, as the article also recommends.",
            "Validate on an external, prospective cohort instead of cross-validation on a single "
            "public file."]) + [
          PageBreak()]

# ---------------------------------------------------------------- 9 references
refs = [
    "Breiman, L. (1996). Bagging predictors. <i>Machine Learning</i>, 24, 123–140.",
    "Breiman, L. (2001). Random forests. <i>Machine Learning</i>, 45, 5–32.",
    "Cawley, G. C., &amp; Talbot, N. L. C. (2010). On over-fitting in model selection and subsequent "
    "selection bias in performance evaluation. <i>Journal of Machine Learning Research</i>, 11, 2079–2107.",
    "Chen, T., &amp; Guestrin, C. (2016). XGBoost: a scalable tree boosting system. <i>Proceedings of "
    "the 22nd ACM SIGKDD Conference</i>, 785–794.",
    "Chicco, D., &amp; Jurman, G. (2020). Machine learning can predict survival of patients with heart "
    "failure from serum creatinine and ejection fraction alone. <i>BMC Medical Informatics and "
    "Decision Making</i>, 20, 16.",
    "Demšar, J. (2006). Statistical comparisons of classifiers over multiple data sets. <i>Journal of "
    "Machine Learning Research</i>, 7, 1–30.",
    "Freund, Y., &amp; Schapire, R. E. (1997). A decision-theoretic generalization of on-line learning and "
    "an application to boosting. <i>Journal of Computer and System Sciences</i>, 55(1), 119–139.",
    "Friedman, J. H. (2001). Greedy function approximation: a gradient boosting machine. <i>Annals of "
    "Statistics</i>, 29(5), 1189–1232.",
    "Geurts, P., Ernst, D., &amp; Wehenkel, L. (2006). Extremely randomized trees. <i>Machine Learning</i>, "
    "63, 3–42.",
    "Ho, T. K. (1998). The random subspace method for constructing decision forests. <i>IEEE "
    "Transactions on Pattern Analysis and Machine Intelligence</i>, 20(8), 832–844.",
    "Ke, G., Meng, Q., Finley, T., et al. (2017). LightGBM: a highly efficient gradient boosting decision "
    "tree. <i>Advances in Neural Information Processing Systems</i>, 30.",
    "Mahajan, P., Uddin, S., Hajati, F., &amp; Moni, M. A. (2023). Ensemble learning for disease "
    "prediction: a review. <i>Healthcare</i>, 11(12), 1808. https://doi.org/10.3390/healthcare11121808",
    "Mahajan, P., Uddin, S., Hajati, F., Moni, M. A., &amp; Gide, E. (2024). A comparative evaluation of "
    "machine learning ensemble approaches for disease prediction using multiple datasets. <i>Health "
    "and Technology</i>, 14(3), 597–613. https://doi.org/10.1007/s12553-024-00835-w",
    "McDermott, J., &amp; Forsyth, R. S. (2016). Diagnosing a disorder in a classification benchmark. "
    "<i>Pattern Recognition Letters</i>, 73, 41–43.",
    "Olson, R. S., La Cava, W., Orzechowski, P., Urbanowicz, R. J., &amp; Moore, J. H. (2017). PMLB: a "
    "large benchmark suite for machine learning evaluation and comparison. <i>BioData Mining</i>, 10, 36.",
    "Pedregosa, F., et al. (2011). Scikit-learn: machine learning in Python. <i>Journal of Machine "
    "Learning Research</i>, 12, 2825–2830.",
    "Wolpert, D. H. (1992). Stacked generalization. <i>Neural Networks</i>, 5(2), 241–259.",
]
story += [P("9. References", h1), P("9.1 Scientific papers", h2)] + \
         [P(f"[{i}] {r}", ref) for i, r in enumerate(refs, 1)] + [
          P("9.2 Datasets", h2)] + [P(f"• {r}", ref) for r in [
            "D01 — Siddhartha, M. (2020). Heart Disease Dataset (Comprehensive). IEEE DataPort, "
            "doi:10.21227/dz4t-cm36; de-duplicated release: Kaggle, fedesoriano/heart-failure-prediction.",
            "D02 — Kaggle, health-care data set on heart attack possibility (UCI Cleveland Heart Disease, "
            "Janosi et al., 1989, doi:10.24432/C52P4X).",
            "D03 — Kaggle, johnsmith88/heart-disease-dataset.",
            "D04 — Heart Failure Clinical Records (2020). UCI Machine Learning Repository, id 519, "
            "doi:10.24432/C5Z89R.",
            "D05 — Liver Disorders (2016). UCI Machine Learning Repository, id 60, doi:10.24432/C54G67; via PMLB.",
            "D06 — Ramana, B., &amp; Venkateswarlu, N. ILPD (Indian Liver Patient Dataset). UCI Machine "
            "Learning Repository, id 225; Kaggle uciml/indian-liver-patient-records.",
            "D08 — Early Stage Diabetes Risk Prediction (2020). UCI Machine Learning Repository, id 529, "
            "doi:10.24432/C5VG8H.",
            "D09 — Pima Indians Diabetes Database (NIDDK). Kaggle uciml/pima-indians-diabetes-database.",
            "D12 — Rubini, L., Soundarapandian, P., &amp; Eswaran, P. (2015). Chronic Kidney Disease. UCI "
            "Machine Learning Repository, id 336, doi:10.24432/C5G020.",
            "D16 — Dermatology. UCI Machine Learning Repository, id 33; via PMLB."]] + [
          P("9.3 Technical documentation", h2)] + [P(f"• {r}", ref) for r in [
            "scikit-learn user guide, Ensemble methods — https://scikit-learn.org/stable/modules/ensemble.html",
            "XGBoost documentation — https://xgboost.readthedocs.io",
            "LightGBM documentation — https://lightgbm.readthedocs.io",
            "Kaggle datasets — https://www.kaggle.com/datasets; UCI Machine Learning Repository — "
            "https://archive.ics.uci.edu/"]] + [PageBreak()]

# ---------------------------------------------------------------- appendix
story += [P("Appendix A — Additional result matrices", h1),
          matrix_table("matrix_precision.csv"), P("Table A1 — Precision (positive class; macro for D16).", cap),
          matrix_table("matrix_recall.csv"), P("Table A2 — Recall / sensitivity (positive class; macro for D16).", cap),
          matrix_table("matrix_roc_auc.csv"), P("Table A3 — ROC-AUC (one-vs-rest macro for D16).", cap),
          matrix_table("matrix_balanced_accuracy.csv"), P("Table A4 — Balanced accuracy from pooled "
                                                         "out-of-fold predictions (binary datasets).", cap),
          fig("fig03_heatmap_f1.png", "Figure A1 — F1 heatmap."),
          fig("fig06_cd_accuracy.png", "Figure A2 — Critical-difference diagram for accuracy."),
          P("Appendix B — Reproducing the results", h2),
          P("<font face='DV'>pip install -r requirements.txt</font> then "
            "<font face='DV'>python run_experiments.py</font> (≈ 20 min on 2 cores) or "
            "<font face='DV'>python run_experiments.py --analyse-only</font> to rebuild every table "
            "and figure of this report from the stored CSV results; "
            "<font face='DV'>python report/build_report.py</font> rebuilds this PDF.")]

doc = Doc(str(OUT), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
          bottomMargin=2 * cm, title="Ensemble Learning for Disease Prediction",
          author="Advanced ML – Project 2", subject="Comparative study of ensemble methods")
doc.multiBuild(story, onFirstPage=on_page, onLaterPages=on_page)
print("wrote", OUT)
