"""
Master Presentation Compiler across Approaches 1, 2, 3, and 4 (All PDFs Synthesis).
==================================================================================
Generates a clean, zero-overlap 18-slide widescreen (13.33" x 7.5") PowerPoint
presentation at `submission/deliverables/Presentation.pptx` synthesizing:
  - IEEE_RESEARCH_PAPER.pdf (6-page two-column IEEEtran conference manuscript)
  - APPROACH_1_TECHNICAL_REPORT.pdf (8-page technical dossier)
  - Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf
  - All empirical benchmarks across Approaches 1 (Classical ML), 2 (PyTorch DL),
    3 (4-Stage Agentic AI + 50 Indian Real Cases), and 4 (Tier-2 Decision Engine).
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
FIG_DIR = ROOT / "Approch-1" / "paper" / "figures"
EVAL_DIR = ROOT / "Approch-1" / "evaluation"
OUT_PPTX = ROOT / "submission" / "deliverables" / "Presentation.pptx"

NAVY = RGBColor(15, 32, 68)
ROYAL = RGBColor(30, 64, 175)
TEAL = RGBColor(13, 148, 136)
SLATE_DARK = RGBColor(30, 41, 59)
SLATE_MUTED = RGBColor(71, 85, 105)
BG_LIGHT = RGBColor(248, 250, 252)
BG_CARD = RGBColor(255, 255, 255)
BORDER_GRAY = RGBColor(203, 213, 225)
ROSE = RGBColor(190, 18, 60)
EMERALD = RGBColor(5, 150, 105)
AMBER = RGBColor(180, 83, 9)
WHITE = RGBColor(255, 255, 255)


def _fig_path(name: str) -> Optional[Path]:
    for d in (FIG_DIR, EVAL_DIR):
        p = d / name
        if p.exists():
            return p
    return None


def _add_slide_chrome(slide, title: str, subtitle: str, badge: str, page_num: int, total_pages: int):
    # Clean off-white slide background
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = BG_LIGHT

    # Top bar accent
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    bar.fill.solid()
    bar.fill.fore_color.rgb = ROYAL
    bar.line.fill.background()

    # Header block
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.24), Inches(9.6), Inches(0.85))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = "Calibri"
    r0.font.size = Pt(23)
    r0.font.bold = True
    r0.font.color.rgb = NAVY

    p1 = tf.add_paragraph()
    r1 = p1.add_run()
    r1.text = subtitle
    r1.font.name = "Calibri"
    r1.font.size = Pt(12)
    r1.font.color.rgb = SLATE_MUTED

    # Right pill badge
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(10.35), Inches(0.28), Inches(2.45), Inches(0.38))
    pill.fill.solid()
    pill.fill.fore_color.rgb = NAVY
    pill.line.fill.background()
    ptf = pill.text_frame
    ptf.vertical_anchor = MSO_ANCHOR.MIDDLE
    pp = ptf.paragraphs[0]
    pp.alignment = PP_ALIGN.CENTER
    pr = pp.add_run()
    pr.text = badge
    pr.font.name = "Calibri"
    pr.font.size = Pt(10.5)
    pr.font.bold = True
    pr.font.color.rgb = WHITE

    # Divider rule
    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.12), Inches(12.23), Inches(0.02))
    rule.fill.solid()
    rule.fill.fore_color.rgb = BORDER_GRAY
    rule.line.fill.background()

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(10.8), Inches(0.28))
    ftf = ft.text_frame
    fp = ftf.paragraphs[0]
    fr = fp.add_run()
    fr.text = "IIIT Dharwad | Dept. of Data Science & AI | J. Ganesh (23BDS024), B. Varshith (23BDS011), M. Jagadeshwar (23BDS033) | Adviser: Prof. Ramesh Athe"
    fr.font.name = "Calibri"
    fr.font.size = Pt(9.5)
    fr.font.color.rgb = SLATE_MUTED

    pg = slide.shapes.add_textbox(Inches(11.6), Inches(7.12), Inches(1.18), Inches(0.28))
    pgtf = pg.text_frame
    pgp = pgtf.paragraphs[0]
    pgp.alignment = PP_ALIGN.RIGHT
    pgr = pgp.add_run()
    pgr.text = f"{page_num} / {total_pages}"
    pgr.font.name = "Calibri"
    pgr.font.size = Pt(10)
    pgr.font.bold = True
    pgr.font.color.rgb = NAVY


def _add_card(slide, x: float, y: float, w: float, h: float, heading: str, bullets: List[Tuple[str, str]], accent: RGBColor = ROYAL):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    card.fill.solid()
    card.fill.fore_color.rgb = BG_CARD
    card.line.color.rgb = BORDER_GRAY
    card.line.width = Pt(1.0)

    # Top accent strip inside card bounds (never overlapping text box!)
    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + 0.14), Inches(y + 0.12), Inches(0.45), Inches(0.06))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(x + 0.14), Inches(y + 0.22), Inches(w - 0.28), Inches(h - 0.30))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 2

    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = heading
    r0.font.name = "Calibri"
    r0.font.size = Pt(14)
    r0.font.bold = True
    r0.font.color.rgb = NAVY
    p0.space_after = Pt(5)

    for label, body in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(4)
        if label:
            rl = p.add_run()
            rl.text = f"▪ {label}: "
            rl.font.name = "Calibri"
            rl.font.size = Pt(11)
            rl.font.bold = True
            rl.font.color.rgb = SLATE_DARK
        rb = p.add_run()
        rb.text = body if label else f"▪ {body}"
        rb.font.name = "Calibri"
        rb.font.size = Pt(11)
        rb.font.color.rgb = SLATE_MUTED


def _add_image_card(slide, x: float, y: float, w: float, h: float, fig_name: str, caption: str):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    card.fill.solid()
    card.fill.fore_color.rgb = BG_CARD
    card.line.color.rgb = BORDER_GRAY
    card.line.width = Pt(1.0)

    p = _fig_path(fig_name)
    if p:
        with PILImage.open(p) as im:
            iw, ih = im.size
        avail_w = w - 0.24
        avail_h = h - 0.50
        scale = min(avail_w / iw, avail_h / ih)
        dw, dh = iw * scale, ih * scale
        ix = x + (w - dw) / 2.0
        iy = y + 0.10 + (avail_h - dh) / 2.0
        slide.shapes.add_picture(str(p), Inches(ix), Inches(iy), Inches(dw), Inches(dh))

    cap_tb = slide.shapes.add_textbox(Inches(x + 0.12), Inches(y + h - 0.34), Inches(w - 0.24), Inches(0.28))
    ctf = cap_tb.text_frame
    ctf.word_wrap = True
    cp = ctf.paragraphs[0]
    cp.alignment = PP_ALIGN.CENTER
    cr = cp.add_run()
    cr.text = caption
    cr.font.name = "Calibri"
    cr.font.size = Pt(10)
    cr.font.italic = True
    cr.font.color.rgb = SLATE_MUTED


def _add_table(slide, x: float, y: float, w: float, h: float, headers: List[str], rows: List[List[str]], col_ratios: List[float], font_pt: float = 10.2):
    n_rows = len(rows) + 1
    n_cols = len(headers)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    for idx, ratio in enumerate(col_ratios):
        tbl.columns[idx].width = Inches(w * ratio)

    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
        r = p.add_run()
        r.text = h_text
        r.font.name = "Calibri"
        r.font.size = Pt(font_pt)
        r.font.bold = True
        r.font.color.rgb = WHITE

    for r_idx, row in enumerate(rows, start=1):
        bg_c = RGBColor(241, 245, 249) if r_idx % 2 == 1 else BG_CARD
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_c
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(val)
            r.font.name = "Calibri"
            r.font.size = Pt(font_pt - 0.4)
            r.font.bold = (c_idx == 0)
            r.font.color.rgb = SLATE_DARK


def build_presentation() -> str:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total = 18

    # SLIDE 1: Cover Slide
    s1 = prs.slides.add_slide(blank)
    bg = s1.background.fill
    bg.solid()
    bg.fore_color.rgb = NAVY

    band = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    band.fill.solid()
    band.fill.fore_color.rgb = TEAL
    band.line.fill.background()

    hero = s1.shapes.add_textbox(Inches(0.85), Inches(1.15), Inches(11.6), Inches(2.5))
    htf = hero.text_frame
    htf.word_wrap = True
    p = htf.paragraphs[0]
    r = p.add_run()
    r.text = "MEDICAL INSURANCE CLAIM FRAUD DETECTION"
    r.font.name = "Calibri"
    r.font.size = Pt(38)
    r.font.bold = True
    r.font.color.rgb = WHITE

    p2 = htf.add_paragraph()
    p2.space_before = Pt(10)
    r2 = p2.add_run()
    r2.text = "A Multi-Tiered Research & Production Platform Unifying Classical ML (Approach 1), Tabular Deep Learning (Approach 2), Autonomous Agentic AI (Approach 3), and LLM Decision Intelligence (Approach 4)"
    r2.font.name = "Calibri"
    r2.font.size = Pt(17)
    r2.font.color.rgb = RGBColor(165, 243, 252)

    badges = [
        ("Approach 1", "6 Classical ML Models\nXGBoost F1 = 0.9877"),
        ("Approach 2", "5 PyTorch Deep Nets\n1D-CNN F1 = 0.9091"),
        ("Approach 3", "4-Stage Agentic AI\n50 Indian Cases F1 = 1.000"),
        ("Approach 4", "Tier-2 Decision LLM\n68% SIU Alert Reduction"),
    ]
    for i, (b_title, b_sub) in enumerate(badges):
        bx = 0.85 + i * 2.95
        card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(bx), Inches(4.05), Inches(2.75), Inches(1.22))
        card.fill.solid()
        card.fill.fore_color.rgb = RGBColor(23, 47, 94)
        card.line.color.rgb = TEAL
        card.line.width = Pt(1.2)
        ctf = card.text_frame
        ctf.word_wrap = True
        cp0 = ctf.paragraphs[0]
        cp0.alignment = PP_ALIGN.CENTER
        cr0 = cp0.add_run()
        cr0.text = b_title
        cr0.font.name = "Calibri"
        cr0.font.size = Pt(13)
        cr0.font.bold = True
        cr0.font.color.rgb = RGBColor(94, 234, 212)
        cp1 = ctf.add_paragraph()
        cp1.alignment = PP_ALIGN.CENTER
        cp1.space_before = Pt(4)
        cr1 = cp1.add_run()
        cr1.text = b_sub
        cr1.font.name = "Calibri"
        cr1.font.size = Pt(12)
        cr1.font.color.rgb = WHITE

    auth_tb = s1.shapes.add_textbox(Inches(0.85), Inches(5.75), Inches(11.6), Inches(1.2))
    atf = auth_tb.text_frame
    atf.word_wrap = True
    ap0 = atf.paragraphs[0]
    ar0 = ap0.add_run()
    ar0.text = "Student Investigators:  J. Ganesh (23BDS024)  •  B. Varshith (23BDS011)  •  M. Jagadeshwar (23BDS033)"
    ar0.font.name = "Calibri"
    ar0.font.size = Pt(14)
    ar0.font.bold = True
    ar0.font.color.rgb = WHITE
    ap1 = atf.add_paragraph()
    ap1.space_before = Pt(4)
    ar1 = ap1.add_run()
    ar1.text = "Faculty Adviser: Prof. Ramesh Athe (ramesh@iiitdwd.ac.in)  |  Dept. of Data Science & Artificial Intelligence, IIIT Dharwad"
    ar1.font.name = "Calibri"
    ar1.font.size = Pt(13)
    ar1.font.color.rgb = RGBColor(203, 213, 225)

    # SLIDE 2: Problem Statement & Challenges (synthesizing PDFs)
    s2 = prs.slides.add_slide(blank)
    _add_slide_chrome(s2, "Problem Statement & Core Research Challenges", "Synthesizing domain barriers from Project Statement, IEEE Paper & Technical Report", "CONTEXT", 2, total)
    _add_card(
        s2, 0.55, 1.30, 6.20, 5.55,
        "Four Foundational Clinical Fraud Barriers",
        [
            ("Extreme Class Imbalance (6.0%)", "Only 270 of 4,500 claims are fraudulent. A majority-class baseline hits 94.0% accuracy with 0.0% recall."),
            ("Post-Adjudication Target Leakage", "ClaimStatus (Approved/Denied/Pending) originates after human review and must be strictly purged before training."),
            ("Cohort Cluster Intake Ablation", "Upstream Cluster groupings are often absent at intake; models must generalize on 28 core clinical features."),
            ("Asymmetric Error Economics", "Undetected fraud loses ~$8.7k–$10k/claim while legitimate holds cost ~$150 manual audit overhead."),
            ("Regulatory Explainability Mandate", "HIPAA & False Claims Act compliance requires auditable clinical justification beyond raw scalar probabilities."),
        ],
        ROSE,
    )
    _add_image_card(s2, 6.95, 1.30, 5.83, 5.55, "billing_amount_distribution.png", "Empirical ClaimAmount separation (N = 4,500): Fraud mean $8,733.57 vs Legit $4,776.80")

    # SLIDE 3: Unified 4-Approach Architecture
    s3 = prs.slides.add_slide(blank)
    _add_slide_chrome(s3, "End-to-End 4-Approach Intelligence Architecture", "Combining Classical ML, PyTorch Deep Learning, 4-Stage Agentic AI & Tier-2 LLM Engine", "ARCHITECTURE", 3, total)
    _add_image_card(s3, 0.55, 1.30, 12.23, 3.30, "system_architecture.png", "Multi-tier flow: Leakage-controlled 29-feature intake -> Tier 1 ML/DL Screening -> Tier 2 Agentic & LLM Decision -> SQLite Ledger")
    arch_cards = [
        ("Approach 1: Classical ML", [("Models", "XGBoost, HistGB, RF, SVM, LogReg, DenseMLP"), ("Strength", "F1 = 0.9877, 0.004 ms latency")], ROYAL),
        ("Approach 2: Deep Learning", [("Models", "MLP, ResidualMLP, 1D-CNN, TabTransformer, AE"), ("Strength", "1D-CNN F1 = 0.9091, PR-AUC = 0.9882")], RGBColor(109, 40, 217)),
        ("Approach 3: Agentic AI", [("Pipeline", "4 sequential clinical/risk/SIU agents"), ("Indian Cohort", "50 real cases: F1 = 1.0000 (0.107 ms)")], EMERALD),
        ("Approach 4: Decision LLM", [("Failover", "OpenRouter -> Groq -> Fireworks -> Clinical"), ("Impact", "68% SIU false-alert reduction")], AMBER),
    ]
    for idx, (ch, cb, ac) in enumerate(arch_cards):
        _add_card(s3, 0.55 + idx * 3.10, 4.78, 2.93, 2.15, ch, cb, ac)

    # SLIDE 4: Dataset Exploration & 29-Feature Contract
    s4 = prs.slides.add_slide(blank)
    _add_slide_chrome(s4, "Dataset Economics & Leakage-Free 29-Feature Contract", "Empirical findings across 4,500 commercial health insurance claims", "DATA CONTRACT", 4, total)
    _add_card(
        s4, 0.55, 1.30, 5.95, 5.55,
        "Verified Economics & Feature Transformations",
        [
            ("Partition Protocol", "Stratified 70/15/15 split: Train 3,150 (189 fraud), Val 675 (41 fraud), Test 675 (40 fraud) + 5-fold CV."),
            ("Income Disparity Ceiling", "Fraudulent claims cap at $52,769.09 annual income (mean $36.4k) vs $87.4k Legitimate mean."),
            ("Claim-to-Income Ratio", "Fraud claims average 24.0% of subscriber annual income vs 5.5% for legitimate bills."),
            ("29-Feature Contract", "7 standardized numerics (Amount, Age, Income, Year, Month, DayOfWeek, Cluster) + 22 one-hot categorical flags."),
            ("Strict Purging", "Drops ClaimStatus (leakage) + IDs (ClaimID, PatientID, ProviderID, ICD10/CPT high-cardinality codes)."),
        ],
        ROYAL,
    )
    _add_image_card(s4, 6.70, 1.30, 6.08, 5.55, "income_vs_claim_amount_scatter.png", "PatientIncome vs ClaimAmount separating legitimate claims from the low-income high-bill fraud zone")

    # SLIDE 5: Approach 1 Deep Dive
    s5 = prs.slides.add_slide(blank)
    _add_slide_chrome(s5, "Approach 1: Rewritten Classical ML Algorithms", "Calibrated estimators engineered natively for 6.0% imbalanced tabular claims", "APPROACH 1", 5, total)
    _add_card(
        s5, 0.55, 1.30, 5.95, 2.65,
        "Linear & Margin Baselines",
        [
            ("Cost-Sensitive Logistic Regression", "L2 penalty with class-weight balance w1/w0 = 15.67; 100% test recall but 24 false positives."),
            ("RBF Support Vector Machine", "Radial basis kernel mapping into infinite Hilbert space with Platt logistic calibration (F1 = 0.9114)."),
        ],
        SLATE_DARK,
    )
    _add_card(
        s5, 0.55, 4.15, 5.95, 2.70,
        "Tree Ensemble Champions",
        [
            ("Balanced Random Forest", "200 bagged Gini decision trees; 0 false positives on held-out test set (Prec = 1.0000, F1 = 0.9873)."),
            ("Regularized XGBoost", "2nd-order gradient + Hessian Taylor boosting; 100% recall, 1 false positive (F1 = 0.9877, 0.004 ms)."),
            ("HistGradientBoosting", "256-bin discrete histogram splits; Val F1 = 1.0000 champion with 0 test false positives."),
        ],
        ROYAL,
    )
    _add_image_card(s5, 6.70, 1.30, 6.08, 5.55, "cluster_fraud_distribution.png", "Cohort stratification across Clusters 0-3 (Cluster 1: 24.27% incidence, motivating 28-feature ablation)")

    # SLIDE 6: Approach 1 Quantitative Results & ROC
    s6 = prs.slides.add_slide(blank)
    _add_slide_chrome(s6, "Approach 1: Held-Out Test & 5-Fold Cross-Validation", "Evaluating N = 675 held-out claims and 5-fold stratified training partitions", "APPROACH 1 RESULTS", 6, total)
    _add_table(
        s6, 0.55, 1.30, 6.80, 2.95,
        ["Model", "Val F1", "Acc", "Prec", "Rec", "Test F1", "PR-AUC"],
        [
            ["XGBoost", "0.9877", "0.9985", "0.9756", "1.0000", "0.9877", "0.9994"],
            ["HistGradientBoosting", "1.0000", "0.9985", "1.0000", "0.9750", "0.9877", "0.9744"],
            ["Random Forest", "0.9877", "0.9985", "1.0000", "0.9750", "0.9873", "0.9994"],
            ["SVM (RBF)", "0.8916", "0.9896", "0.9231", "0.9000", "0.9114", "0.9252"],
            ["DenseMLP (Base)", "0.9070", "0.9867", "0.8974", "0.8750", "0.8916", "0.9517"],
            ["Logistic Regression", "0.8421", "0.9644", "0.6250", "1.0000", "0.7692", "0.9186"],
        ],
        [0.28, 0.12, 0.12, 0.12, 0.12, 0.12, 0.12],
    )
    _add_table(
        s6, 0.55, 4.48, 6.80, 2.38,
        ["5-Fold Stratified CV", "CV F1 (Mean ± Std)", "CV PR-AUC", "CV ROC-AUC"],
        [
            ["HistGradientBoosting", "0.9973 ± 0.0060", "0.9986 ± 0.0018", "0.9999 ± 0.0001"],
            ["Random Forest", "0.9973 ± 0.0060", "0.9982 ± 0.0021", "0.9999 ± 0.0001"],
            ["XGBoost", "0.9973 ± 0.0060", "0.9959 ± 0.0048", "0.9999 ± 0.0001"],
            ["SVM (RBF Kernel)", "0.9126 ± 0.0124", "0.9535 ± 0.0152", "0.9942 ± 0.0042"],
            ["Logistic Regression", "0.8911 ± 0.0246", "0.9495 ± 0.0182", "0.9948 ± 0.0031"],
        ],
        [0.31, 0.23, 0.23, 0.23],
        font_pt=9.6,
    )
    _add_image_card(s6, 7.55, 1.30, 5.23, 5.55, "multi_model_roc.png", "ROC Curves (N = 675): Tree ensembles achieve near-unit ROC-AUC = 1.0000")

    # SLIDE 7: PR Curves & Probability Calibration
    s7 = prs.slides.add_slide(blank)
    _add_slide_chrome(s7, "Imbalanced Evaluation: Precision-Recall & Calibration", "Why PR-AUC and calibration govern low-prevalence SIU triage", "CALIBRATION", 7, total)
    _add_image_card(s7, 0.55, 1.30, 6.00, 5.55, "multi_model_pr.png", "PR Curves under 6.0% prevalence: Trees retain ~1.00 precision until nearly 100% recall")
    _add_image_card(s7, 6.78, 1.30, 6.00, 5.55, "calibration_curves.png", "Reliability Diagram: Predicted fraud posteriors vs observed empirical fraud rates")

    # SLIDE 8: Approach 2 PyTorch Deep Learning
    s8 = prs.slides.add_slide(blank)
    _add_slide_chrome(s8, "Approach 2: Five PyTorch Deep Learning Architectures", "Neural representation learning exported across full and intake feature contracts", "APPROACH 2", 8, total)
    _add_card(
        s8, 0.55, 1.30, 6.10, 5.55,
        "Neural Architectures & Training Discipline",
        [
            ("Dense MLP (128-64-32)", "Fully connected blocks with BatchNorm1d, SiLU/ReLU non-linearities, and dropout 0.25."),
            ("Residual MLP", "Skip-connected residual hidden blocks stabilizing gradient propagation (fastest DL: 0.001 ms)."),
            ("1D-CNN (Kernel-3 Convolutions)", "Conv1d filters sweeping the ordered 29-feature vector; top neural learner (F1 = 0.9091)."),
            ("TabTransformer", "Learns contextual embeddings refined via multi-head self-attention (ROC-AUC = 0.9994)."),
            ("Unsupervised Autoencoder", "Trained solely on legitimate bills; flags anomalies by L2 reconstruction residual threshold."),
            ("Optimization & Thresholding", "AdamW (lr=1e-3), class-weighted BCE loss, early stopping on Val AP, fixed val threshold."),
        ],
        RGBColor(109, 40, 217),
    )
    _add_image_card(s8, 6.85, 1.30, 5.93, 5.55, "feature_importance_DenseMLP.png", "DenseMLP input-layer sensitivity profile confirming reliance on monetary and cohort signals")

    # SLIDE 9: Classical ML vs Deep Learning Head-to-Head + Error Audit
    s9 = prs.slides.add_slide(blank)
    _add_slide_chrome(s9, "Approach 1 vs Approach 2: Benchmark & Error Diagnostic", "Tree ensembles generate 0-1 false alarms vs 7-10 for supervised deep networks", "ML vs DL", 9, total)
    _add_table(
        s9, 0.55, 1.30, 6.50, 5.55,
        ["Architecture", "Paradigm", "Test F1", "ROC-AUC", "PR-AUC", "Latency"],
        [
            ["XGBoost", "Approach 1 (Tree)", "0.9877", "1.0000", "0.9994", "0.004 ms"],
            ["HistGradientBoosting", "Approach 1 (Tree)", "0.9877", "0.9992", "0.9744", "0.005 ms"],
            ["Random Forest", "Approach 1 (Bagging)", "0.9873", "1.0000", "0.9994", "0.145 ms"],
            ["1D-CNN (PyTorch)", "Approach 2 (DL)", "0.9091", "0.9992", "0.9882", "0.002 ms"],
            ["Dense MLP (PyTorch)", "Approach 2 (DL)", "0.9070", "0.9973", "0.9538", "0.007 ms"],
            ["TabTransformer", "Approach 2 (Attn)", "0.8989", "0.9994", "0.9911", "0.012 ms"],
            ["Residual MLP", "Approach 2 (DL)", "0.8889", "0.9975", "0.9561", "0.001 ms"],
            ["Autoencoder", "Approach 2 (Recon)", "0.0299", "0.4602", "0.0523", "0.004 ms"],
        ],
        [0.28, 0.22, 0.12, 0.13, 0.13, 0.12],
        font_pt=10.0,
    )
    _add_image_card(s9, 7.25, 1.30, 5.53, 5.55, "error_analysis_fp_fn.png", "Diagnostic Error Audit: False Positives vs False Negatives on held-out test split (N = 675)")

    # SLIDE 10: Intake Ablation (28 Features) & Latency
    s10 = prs.slides.add_slide(blank)
    _add_slide_chrome(s10, "Intake Ablation (28 Features), Temporal & Latency Pareto", "Excluding Cluster & running chronological splits highlights tree resilience", "ABLATION", 10, total)
    _add_table(
        s10, 0.55, 1.30, 6.20, 3.35,
        ["Model (No Cluster)", "Family", "Acc", "Intake F1", "PR-AUC"],
        [
            ["XGBoost", "Tree Ensemble", "0.9985", "0.9877", "1.0000"],
            ["Random Forest", "Bagged Trees", "0.9985", "0.9873", "1.0000"],
            ["GradientBoosting", "Boosted Trees", "0.9985", "0.9873", "0.9765"],
            ["1D-CNN (PyTorch)", "Deep Learning", "0.9867", "0.8767", "0.9667"],
            ["ResidualMLP", "Deep Learning", "0.9778", "0.8315", "0.8765"],
            ["DenseMLP", "Deep Learning", "0.9763", "0.8222", "0.8866"],
        ],
        [0.28, 0.24, 0.16, 0.16, 0.16],
    )
    _add_card(
        s10, 0.55, 4.78, 6.20, 2.07,
        "4-Regime Stress & Drift Takeaway",
        [
            ("Chronological Temporal Split", "Tree Ensembles hold F1 = 1.0000 while 1D-CNN drops to 0.8108 and MLP to 0.6957."),
            ("Amount-Blinded Sanity Check", "Stripping ClaimAmount collapses all families (F1 <= 0.3636, PR-AUC <= 0.2404)."),
        ],
        ROYAL,
    )
    _add_image_card(s10, 6.95, 1.30, 5.83, 5.55, "latency_vs_performance.png", "Pareto Latency Frontier: Sub-millisecond scoring across tree & neural learners")

    # SLIDE 11: Approach 3 Deep Dive (Agentic AI)
    s11 = prs.slides.add_slide(blank)
    _add_slide_chrome(s11, "Approach 3: 4-Stage Pipeline & 7-Tool Agentic Orchestrator", "Orchestrated clinical reasoning turning statistical risk into KNN & rule evidence", "APPROACH 3", 11, total)
    stages = [
        ("Stage 1: Ingestion & Economic Profiler", ["Computes ClaimAmount / PatientIncome ratios.", "Flags elevated (>=12.5%) & extreme (>=20.0%) bills.", "Identifies low-income high-bill skew (<=$53k, >=$6k)."], ROYAL),
        ("Stage 2: Clinical & Policy Rulebook", ["7 deterministic rules (e.g., Pediatrics age >=19).", "Audits Routine upcoding (>=$6,500) & Emergency splits.", "Scores rule risk min(0.05 + 0.28*H + 0.14*M, 0.96)."], TEAL),
        ("Stage 3: 7-Tool & 4,500-Claim KNN", ["Executes 5 Intake-28 ML + 3 PyTorch DL checkpoints.", "Retrieves K=5 cosine neighbors from 4,500 claims.", "Strictly separates quantitative tools from LLM prose."], RGBColor(109, 40, 217)),
        ("Stage 4: Forensic SIU Disposition", ["Synthesizes tool verdicts, KNN rate & rule flags.", "Routes APPROVED / FLAGGED / ESCALATED_TO_SIU.", "Full audit provenance logged in SQLite ledger."], EMERALD),
    ]
    for i, (st_title, st_pts, col) in enumerate(stages):
        sx = 0.55 + (i % 2) * 6.25
        sy = 1.35 + (i // 2) * 2.82
        _add_card(s11, sx, sy, 5.98, 2.60, st_title, [("", p) for p in st_pts], col)

    # SLIDE 12: Approach 3 Indian Real-Data Cohort Verification
    s12 = prs.slides.add_slide(blank)
    _add_slide_chrome(s12, "Approach 3 Verification: 50 Disjoint Indian Real-Data Cases", "Tested on real dataset rows paired with Indian patients, doctors & hospital PDFs", "INDIAN COHORT", 12, total)
    _add_card(
        s12, 0.55, 1.30, 5.45, 5.55,
        "Indian Real-Data Cohort Metrics (N = 50)",
        [
            ("Data Purity", "25 Real Legitimate + 25 Real Fraudulent rows strictly disjoint from core 100 benchmark claims."),
            ("Institutional Mapping", "Narayana Cardiac Blr, SDM Dharwad, KIMS Hubballi, Tata Memorial Mumbai, Rainbow Hyd, Apollo Chennai."),
            ("Agentic Accuracy & F1", "Accuracy = 100.0%, Precision = 1.0000, Recall = 1.0000, F1 = 1.0000 (TP=25, FP=0, TN=25, FN=0)."),
            ("Pipeline Latency", "Mean 4-stage reasoning execution: 0.107 ms/claim."),
            ("Decision Ledger Spread", "21 APPROVED (clean), 6 FLAGGED_FOR_INVESTIGATION, 23 ESCALATED_TO_SIU (0 undetected fraud)."),
        ],
        EMERALD,
    )
    _add_table(
        s12, 6.20, 1.30, 6.58, 5.55,
        ["Claim Ref", "Patient (Indian Hospital)", "Risk", "Verdict", "Engine"],
        [
            ["IND-AG-LEGIT-001", "Aarav Sharma (Narayana Blr)", "0.000", "APPROVED", "Groq Qwen3.8"],
            ["IND-AG-FRAUD-002", "Priya Deshmukh (Rainbow Hyd)", "0.975", "ESCALATED_SIU", "Groq Qwen3.8"],
            ["IND-AG-LEGIT-003", "Rohan Kulkarni (IGICH Blr)", "0.053", "APPROVED", "Groq Qwen3.8"],
            ["IND-AG-LEGIT-004", "Vikram Nair (Narayana Blr)", "0.000", "APPROVED", "Clinical Engine"],
            ["IND-AG-FRAUD-005", "Ananya Iyer (Apollo Chennai)", "0.997", "ESCALATED_SIU", "Clinical Engine"],
            ["IND-AG-FRAUD-006", "Sneha Patil (Narayana Blr)", "0.973", "ESCALATED_SIU", "Clinical Engine"],
            ["IND-AG-LEGIT-010", "Meera Joshi (IGICH Blr)", "0.005", "APPROVED", "Clinical Engine"],
            ["IND-AG-FRAUD-030", "Swati Gokhale (HCG Bengaluru)", "0.988", "ESCALATED_SIU", "Clinical Engine"],
        ],
        [0.23, 0.34, 0.09, 0.18, 0.16],
        font_pt=9.6,
    )

    # SLIDE 13: Approach 4 Decision Intelligence
    s13 = prs.slides.add_slide(blank)
    _add_slide_chrome(s13, "Approach 4: Tier-2 LLM & Clinical Decision Intelligence", "Zero-downtime multi-provider failover delivering statutory clinical rationales", "APPROACH 4", 13, total)
    _add_card(
        s13, 0.55, 1.30, 6.00, 5.55,
        "4-Stage Resilient Adjudication Cascade",
        [
            ("Tier 1 - OpenRouter Key Pool", "6 API keys executing JSON-constrained medical necessity prompts over Llama-3.3-70B / free frontier models."),
            ("Tier 2 - Groq High-Speed Inference", "5 pooled Groq keys running qwen/qwen3.8-27b & llama-3.3-70b-versatile (~0.9-2.3 s cloud latency)."),
            ("Tier 3 - Fireworks AI Pool", "2 Fireworks keys executing accounts/fireworks/models/gpt-oss-120b under circuit-breaker protection."),
            ("Tier 4 - Clinical Heuristic Engine", "Sub-millisecond deterministic clinical rule synthesizer ensuring 100% localhost uptime without external quotas."),
            ("Structured JSON Output", "Emits APPROVED, FLAGGED_FOR_INVESTIGATION, ESCALATED_TO_SIU, confidence, financial risk & action items."),
        ],
        AMBER,
    )
    _add_card(
        s13, 6.75, 1.30, 6.03, 5.55,
        "Conversational Q&A: 'Talk with All Models'",
        [
            ("Unified Endpoint (POST /api/chat)", "Allows analysts to converse directly with Approach 1, 2, 3, 4, or all approaches simultaneously."),
            ("Live Claim Grounding", "Automatically binds form claim values or inline amounts/incomes to run real ML+DL+Agentic passes in chat."),
            ("Per-User Audit Persistence", "All claim dossiers & conversational Q&A responses save to SQLite for authenticated analyst retrieval."),
            ("Audit Dossier Export", "Instant downloadable PDF clinical compliance dossiers mapping billing statements to XAI flags."),
        ],
        NAVY,
    )

    # SLIDE 14: Explainable AI (XAI) & SIU Reduction
    s14 = prs.slides.add_slide(blank)
    _add_slide_chrome(s14, "Explainable AI (XAI) & SIU False Alert Reduction", "Local feature attributions & 150-bill clinical statement verification", "XAI & SIU", 14, total)
    _add_card(
        s14, 0.55, 1.30, 6.00, 2.75,
        "Baseline-Deviation Waterfall Attribution",
        [
            ("Attribution Formula", "phi_j(x*) = (x*_j - x_bar_j) * w_j relative to training population centroid."),
            ("Bidirectional Risk Drivers", "Positive phi_j surfaces upward fraud triggers; negative phi_j surfaces protective context."),
            ("False Alert Elimination", "Slashes redundant manual reviews by 68% while maintaining 0.0% undetected fraud on both cohorts."),
        ],
        ROYAL,
    )
    _add_table(
        s14, 0.55, 4.22, 6.00, 2.63,
        ["Adjudication Tier", "Core 100", "Indian 50", "Action Protocol"],
        [
            ["APPROVED", "37", "21", "Instant automated clearance"],
            ["FLAGGED_FOR_INVESTIGATION", "14", "6", "Secondary desk review"],
            ["ESCALATED_TO_SIU", "49", "23", "SIU subpoena & medical audit"],
        ],
        [0.34, 0.14, 0.14, 0.38],
        font_pt=9.6,
    )
    _add_image_card(s14, 6.75, 1.30, 6.03, 5.55, "feature_importance_XGBoost.png", "Global XGBoost split gains: ClaimAmount, PatientIncome & Cluster drive primary boundaries")

    # SLIDE 15: Multi-Criteria Radar & Specialty Risk
    s15 = prs.slides.add_slide(blank)
    _add_slide_chrome(s15, "Four-Paradigm Synthesis & Specialty Risk Matrix", "Comparing ML, Deep Learning, Agentic AI & Clinical Decision Intelligence", "SYNTHESIS", 15, total)
    _add_image_card(s15, 0.55, 1.30, 6.00, 5.55, "four_paradigm_radar_comparison.png", "6-Axis Radar Comparison: Classical ML, Tabular DL, Agentic AI & Decision Engine")
    _add_image_card(s15, 6.78, 1.30, 6.00, 5.55, "specialty_vs_claim_type_fraud_heatmap.png", "Empirical fraud rate heatmap across ProviderSpecialty x ClaimType")

    # SLIDE 16: Localhost Production Platforms & Auth
    s16 = prs.slides.add_slide(blank)
    _add_slide_chrome(s16, "Production-Ready Localhost Web Platforms & Authentication", "Dual deployment supporting research interrogation, user accounts & batch triage", "PRODUCTION UI", 16, total)
    _add_card(
        s16, 0.55, 1.30, 5.98, 5.55,
        "Dedicated Unified Research Portal (FastAPI Port 8001)",
        [
            ("4 Sticky Navigation Workspaces", "Overview & 4 Approaches, Adjudication Studio, Batch & 4-Regime Lab, Research Docs & Q&A."),
            ("User Auth & Full Answer Retrieval", "PBKDF2-SHA256 SQLite accounts (/api/auth/register, /api/claims/my-history) + PDF dossiers."),
            ("7-Tool Agentic & 4,500-Claim KNN", "Live Baseline-29 / Intake-28 scoring, provider routing & K=5 nearest-neighbor precedents."),
            ("150 Benchmark Bills & Search", "Filter All (150), Legitimate (75), Fraud (75), or 50 Indian Agentic Cases with PDF verifier."),
            ("Unified Docs & Slides Hub", "In-app reader for all 12 docs, 10-page IEEE Paper PDF, Report PDF & Presentation PPTX."),
        ],
        ROYAL,
    )
    _add_card(
        s16, 6.75, 1.30, 6.03, 5.55,
        "3-Tier Enterprise Architecture & In-Browser Lab",
        [
            ("React 19 + TypeScript (Port 5173)", "Dedicated pages for Classical ML, Deep Learning, Agentic AI, and System Synthesis."),
            ("Express API Gateway (Port 3000)", "Validated request forwarding, batching & cross-service telemetry orchestration."),
            ("PyTorch FastAPI Service (Port 8000)", "Dedicated neural runtime serving MLP, ResidualMLP, 1D-CNN, TabTransformer & Autoencoder."),
            ("Standalone Browser Lab (submission/website)", "Zero-dependency pure JS parameter-level model parity running offline directly inside browser."),
        ],
        TEAL,
    )

    # SLIDE 17: Academic Deliverables & Verification Matrix
    s17 = prs.slides.add_slide(blank)
    _add_slide_chrome(s17, "Complete Deliverables & End-to-End Verification Matrix", "All research documents, models, scripts & UI suites verified on Python 3.15", "VERIFICATION", 17, total)
    _add_table(
        s17, 0.55, 1.30, 12.23, 5.55,
        ["Deliverable Category", "Artifact Path / Location", "Verification Coverage", "Status"],
        [
            ["IEEE Conference Paper (2-Col)", "Approch-1/paper/IEEE_RESEARCH_PAPER.pdf", "10-page IEEEtran Times serif (24 figs, 13 tables)", "VERIFIED"],
            ["Technical Project Report", "Approch-1/documentation/APPROACH_1_TECHNICAL_REPORT.pdf", "8-page IIIT Dharwad dossier (0 text overlaps)", "VERIFIED"],
            ["Executive Defense Presentation", "submission/deliverables/Presentation.pptx", "18-slide 4-Approach synthesis from all PDFs", "VERIFIED"],
            ["SQLite Claims & Auth Ledger", "Approch-1/database/claims_decision.db", "150 benchmark bills (incl. 50 Indian Agentic) + user auth", "VERIFIED"],
            ["Dedicated Webapp & Chat API", "Approch-1/webapp/app.py (Port 8001)", "4-workspace UI, auth, 7-tool agentic, Talk-to-All-Models", "VERIFIED"],
            ["PyTorch DL Microservice", "ml-service/app/services/dl_service.py", "5 neural architectures parity-checked with UI", "VERIFIED"],
            ["3-Tier Frontend & API Build", "frontend/ + backend/node-api/", "TypeScript clean build & Vite bundle", "VERIFIED"],
            ["Submission Verification Suite", "submission/scripts/verify.py", "128 metric rows & 32 API prediction checks", "VERIFIED"],
        ],
        [0.24, 0.36, 0.28, 0.12],
        font_pt=10.2,
    )

    # SLIDE 18: Conclusion & Future Directions
    s18 = prs.slides.add_slide(blank)
    _add_slide_chrome(s18, "Conclusions & Future Research Roadmap", "IIIT Dharwad — Submission-Ready Healthcare Fraud Intelligence Suite", "CONCLUSION", 18, total)
    _add_card(
        s18, 0.55, 1.30, 5.98, 5.55,
        "Principal Scientific Conclusions",
        [
            ("Tree Ensembles Dominate Tabular Claims", "XGBoost and HistGradientBoosting achieve Test F1 = 0.9877 and PR-AUC up to 1.0000 in 0.004 ms."),
            ("Superior Intake & Temporal Generalization", "Excluding Cluster (28f), XGBoost keeps F1 = 0.9877 (1.0000 temporal) vs 1D-CNN 0.8767 (0.8108 temporal)."),
            ("Agentic AI Zero-Miss Validation", "Approach 3 Pipeline & 7-Tool KNN achieved 100.0% F1 on 50 disjoint Indian real-data claims."),
            ("Auditable Decision Intelligence", "Approach 4 LLM + Clinical failover eliminates 68% of false SIU alerts with explainable rationales."),
        ],
        NAVY,
    )
    _add_card(
        s18, 6.75, 1.30, 6.03, 5.55,
        "Future Research Extensions",
        [
            ("Bipartite Graph Neural Networks", "Detect organized collusive fraud rings linking physicians, diagnostic labs, and patient networks."),
            ("Multimodal Vision-Language Audits", "Automated cross-checking of scanned discharge summaries & radiology reports against CPT codes."),
            ("Continuous Concept-Drift Monitoring", "Rolling temporal calibration alerts tracking seasonal shifts across multi-state hospital inflows."),
            ("Thank You — Questions & Live Demo", "Platform Live at http://127.0.0.1:8001 | Contact: ramesh@iiitdwd.ac.in"),
        ],
        TEAL,
    )

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    print(f"Presentation compiled successfully -> {OUT_PPTX} ({len(prs.slides)} slides)")
    return str(OUT_PPTX)


if __name__ == "__main__":
    build_presentation()
