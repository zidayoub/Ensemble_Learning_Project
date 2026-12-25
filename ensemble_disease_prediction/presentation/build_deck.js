// Build the project presentation: node presentation/build_deck.js  (run from project root)
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
// Optional helper that writes the theme colours into the .pptx (available in the build environment).
let applyTheme = async () => {};
try { ({ applyTheme } = require("/mnt/skills/public/pptx/scripts/apply_theme.js")); } catch (e) { /* skip */ }

const ROOT = path.resolve(__dirname, "..");
const FIG = (f) => path.join(ROOT, "results", "figures", f);
const OUT = path.join(ROOT, "presentation", "Ensemble_Learning_Disease_Prediction.pptx");

const readCsv = (f) => {
  const lines = fs.readFileSync(path.join(ROOT, "results", "tables", f), "utf8").trim().split("\n");
  const head = lines[0].split(",");
  return lines.slice(1).map((l) => { const v = l.split(","); const o = {}; head.forEach((h, i) => (o[h] = v[i])); return o; });
};

const THEME = {
  name: "Clinical Ensemble",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2631", lt1: "FFFFFF", dk2: "0B3C49", lt2: "EEF4F5",
    accent1: "0E7C86", accent2: "F26B4F", accent3: "257DE0", accent4: "F2A600",
    accent5: "6B7B83", accent6: "00B894", hlink: "0E7C86", folHlink: "5B4A9E",
  },
};
const HEX = THEME.colors;
const FAM = { Baseline: "9A9A9A", Bagging: "257DE0", Boosting: "F47230", Voting: "F2A600", Stacking: "00B894" };

async function icon(Comp, color, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
  pres.title = "Ensemble Learning for Disease Prediction";
  pres.subject = "Advanced Machine Learning - Project 2";
  pres.author = "Project group";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  // ---------------- layouts ----------------
  pres.defineSlideMaster({
    title: "TITLE_DARK",
    background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 11.7, h: 1.9,
          fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.05, w: 11.0, h: 1.2,
          fontSize: 20, color: "BFE3E6", valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: C.background1 },
    margin: [0.5, 0.6, 0.6, 0.6],
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85,
          fontSize: 32, bold: true, color: C.text2, valign: "middle", margin: 0 }, text: "" } },
      { text: { text: "Ensemble learning for disease prediction  ·  Advanced ML – Project 2",
          options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: "8A979D", margin: 0 } } },
    ],
    slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: "8A979D", align: "right" },
  });
  pres.defineSlideMaster({
    title: "CLOSING_DARK",
    background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85,
          fontSize: 32, bold: true, color: C.background1, valign: "middle", margin: 0 }, text: "" } },
    ],
    slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: "9FB7BD", align: "right" },
  });

  const card = (s, x, y, w, h, fill = HEX.lt2, name = "card") =>
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12,
      fill: { color: fill }, line: { color: fill }, objectName: name });
  const txt = (s, t, o) => s.addText(t, Object.assign({ isTextBox: true, margin: 0, fontSize: 15,
      color: C.text1, valign: "top" }, o));
  const iconCircle = async (s, Comp, x, y, d = 0.62, bg = HEX.accent1) => {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: bg }, line: { color: bg },
      objectName: "icon circle" });
    s.addImage({ data: await icon(Comp, "FFFFFF"), x: x + d * 0.22, y: y + d * 0.22, w: d * 0.56,
      h: d * 0.56, altText: "icon" });
  };
  const stat = (s, big, label, x, y, w, color = C.accent1, size = 48) => {
    txt(s, big, { x, y, w, h: 0.9, fontSize: size, bold: true, color, fontFace: THEME.headFontFace, valign: "middle" });
    txt(s, label, { x, y: y + 0.95, w, h: 0.75, fontSize: 14, color: "4A5A61" });
  };
  const caption = (s, t, x, y, w) => txt(s, t, { x, y, w, h: 0.35, fontSize: 11, italic: true, color: "6B7B83" });

  // ================= 1. Title =================
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
  s.addText("Ensemble Learning for Disease Prediction", { placeholder: "title" });
  s.addText("A comparative study of bagging, boosting, voting and stacking on ten Kaggle / UCI disease datasets",
    { placeholder: "body" });
  txt(s, "Advanced Machine Learning — Project 2  ·  [Group members]  ·  December 2026",
    { x: 0.8, y: 6.3, w: 11, h: 0.4, fontSize: 14, color: "9FC9CE" });
  s.addImage({ data: await icon(fa.FaHeartbeat, "0E7C86", 512), x: 10.9, y: 0.7, w: 1.6, h: 1.6, altText: "heartbeat icon" });
  s.addNotes("Introduce the project: we reproduce and extend Mahajan et al. (2024), a comparative evaluation of ensemble methods for disease prediction. We compare 14 models on 10 public disease datasets with a stricter evaluation protocol.");

  // ================= 2. Problem & objectives =================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction" });
  s.addText("Problem statement and objectives", { placeholder: "title" });
  txt(s, "Can combining classifiers predict heart, liver, diabetes, kidney and skin disease more reliably than a single model?",
    { x: 0.6, y: 1.35, w: 7.2, h: 0.9, fontSize: 18, color: C.text2, bold: true });
  txt(s, [
    { text: "Clinical tabular data are small, noisy, partly missing and imbalanced — single trees overfit, linear models underfit.", options: { bullet: true, breakLine: true } },
    { text: "Published comparisons use different datasets, splits and metrics, so their “winners” cannot be compared.", options: { bullet: true, breakLine: true } },
    { text: "Objectives: rebuild the reference benchmark, implement 14 models, evaluate them with nested cross-validation and test the differences statistically.", options: { bullet: true } },
  ], { x: 0.6, y: 2.35, w: 7.2, h: 3.6, fontSize: 16, paraSpaceAfter: 10 });
  card(s, 8.4, 1.35, 4.3, 5.3, HEX.lt2, "stats panel");
  stat(s, "10", "public disease datasets (Kaggle / UCI)", 8.8, 1.6, 3.6);
  stat(s, "14", "models: 2 baselines + 12 ensembles", 8.8, 3.25, 3.6, C.accent2);
  stat(s, "5 × 3", "nested CV folds (outer × inner)", 8.8, 4.9, 3.6, C.accent3);
  s.addNotes("Problem: predict presence of disease from routine clinical records. Motivation: single models are unstable or too simple on small clinical data; ensembles promise better accuracy but published comparisons are not comparable. Our objectives are listed on the left; the numbers on the right summarise the scale of the study.");

  // ================= 3. Reference article =================
  pres.addSection({ title: "Scientific article" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Scientific article" });
  s.addText("Reference article: Mahajan et al. (2024)", { placeholder: "title" });
  txt(s, "Health and Technology 14(3), 597–613  ·  doi:10.1007/s12553-024-00835-w", { x: 0.6, y: 1.2, w: 12, h: 0.35, fontSize: 13, color: "6B7B83", italic: true });
  const cols = [
    ["Data", "16 Kaggle/UCI datasets: heart, liver, diabetes, kidney, skin (90 – 10 015 patients)", fa.FaDatabase, HEX.accent3],
    ["Methods", "15 variants: 6 bagging, 6 boosting, 3 stacking (classical, two-level, multi-level); GridSearchCV, 5-fold", fa.FaProjectDiagram, HEX.accent1],
    ["Evaluation", "Accuracy, precision, recall, F1, AUC, AUPRC; winners counted per dataset and metric", fa.FaChartBar, HEX.accent4],
  ];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.15;
    card(s, x, 1.75, 3.9, 2.55, HEX.lt2, "article card");
    await iconCircle(s, cols[i][2], x + 0.25, 1.95, 0.6, cols[i][3]);
    txt(s, cols[i][0], { x: x + 1.0, y: 2.03, w: 2.7, h: 0.45, fontSize: 18, bold: true, color: C.text2 });
    txt(s, cols[i][1], { x: x + 0.25, y: 2.7, w: 3.4, h: 1.5, fontSize: 14 });
  }
  card(s, 0.6, 4.55, 12.1, 2.15, "E3F2F3", "findings band");
  txt(s, "Their findings", { x: 0.9, y: 4.72, w: 4, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
  stat(s, "50", "wins — multi-level stacking (1st)", 0.9, 5.15, 3.4);
  stat(s, "48", "wins — classical stacking (2nd)", 4.4, 5.15, 3.4);
  txt(s, "LogitBoost last (20 wins). Conclusion: stacking outperforms bagging and boosting for disease prediction.",
    { x: 8.0, y: 5.25, w: 4.4, h: 1.3, fontSize: 15 });
  s.addNotes("Summarise the article: 16 datasets, 15 ensemble variants in three families, GridSearchCV tuning and six metrics. Results are reported as counts of wins: multi-level stacking won most often, then classical stacking; LogitBoost was worst.");

  // ================= 4. Critical analysis =================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Scientific article" });
  s.addText("What we changed, and why", { placeholder: "title" });
  const rowsCA = [
    ["Win counts ignore effect size", "Average ranks + Friedman / Nemenyi / Wilcoxon (Demšar, 2006)"],
    ["Single train / validation / test split", "Nested CV: 5 outer folds for testing, 3 inner folds for tuning"],
    ["Data quality not examined", "Duplicates, leakage and label validity measured in sensitivity runs"],
    ["Ensemble compositions vaguely defined", "Every member and meta-learner specified in code and report"],
  ];
  txt(s, "Limitation in the article", { x: 0.6, y: 1.4, w: 5.6, h: 0.4, fontSize: 16, bold: true, color: C.accent2 });
  txt(s, "Our design response", { x: 6.9, y: 1.4, w: 5.8, h: 0.4, fontSize: 16, bold: true, color: C.accent1 });
  for (let i = 0; i < rowsCA.length; i++) {
    const y = 1.95 + i * 1.2;
    card(s, 0.6, y, 5.7, 1.0, "FDECE8", "limitation");
    txt(s, rowsCA[i][0], { x: 0.85, y: y + 0.12, w: 5.3, h: 0.8, fontSize: 15, valign: "middle" });
    s.addShape(pres.shapes.RIGHT_ARROW, { x: 6.38, y: y + 0.32, w: 0.42, h: 0.36, fill: { color: "B8C4C8" }, line: { color: "B8C4C8" }, objectName: "arrow" });
    card(s, 6.9, y, 5.8, 1.0, "E3F2F3", "response");
    txt(s, rowsCA[i][1], { x: 7.15, y: y + 0.12, w: 5.4, h: 0.8, fontSize: 15, valign: "middle" });
  }
  s.addNotes("Critical analysis. Counting wins treats a 0.001 and a 0.1 win the same. A single split is high-variance with a few hundred patients. Some benchmark datasets have duplicates or leakage. We respond with nested cross-validation, rank-based statistics and explicit sensitivity analyses.");

  // ================= 5. Datasets =================
  pres.addSection({ title: "Dataset" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Dataset" });
  s.addText("Ten disease datasets, five disease groups", { placeholder: "title" });
  s.addImage({ path: FIG("fig01_datasets.png"), x: 0.5, y: 1.3, w: 8.1, h: 8.1 * 0.33, altText: "class balance of the ten datasets" });
  caption(s, "Class balance (light = healthy / first class, dark = disease), size n and features p", 0.6, 4.05, 8);
  txt(s, [
    { text: "Heart D01–D04 · Liver D05–D06 · Diabetes D08–D09 · Kidney D12 · Skin D16 (6 classes)", options: { bullet: true, breakLine: true } },
    { text: "299 – 1025 patients, 5 – 34 features, minority class 29–49 % (D16: 5.5 %)", options: { bullet: true, breakLine: true } },
    { text: "6 of the article's 16 datasets could not be obtained in verified form", options: { bullet: true } },
  ], { x: 0.6, y: 4.55, w: 7.9, h: 2.2, fontSize: 15, paraSpaceAfter: 6 });
  card(s, 8.95, 1.3, 3.8, 5.45, HEX.lt2, "quality panel");
  txt(s, "Data-quality issues found", { x: 9.2, y: 1.45, w: 3.4, h: 0.45, fontSize: 17, bold: true, color: C.text2 });
  txt(s, [
    { text: "D03: ", options: { bold: true } }, { text: "only 302 of 1025 rows unique", options: { breakLine: true } },
    { text: "D04: ", options: { bold: true } }, { text: "follow-up ‘time’ leaks the outcome; file sorted by time", options: { breakLine: true } },
    { text: "D05: ", options: { bold: true } }, { text: "UCI ‘selector’ is a split flag, not a diagnosis", options: { breakLine: true } },
    { text: "D01, D09: ", options: { bold: true } }, { text: "zeros encode missing values", options: { breakLine: true } },
    { text: "D12: ", options: { bold: true } }, { text: "≈ 10 % missing, text artefacts" },
  ], { x: 9.2, y: 2.0, w: 3.35, h: 4.6, fontSize: 14, paraSpaceAfter: 10 });
  s.addNotes("Describe the datasets: four heart, two liver, two diabetes, one kidney and one six-class skin dataset. Point out the imbalance of D04, D06 and D09. Then the data-quality problems we found; these will matter in the results.");

  // ================= 6. Methodology: families =================
  pres.addSection({ title: "Methodology" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Methodology" });
  s.addText("Methodology: four ensemble families, 14 models", { placeholder: "title" });
  const fams = [
    ["Bagging", "Reduce variance by averaging trees trained on resampled data", "Bagging · Random Forest · Extra Trees · Random Subspace", fa.FaClone, FAM.Bagging],
    ["Boosting", "Reduce bias by fitting learners sequentially to previous errors", "AdaBoost · Gradient Boosting · XGBoost · LightGBM", fa.FaLayerGroup, FAM.Boosting],
    ["Voting", "Average the probabilities of diverse models", "Soft voting: RF + XGB + LR + SVM + k-NN", fa.FaBalanceScale, FAM.Voting],
    ["Stacking", "Learn the combination with a meta-learner on out-of-fold predictions", "Classical · Ensemble (of ensembles) · Multi-level (3 layers)", fa.FaSitemap, FAM.Stacking],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 3.05;
    card(s, x, 1.4, 2.85, 4.25, HEX.lt2, "family card");
    await iconCircle(s, fams[i][3], x + 0.25, 1.6, 0.66, fams[i][4]);
    txt(s, fams[i][0], { x: x + 0.25, y: 2.45, w: 2.4, h: 0.45, fontSize: 20, bold: true, color: C.text2 });
    txt(s, fams[i][1], { x: x + 0.25, y: 2.95, w: 2.4, h: 1.3, fontSize: 14 });
    txt(s, fams[i][2], { x: x + 0.25, y: 4.35, w: 2.4, h: 1.2, fontSize: 13, color: "4A5A61", italic: true });
  }
  txt(s, [
    { text: "Baselines: ", options: { bold: true } }, { text: "tuned decision tree (base learner of most ensembles) and logistic regression.   ", options: {} },
    { text: "Preprocessing in the pipeline: ", options: { bold: true } }, { text: "median / mode imputation, standardisation, one-hot encoding — fitted on training folds only." },
  ], { x: 0.6, y: 5.9, w: 12.1, h: 0.9, fontSize: 14 });
  s.addNotes("Explain the four families. Bagging lowers variance; boosting lowers bias; voting averages; stacking learns the weights with a logistic-regression meta-learner. Multi-level stacking has three layers: six base learners, three meta-learners, then a final logistic regression. Preprocessing is inside the pipeline to avoid leakage.");

  // ================= 7. Evaluation protocol =================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Methodology" });
  s.addText("Evaluation protocol: nested cross-validation", { placeholder: "title" });
  const steps = [
    ["1", "Outer split", "Stratified 5-fold, shuffled; each patient tested exactly once"],
    ["2", "Inner tuning", "3-fold GridSearchCV on the 80 % training part, scoring = macro-F1"],
    ["3", "Refit + test", "Best setting refitted, scored once on the untouched outer fold"],
    ["4", "Compare", "Average ranks, Friedman, Nemenyi CD, Wilcoxon + Holm"],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 3.1;
    s.addShape(pres.shapes.OVAL, { x: x + 0.1, y: 1.55, w: 0.7, h: 0.7, fill: { color: HEX.accent1 }, line: { color: HEX.accent1 }, objectName: "step badge" });
    txt(s, steps[i][0], { x: x + 0.1, y: 1.55, w: 0.7, h: 0.7, fontSize: 22, bold: true, color: C.background1, align: "center", valign: "middle" });
    txt(s, steps[i][1], { x: x + 0.95, y: 1.65, w: 2.0, h: 0.5, fontSize: 18, bold: true, color: C.text2, valign: "middle" });
    txt(s, steps[i][2], { x: x + 0.1, y: 2.45, w: 2.75, h: 1.3, fontSize: 14 });
    if (i < 3) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.85, y: 1.75, w: 0.3, h: 0.3, fill: { color: "B8C4C8" }, line: { color: "B8C4C8" }, objectName: "arrow" });
  }
  card(s, 0.6, 4.1, 6.0, 2.6, HEX.lt2, "metrics");
  txt(s, "Metrics", { x: 0.85, y: 4.25, w: 5, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  txt(s, [
    { text: "Accuracy, precision, recall, F1 (positive class; macro for D16), ROC-AUC", options: { bullet: true, breakLine: true } },
    { text: "Pooled confusion matrices → sensitivity, specificity, balanced accuracy", options: { bullet: true, breakLine: true } },
    { text: "Training time per fold", options: { bullet: true } },
  ], { x: 0.85, y: 4.75, w: 5.6, h: 1.9, fontSize: 14, paraSpaceAfter: 6 });
  card(s, 6.85, 4.1, 5.85, 2.6, "E3F2F3", "why nested");
  txt(s, "Why nested?", { x: 7.1, y: 4.25, w: 5, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  txt(s, "Tuning and testing on the same data makes scores optimistic (Cawley & Talbot, 2010). The inner loop picks hyper-parameters; the outer loop only measures. 50 test folds per model across the 10 datasets.",
    { x: 7.1, y: 4.75, w: 5.4, h: 1.9, fontSize: 14 });
  s.addNotes("Walk through the protocol from left to right. Emphasise that tuning never sees the test fold, and that macro-F1 is used for tuning because accuracy rewards predicting the majority class on imbalanced data.");

  // ================= 8. Implementation =================
  pres.addSection({ title: "Implementation" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Implementation" });
  s.addText("Implementation and architecture", { placeholder: "title" });
  const mods = [["datasets.py", "loaders + cleaning"], ["models.py", "pipelines, 14 models, grids"], ["evaluate.py", "nested CV, parallel folds"], ["analysis.py", "tables, tests, figures"]];
  for (let i = 0; i < 4; i++) {
    const y = 1.45 + i * 1.08;
    card(s, 0.6, y, 4.6, 0.85, i % 2 ? "E3F2F3" : HEX.lt2, "module");
    txt(s, [{ text: "src/" + mods[i][0], options: { bold: true, color: C.text2, breakLine: true } }, { text: mods[i][1], options: { fontSize: 13, color: "4A5A61" } }],
      { x: 0.85, y: y + 0.08, w: 4.2, h: 0.72, fontSize: 15, valign: "middle" });
    if (i < 3) s.addShape(pres.shapes.DOWN_ARROW, { x: 2.75, y: y + 0.86, w: 0.28, h: 0.2, fill: { color: "B8C4C8" }, line: { color: "B8C4C8" }, objectName: "arrow" });
  }
  txt(s, "run_experiments.py  ·  one command, resumable, seed 42", { x: 0.6, y: 5.85, w: 4.8, h: 0.4, fontSize: 13, italic: true, color: "6B7B83" });
  txt(s, "Stack", { x: 5.7, y: 1.45, w: 3, h: 0.4, fontSize: 17, bold: true, color: C.text2 });
  txt(s, [
    { text: "Python 3.13, scikit-learn 1.9", options: { bullet: true, breakLine: true } },
    { text: "XGBoost 3.4, LightGBM 4.7", options: { bullet: true, breakLine: true } },
    { text: "pandas, SciPy, joblib, matplotlib", options: { bullet: true, breakLine: true } },
    { text: "Full study < 20 min on 2 CPU cores", options: { bullet: true } },
  ], { x: 5.7, y: 1.95, w: 3.0, h: 2.6, fontSize: 14, paraSpaceAfter: 6 });
  card(s, 9.0, 1.45, 3.7, 5.2, "FDECE8", "pitfall");
  await iconCircle(s, fa.FaExclamationTriangle, 9.25, 1.65, 0.6, HEX.accent2);
  txt(s, "Pitfall we hit", { x: 10.0, y: 1.72, w: 2.6, h: 0.45, fontSize: 17, bold: true, color: C.text2 });
  txt(s, "StackingClassifier's default cv=5 does not shuffle. D04 is sorted by follow-up time, so the meta-learner saw shifted out-of-fold predictions.",
    { x: 9.25, y: 2.45, w: 3.25, h: 2.0, fontSize: 14 });
  stat(s, "0.38 → 0.75", "multi-level stacking F1 on D04 after shuffling the internal folds", 9.25, 4.45, 3.3, C.accent2, 34);
  s.addNotes("Architecture: four modules with one job each, one entry point, resumable runs, fixed seed. The pitfall: scikit-learn's default stacking CV is unshuffled; on a file sorted by time this broke stacking. Shuffling fixed it — a good example of why implementation details matter.");

  // ================= 9. Results: ranks =================
  pres.addSection({ title: "Results" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Stacking of strong ensembles ranks first", { placeholder: "title" });
  const ranks = readCsv("average_ranks.csv").map((r) => ({ m: r.model, fam: r.Family, f1: parseFloat(r["F1-score"]) }))
    .sort((a, b) => b.f1 - a.f1);
  s.addChart(pres.charts.BAR, [{ name: "Average F1 rank", labels: ranks.map((r) => r.m), values: ranks.map((r) => r.f1) }], {
    x: 0.5, y: 1.3, w: 7.6, h: 5.5, barDir: "bar", chartColors: ranks.map((r) => FAM[r.fam]),
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelFontSize: 11, dataLabelColor: "1B2631",
    dataLabelFontFace: "+mn-lt",
    catAxisLabelFontSize: 12, catAxisLabelColor: "1B2631", catAxisLabelFontFace: "+mn-lt",
    valAxisLabelFontSize: 10, valAxisLabelColor: "6B7B83", valAxisLabelFontFace: "+mn-lt", valAxisMinVal: 0, valAxisMaxVal: 14,
    valGridLine: { color: "E6E6E6", size: 0.5 }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "Average rank on F1 over 10 datasets (1 = best)", titleFontSize: 13, titleColor: "1B2631", titleFontFace: "+mn-lt",
    barGapWidthPct: 40,
  });
  txt(s, [
    { text: "■ ", options: { color: FAM.Stacking } }, { text: "Stacking  ", options: {} },
    { text: "■ ", options: { color: FAM.Bagging } }, { text: "Bagging  ", options: {} },
    { text: "■ ", options: { color: FAM.Voting } }, { text: "Voting  ", options: {} },
    { text: "■ ", options: { color: FAM.Boosting } }, { text: "Boosting  ", options: {} },
    { text: "■ ", options: { color: FAM.Baseline } }, { text: "Baseline", options: {} },
  ], { x: 0.6, y: 6.7, w: 7.5, h: 0.3, fontSize: 11, color: "4A5A61" });
  card(s, 8.5, 1.3, 4.2, 5.4, HEX.lt2, "takeaways");
  stat(s, "4.65", "average F1 rank of ensemble stacking (accuracy 4.55, AUC 4.80)", 8.8, 1.5, 3.7);
  stat(s, "0.4 pt", "spread of mean accuracy among the top five (0.850 – 0.854)", 8.8, 3.25, 3.7, C.accent2);
  txt(s, "Logistic regression (rank 7.0) beats every boosting model on average; the decision tree is last (12.4).",
    { x: 8.8, y: 5.0, w: 3.7, h: 1.5, fontSize: 14 });
  s.addNotes("Ensemble stacking and multi-level stacking have the best average ranks, followed by Extra Trees, soft voting and random forest. But the absolute differences at the top are tiny: under half a point of accuracy. Logistic regression is a surprisingly strong baseline.");

  // ================= 10. Results: heatmap =================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Per-dataset accuracy: the dataset matters most", { placeholder: "title" });
  s.addImage({ path: FIG("fig02_heatmap_accuracy.png"), x: 0.5, y: 1.25, w: 8.6, h: 8.6 * 1098 / 2125, altText: "accuracy heatmap" });
  const groups = [
    ["Near-separable", "D03, D08, D12, D16 — most models 0.96–1.00", HEX.accent3],
    ["Moderate", "D01, D02, D04 — ensembles +4–6 pts over the tree", HEX.accent1],
    ["Hard / noisy", "D05, D06, D09 — all < 0.78; logistic regression best by accuracy on D05, D09", HEX.accent2],
  ];
  for (let i = 0; i < 3; i++) {
    const y = 1.35 + i * 1.75;
    card(s, 9.4, y, 3.3, 1.55, HEX.lt2, "group");
    txt(s, groups[i][0], { x: 9.6, y: y + 0.12, w: 3.0, h: 0.4, fontSize: 16, bold: true, color: groups[i][2] });
    txt(s, groups[i][1], { x: 9.6, y: y + 0.55, w: 3.0, h: 0.95, fontSize: 13 });
  }
  caption(s, "AdaBoost (stumps) fails on the 6-class D16: accuracy 0.784 vs 0.96–0.99 for the other ensembles", 0.6, 5.85, 8.5);
  s.addNotes("The heatmap shows the dataset explains most variation. On easy datasets everything is near 1. On medium ones ensembles help. On hard noisy ones nothing helps much and logistic regression is often best. AdaBoost with stumps cannot handle the six-class dermatology problem.");

  // ================= 11. Statistics =================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Statistically, the top ensembles are tied", { placeholder: "title" });
  s.addImage({ path: FIG("fig05_cd_f1.png"), x: 0.5, y: 1.3, w: 12.3, h: 12.3 * 788 / 2528, altText: "critical difference diagram for F1" });
  const sts = [["p < 0.001", "Friedman test: models do differ (all metrics)"], ["CD = 6.27", "Nemenyi critical difference (14 models, 10 datasets)"], ["Tree only", "the only model significantly worse than the leading group"]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.1;
    card(s, x, 5.25, 3.85, 1.5, HEX.lt2, "stat card");
    txt(s, sts[i][0], { x: x + 0.25, y: 5.35, w: 3.4, h: 0.6, fontSize: 26, bold: true, color: i === 2 ? C.accent2 : C.accent1, fontFace: THEME.headFontFace });
    txt(s, sts[i][1], { x: x + 0.25, y: 5.95, w: 3.4, h: 0.75, fontSize: 13 });
  }
  s.addNotes("Friedman rejects equality, but the Nemenyi critical difference is 6.27 ranks. The top five ensembles are joined by the bar — not significantly different. They are significantly better than the single decision tree. Wilcoxon with Holm correction agrees.");

  // ================= 12. Clinical view =================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Confusion matrices: F1 can hide poor specificity", { placeholder: "title" });
  s.addImage({ path: FIG("fig10_confusion_D06.png"), x: 0.5, y: 1.3, w: 12.3, h: 12.3 * 676 / 3051, altText: "D06 confusion matrices" });
  caption(s, "D06 — Indian Liver Patient dataset (416 patients, 167 controls)", 0.6, 4.15, 8);
  const sp = readCsv("oof_sensitivity_specificity.csv").filter((r) => r.dataset === "D06");
  const g = (m, k) => parseFloat(sp.find((r) => r.model === m)[k]).toFixed(2);
  card(s, 0.6, 4.65, 4.0, 2.05, HEX.lt2, "dt");
  stat(s, g("Decision Tree", "specificity"), "specificity of the decision tree — best balanced accuracy (" + g("Decision Tree", "balanced_accuracy") + ")", 0.85, 4.75, 3.6);
  card(s, 4.8, 4.65, 4.0, 2.05, "FDECE8", "mstk");
  stat(s, g("Multi-level Stacking", "specificity"), "specificity of multi-level stacking: 25 of 167 controls recognised", 5.05, 4.75, 3.6, C.accent2);
  txt(s, "High positive-class F1 can come from labelling almost everyone as diseased. Choose models and thresholds by the clinical cost of false positives vs false negatives.",
    { x: 9.05, y: 4.7, w: 3.65, h: 2.0, fontSize: 14 });
  s.addNotes("The clinical view. On the imbalanced liver data the models with the best F1 predict almost everyone as diseased: multi-level stacking recognises only 25 of 167 healthy controls. The single tree has the best balanced accuracy. Metric choice must follow clinical costs.");

  // ================= 13. Sensitivity =================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Data problems outweigh the choice of ensemble", { placeholder: "title" });
  const dup = readCsv("sensitivity_duplicates_D03.csv");
  const pick = ["Decision Tree", "Logistic Regression", "Random Forest", "Extra Trees", "XGBoost", "Soft Voting", "Ensemble Stacking", "Multi-level Stacking"];
  const dd = pick.map((m) => dup.find((r) => r.model === m));
  s.addChart(pres.charts.BAR, [
    { name: "D03 as distributed (1025 rows)", labels: pick, values: dd.map((r) => parseFloat(r.D03)) },
    { name: "D03 de-duplicated (302 rows)", labels: pick, values: dd.map((r) => parseFloat(r.D03u)) },
  ], {
    x: 0.5, y: 1.3, w: 7.8, h: 5.4, barDir: "col", barGrouping: "clustered", chartColors: ["257DE0", "F47230"],
    valAxisMinVal: 0.6, valAxisMaxVal: 1.0, valAxisLabelFormatCode: "0.0", showLegend: true, legendPos: "t", legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: "1B2631",
    catAxisLabelFontSize: 10, catAxisLabelColor: "1B2631", catAxisLabelFontFace: "+mn-lt", catAxisLabelRotate: -30,
    valAxisLabelFontSize: 10, valAxisLabelColor: "6B7B83", valAxisLabelFontFace: "+mn-lt",
    valGridLine: { color: "E6E6E6", size: 0.5 }, catGridLine: { style: "none" },
    showTitle: true, title: "Accuracy on D03 with and without duplicate rows (axis from 0.6)", titleFontSize: 13, titleColor: "1B2631", titleFontFace: "+mn-lt",
  });
  card(s, 8.6, 1.3, 4.1, 2.55, HEX.lt2, "dup");
  txt(s, "Duplicates (D03)", { x: 8.85, y: 1.42, w: 3.7, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  stat(s, "−15 to −21", "accuracy points for tree ensembles once duplicates are removed; LR only −1.6", 8.85, 1.85, 3.7, C.accent2);
  card(s, 8.6, 4.05, 4.1, 2.65, "E3F2F3", "leak");
  txt(s, "Leakage (D04 without ‘time’)", { x: 8.85, y: 4.17, w: 3.7, h: 0.4, fontSize: 16, bold: true, color: C.text2 });
  stat(s, "−0.17 to −0.30", "F1 for every model; stacking drops to the bottom, XGBoost and LR lead", 8.85, 4.6, 3.7, C.accent1, 34);
  s.addNotes("Two sensitivity analyses. Removing duplicates from D03 takes tree ensembles from near-perfect to about 0.83 — the same level as on D02, the same patients. Removing the follow-up-time feature from D04 drops F1 by 0.17 to 0.30 and reverses the ranking. Near-perfect scores in the literature on D03 should be read as leakage.");

  // ================= 14. Comparison with article =================
  pres.addSection({ title: "Discussion and conclusion" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Discussion and conclusion" });
  s.addText("Comparison with the reference article", { placeholder: "title" });
  const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: HEX.dk2 } } });
  const tbl = [
    [hdr("Aspect"), hdr("Mahajan et al. (2024)"), hdr("This study")],
    ["Best method", "Multi-level stacking (50 wins), classical stacking (48)", "Ensemble stacking (best avg. rank), multi-level stacking 2nd"],
    ["Worst ensemble", "LogitBoost", "AdaBoost with stumps"],
    ["Validation", "Train / validation / test split", "Nested CV, 5 outer × 3 inner folds"],
    ["Significance", "Not tested", "Top ensembles tied; all significantly better than a tree"],
    ["Classical stacking", "2nd", "Mid-table (rank 7.0–7.5): weak base learners limit it"],
    ["Data issues", "Not discussed", "Duplicates, leakage, label validity quantified"],
  ];
  s.addTable(tbl, { x: 0.6, y: 1.4, w: 12.1, colW: [2.4, 4.6, 5.1], fontSize: 14, fontFace: "+mn-lt", color: "1B2631",
    border: { type: "solid", pt: 0.5, color: "D5DEE2" }, fill: { color: "FFFFFF" }, rowH: 0.66, valign: "middle", margin: 0.08 });
  txt(s, "Confirmed: stacking of diverse learners is the most consistent approach.   Qualified: its edge over Random Forest, Extra Trees and soft voting is small and not significant.",
    { x: 0.6, y: 6.3, w: 12.1, h: 0.6, fontSize: 15, bold: true, color: C.text2 });
  s.addNotes("Our results confirm the qualitative conclusion of the article but qualify its strength. Stacking wins on average, but with proper statistics it is tied with random forest, extra trees and soft voting, and it is fragile on noisy or ordered data.");

  // ================= 15. Conclusion =================
  s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "Discussion and conclusion" });
  s.addText("Conclusion", { placeholder: "title" });
  const ccol = [
    ["Main findings", [
      "Ensembles beat a single tree: ≈ +4 % accuracy, +6 % F1, +7.5 % AUC",
      "Ensemble and multi-level stacking rank 1st and 2nd",
      "Top five within 0.4 pt — soft voting gives the same at a fraction of the cost",
      "Duplicates and leakage move scores more than the algorithm does"]],
    ["Limitations", [
      "10 of 16 datasets; all small public benchmarks",
      "Compact grids; voting / stacking not tuned",
      "CatBoost, LogitBoost, dagging not included",
      "Low statistical power with 10 datasets"]],
    ["Future work", [
      "More datasets and the missing variants",
      "Threshold tuning, calibration, AUPRC",
      "Class weights / SMOTE inside CV",
      "SHAP explanations, fairness, external validation"]],
  ];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.15;
    card(s, x, 1.45, 3.9, 4.9, "124B59", "conclusion card");
    txt(s, ccol[i][0], { x: x + 0.3, y: 1.65, w: 3.4, h: 0.5, fontSize: 20, bold: true, color: i === 0 ? "7FE0CF" : i === 1 ? "F9B5A6" : "A9CFF7" });
    txt(s, ccol[i][1].map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < ccol[i][1].length - 1 } })),
      { x: x + 0.3, y: 2.3, w: 3.35, h: 3.9, fontSize: 16, color: "FFFFFF", paraSpaceAfter: 12 });
  }
  txt(s, "Thank you — questions?", { x: 0.6, y: 6.8, w: 8, h: 0.45, fontSize: 16, italic: true, color: "BFE3E6" });
  s.addNotes("Close with the three columns: what we found, what limits it, and what we would do next. Key message: ensembles help, stacking is the most consistent, but the leading ensembles are statistically tied, and data quality matters more than the choice of ensemble.");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
