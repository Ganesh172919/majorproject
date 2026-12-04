"""
IEEE Two-Column Conference Research Paper PDF Compiler (ReportLab).
=====================================================================
Generates `Approch-1/paper/IEEE_RESEARCH_PAPER.pdf` formatted in two-column IEEE-style typography inspired by the reference `ganesh.pdf`
template:
  - US Letter page size (612 x 792 pt), 2-column layout (col=251 pt, gutter=12 pt)
  - Times-Roman / Times-Bold / Times-Italic serif font family
  - Full-width header frame: centered 22 pt title & 2-row IIIT Dharwad author grid
  - Inline bold-italic `Abstract---` and `Index Terms---` inside column flow (no boxes)
  - Roman-numeral centered section headings, italic lettered subsections
  - IEEE booktabs-style tables with uppercase centered `TABLE I` captions above
  - High-DPI figures with `Fig. N.` captions placed strictly below each image
  - Two-column IEEE `[n]` references spanning Approaches 1, 2, 3, and 4
  - Page count and visual layout are checked after generation.
"""

from __future__ import annotations

import csv
import json
import html
import shutil
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.rl_config import TTFSearchPath
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    FrameBreak,
    Image,
    KeepTogether,
    NextPageTemplate,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

PAPER_DIR = Path(__file__).resolve().parents[1] / "paper"
FIGURES_DIR = PAPER_DIR / "figures"
EVAL_DIR = Path(__file__).resolve().parents[1] / "evaluation"
DL_EVAL_DIR = Path(__file__).resolve().parents[2] / "Approch-2-DL" / "evaluation"

PAGE_W, PAGE_H = letter  # 612 x 792 pt
MARGIN_X = 49.0
MARGIN_TOP = 50.0
MARGIN_BOT = 46.0
GUTTER = 12.0
CONTENT_W = PAGE_W - 2 * MARGIN_X  # 514 pt
COL_W = (CONTENT_W - GUTTER) / 2.0  # 251 pt


def _draw_page_chrome(canvas, doc):
    """Draw minimal subtle IEEE conference header/footer without visual clutter."""
    canvas.saveState()
    page_num = canvas.getPageNumber()
    canvas.setFont("PaperTimes" if "PaperTimes" in pdfmetrics.getRegisteredFontNames() else "Times-Roman", 8)
    canvas.setFillColor(colors.HexColor("#444444"))
    canvas.drawCentredString(PAGE_W / 2.0, 26.0, str(page_num))
    canvas.restoreState()


def _build_styles():
    """Construct IEEE-style serif ParagraphStyles."""
    styles = {
        "title": ParagraphStyle(
            "IEEETitle",
            fontName="Times-Roman",
            fontSize=24.0,
            leading=26.0,
            alignment=TA_CENTER,
            textColor=colors.black,
            spaceAfter=7,
        ),
        "author_name": ParagraphStyle(
            "IEEEAuthorName",
            fontName="Times-Roman",
            fontSize=10.5,
            leading=12.5,
            alignment=TA_CENTER,
            textColor=colors.black,
        ),
        "author_affil": ParagraphStyle(
            "IEEEAuthorAffil",
            fontName="Times-Italic",
            fontSize=9.0,
            leading=11.0,
            alignment=TA_CENTER,
            textColor=colors.black,
        ),
        "author_email": ParagraphStyle(
            "IEEEAuthorEmail",
            fontName="Times-Roman",
            fontSize=8.8,
            leading=10.5,
            alignment=TA_CENTER,
            textColor=colors.black,
        ),
        "abstract": ParagraphStyle(
            "IEEEAbstract",
            fontName="Times-Bold",
            fontSize=8.8,
            leading=10.6,
            alignment=TA_JUSTIFY,
            textColor=colors.black,
            spaceBefore=2,
            spaceAfter=5,
        ),
        "keywords": ParagraphStyle(
            "IEEEKeywords",
            fontName="Times-Bold",
            fontSize=8.8,
            leading=10.6,
            alignment=TA_JUSTIFY,
            textColor=colors.black,
            spaceAfter=7,
        ),
        "h1": ParagraphStyle(
            "IEEESec",
            fontName="Times-Roman",
            fontSize=10.0,
            leading=12.0,
            alignment=TA_CENTER,
            textColor=colors.black,
            spaceBefore=9,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "IEEESubsec",
            fontName="Times-Italic",
            fontSize=9.8,
            leading=11.5,
            alignment=TA_LEFT,
            textColor=colors.black,
            spaceBefore=6,
            spaceAfter=2.5,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "IEEEBody",
            fontName="Times-Roman",
            fontSize=9.5,
            leading=11.2,
            alignment=TA_JUSTIFY,
            firstLineIndent=10,
            textColor=colors.black,
            spaceAfter=3.5,
        ),
        "body_noindent": ParagraphStyle(
            "IEEEBodyNoIndent",
            fontName="Times-Roman",
            fontSize=9.5,
            leading=11.2,
            alignment=TA_JUSTIFY,
            firstLineIndent=0,
            textColor=colors.black,
            spaceAfter=3.5,
        ),
        "bullet": ParagraphStyle(
            "IEEEBullet",
            fontName="Times-Roman",
            fontSize=9.2,
            leading=10.8,
            alignment=TA_JUSTIFY,
            leftIndent=10,
            firstLineIndent=-8,
            textColor=colors.black,
            spaceAfter=2.5,
        ),
        "table_caption": ParagraphStyle(
            "IEEETableCap",
            fontName="Times-Roman",
            fontSize=8.2,
            leading=10.0,
            alignment=TA_CENTER,
            textColor=colors.black,
            spaceBefore=5,
            spaceAfter=2.5,
            keepWithNext=True,
        ),
        "fig_caption": ParagraphStyle(
            "IEEEFigCap",
            fontName="Times-Roman",
            fontSize=8.2,
            leading=9.8,
            alignment=TA_CENTER,
            textColor=colors.black,
            spaceBefore=3,
            spaceAfter=6,
        ),
        "eq": ParagraphStyle(
            "IEEEEq",
            fontName="Times-Italic",
            fontSize=9.5,
            leading=11.2,
            alignment=TA_CENTER,
            textColor=colors.black,
        ),
        "eq_num": ParagraphStyle(
            "IEEEEqNum",
            fontName="Times-Roman",
            fontSize=9.2,
            leading=11.2,
            alignment=TA_RIGHT,
            textColor=colors.black,
        ),
        "tbl_hdr": ParagraphStyle(
            "IEEETblHdr",
            fontName="Times-Bold",
            fontSize=7.4,
            leading=8.8,
            alignment=TA_CENTER,
            textColor=colors.black,
        ),
        "tbl_cell": ParagraphStyle(
            "IEEETblCell",
            fontName="Times-Roman",
            fontSize=7.3,
            leading=8.6,
            alignment=TA_CENTER,
            textColor=colors.black,
        ),
        "tbl_cell_l": ParagraphStyle(
            "IEEETblCellL",
            fontName="Times-Roman",
            fontSize=7.3,
            leading=8.6,
            alignment=TA_LEFT,
            textColor=colors.black,
        ),
        "ref": ParagraphStyle(
            "IEEERef",
            fontName="Times-Roman",
            fontSize=8.0,
            leading=9.6,
            alignment=TA_JUSTIFY,
            leftIndent=14,
            firstLineIndent=-14,
            textColor=colors.black,
            spaceAfter=2.2,
        ),
    }

    fonts = {"Times-Roman": ("PaperTimes", "times.ttf"),
             "Times-Bold": ("PaperTimesBold", "timesbd.ttf"),
             "Times-Italic": ("PaperTimesItalic", "timesi.ttf"),
             "Times-BoldItalic": ("PaperTimesBoldItalic", "timesbi.ttf")}
    font_dir = next((Path(folder) for folder in TTFSearchPath
                     if all((Path(folder) / filename).is_file() for _, filename in fonts.values())), None)
    if font_dir:
        for name, filename in fonts.values():
            pdfmetrics.registerFont(TTFont(name, str(font_dir / filename)))
        pdfmetrics.registerFontFamily("PaperTimes", normal="PaperTimes", bold="PaperTimesBold",
                                      italic="PaperTimesItalic", boldItalic="PaperTimesBoldItalic")
        for style in styles.values():
            style.fontName = fonts[style.fontName][0]
    return styles


def _eq(formula_html: str, num: str, styles) -> Table:
    """Create a centered IEEE equation row with right-aligned numbering."""
    t = Table(
        [[Paragraph(formula_html, styles["eq"]), Paragraph(f"({num})", styles["eq_num"])]],
        colWidths=[COL_W - 28, 28],
    )
    t.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return t


DL_PARAMS = {"mlp": "4,033", "residualmlp": "18,625", "cnn1d": "15,345", "tabtransformer": "84,993", "autoencoder": "2,599"}


def _dl_metrics(key: str) -> dict:
    """Saved Approach 2 metrics for one architecture (Approch-2-DL/results/<key>_metrics.json)."""
    path = PAPER_DIR.parents[1] / "Approch-2-DL" / "results" / f"{key}_metrics.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _dl_epoch(key: str) -> str:
    return str(_dl_metrics(key).get("best_epoch", "-"))


def _decision_provider_paragraph() -> str:
    """Describe the two typed decision routes and the local review policy."""
    return ('The OpenRouter Decisions API [22] receives aggregate model scores and screening counts. Respan Span-01 '
            'Lite or Parallel Decisions Fast returns a typed probability for a fixed review question. Automatic mode '
            'tries Respan before Parallel, and a named selection stays with that model. Local rules retain their '
            'referral when the cloud is unavailable. A screening answer above the study threshold can add manual '
            'review. The audit records the actual model, HTTP status and elapsed time for each attempt.')


def _recorded_table(caption, headers, rows, col_widths):
    """Resolve numeric tables from their measured artifacts, preserving provenance."""
    root = PAPER_DIR.parents[1]
    def load(path):
        return json.loads(path.read_text(encoding="utf-8"))
    ml = load(EVAL_DIR / "model_results.json")
    cv = load(EVAL_DIR / "cross_validation_results.json")
    shared = list(csv.DictReader((root / "submission/results/metrics.csv").open(encoding="utf-8")))
    def get(s, n):
        return next(r for r in shared if r['scenario']==s and r['model']==n and r['split']=='test' and r['policy']=='validation_f1')
    f = lambda x: f"{float(x):.4f}"
    if caption.startswith("TABLE III."):
        caption = "TABLE III. APPROACH 1 SAVED TEST METRICS AT DEFAULT 0.5 THRESHOLD"
        labels = {'LogisticRegression': 'Logistic reg.', 'GradientBoosting': 'Grad. boost', 'RandomForest': 'Random forest'}
        rows = [[labels.get(r['Model'], r['Model']), *[f(r[k]) for k in ['Val_F1','Test_Accuracy','Test_Precision','Test_Recall','Test_F1','Test_ROC_AUC','Test_PR_AUC']]] for r in ml]
    elif caption.startswith("TABLE IV."):
        caption = "TABLE IV. FIVE-FOLD SUMMARY (FOLD-LOCAL PREPROCESSING, FIXED THRESHOLD)"
        rows = [[n, *[f(v[k+'_mean'])+' +/- '+f(v[k+'_std']) for k in ['f1','pr_auc','roc_auc']]] for n,v in cv.items() if n!='DenseMLP']
    elif caption.startswith("TABLE V."):
        # Read every Approach 2 row from Approch-2-DL/results so the table cannot
        # drift from the checkpoints after retraining.
        labels = {"mlp": "MLP Baseline", "residualmlp": "ResidualMLP", "cnn1d": "1D-CNN",
                  "tabtransformer": "TabTransformer", "autoencoder": "Autoencoder (Recon)"}
        rows = []
        for key, label in labels.items():
            data = _dl_metrics(key)
            test = data["metrics"]["test"]
            cm = test.get("confusion_matrix") or [[0, 0], [0, 0]]
            epoch = (f"MSE {float(test.get('threshold', 0)):.2f}" if key == "autoencoder"
                     else str(data.get("best_epoch", "-")))
            rows.append([label, DL_PARAMS[key], epoch, f(test["precision"]), f(test["recall"]), f(test["f1"]),
                         f"[{cm[0][0]}, {cm[0][1]} / {cm[1][0]}, {cm[1][1]}]"])
    elif caption.startswith("TABLE VII."):
        caption = "TABLE VII. SHARED RETROSPECTIVE BASELINE TEST AT VALIDATION F1 THRESHOLDS"
        headers = ['Model','Family','F1','ROC AUC','AP','Policy']
        rows = [[n, 'ML' if i<5 else 'DL', *[f(get('baseline',n)[k]) for k in ['f1','roc_auc','ap']], 'Val F1'] for i,n in enumerate(['LogisticRegression','RandomForest','XGBoost','SVM','GradientBoosting','MLP','ResidualMLP','CNN1D'])]
    elif caption.startswith("TABLE IX."):
        caption = "TABLE IX. SHARED RETROSPECTIVE INTAKE TEST AT VALIDATION F1 THRESHOLDS"
        rows = [[n,'ML' if i<5 else 'DL',*[f(get('intake',n)[k]) for k in ['accuracy','f1','roc_auc','ap']]] for i,n in enumerate(['LogisticRegression','RandomForest','XGBoost','SVM','GradientBoosting','MLP','ResidualMLP','CNN1D'])]
    elif caption.startswith("TABLE X."):
        rows = [[n,*[f(get(s,n)['f1'])+' / '+f(get(s,n)['ap']) for s in ['baseline','intake','no_amount','temporal']]] for n in ['XGBoost','RandomForest','GradientBoosting','CNN1D','ResidualMLP','MLP']]
    elif caption.startswith("TABLE VIII."):
        current = EVAL_DIR / 'cross_paradigm_validation.json'
        if current.exists():
            cohort = load(current).get('cohorts',{}).get('balanced_100',{})
            values = cohort.get('metrics',[])
            if values:
                caption = "TABLE VIII. CURRENT BALANCED 100-CASE EXECUTION SAMPLE (DEMONSTRATION ONLY)"
                headers = ['Model','N','Precision','Recall','F1']
                rows = [[r['model'],str(r['n']),f(r['precision']),f(r['recall']),f(r['f1'])] for r in values if r['model'] in ['XGBoost','CNN1D','AgentK','DecisionRules']]
                if not rows: rows = [[r['model'],str(r['n']),f(r['precision']),f(r['recall']),f(r['f1'])] for r in values[:4]]
                col_widths=[83,25,48,48,47]
        else:
            caption = "TABLE VIII. ARCHIVED ILLUSTRATIVE SYNTHETIC-METADATA EXAMPLES"
            rows = [[r[0],r[1],r[2],r[3],'Archived'] for r in rows]
    elif caption.startswith('TABLE XI.'):
        caption = 'TABLE XI. ARCHIVED DEMONSTRATION TRIAGE COUNTS (NO SAVINGS ESTIMATE)'
    elif caption.startswith('TABLE XIII.'):
        caption = 'TABLE XIII. LOCAL DEMONSTRATION ARCHITECTURE'
    return caption, headers, rows, col_widths


def _ieee_table(caption: str, headers: List[str], rows: List[List[str]], col_widths: List[float], styles) -> KeepTogether:
    """Render an authentic IEEE horizontal-rule table cleanly kept with its caption."""
    caption, headers, rows, col_widths = _recorded_table(caption, headers, rows, col_widths)
    data = [[Paragraph(h, styles["tbl_hdr"]) for h in headers]]
    for row in rows:
        data.append([Paragraph(str(val), styles["tbl_cell_l"] if c == 0 else styles["tbl_cell"]) for c, val in enumerate(row)])

    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, 0), (-1, 0), 0.9, colors.black),
                ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.black),
                ("LINEBELOW", (0, -1), (-1, -1), 0.9, colors.black),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F5F6F8")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 1.6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 1.6),
            ]
        )
    )
    return KeepTogether([Paragraph(caption, styles["table_caption"]), tbl, Spacer(1, 5)])


def _find_fig(name: str) -> Optional[Path]:
    """Locate figure asset in paper/figures or evaluation directories."""
    for base in (FIGURES_DIR, EVAL_DIR, DL_EVAL_DIR):
        p = base / name
        if p.exists():
            return p
    return None


def _ieee_figure(filename: str, caption: str, max_w: float, max_h: float, styles) -> List:
    """Embed a crisp aspect-preserving figure with caption strictly below the plot."""
    p = _find_fig(filename)
    if not p:
        return []
    with PILImage.open(p) as im:
        iw, ih = im.size
    scale = min(max_w / iw, max_h / ih)
    w, h = iw * scale, ih * scale
    img = Image(str(p), width=w, height=h)
    img.hAlign = "CENTER"
    return [KeepTogether([Spacer(1, 3), img, Paragraph(caption, styles["fig_caption"])])]


def _publish_sources(story):
    """Keep editable LaTeX synchronized without writing baseline documentation."""
    tex = [r'\documentclass[conference]{IEEEtran}', r'\usepackage{graphicx,booktabs,url}',
           r'\begin{document}', r'\title{Healthcare Claims Fraud Detection Across Four Approaches}',
           r'\author{\IEEEauthorblockN{J. Ganesh, B. Varshith, M. Jagadeshwar}\IEEEauthorblockA{IIIT Dharwad, India\\Faculty adviser: Prof. Ramesh Athe}}', r'\maketitle']
    def escape(text):
        for a,b in [('&',r'\&'),('%',r'\%'),('_',r'\_'),('#',r'\#'),('$',r'\$')]: text=text.replace(a,b)
        return text
    def visit(flow):
        if isinstance(flow, Paragraph):
            text=flow.getPlainText()
            if not text: return
            heading=flow.style.name in ['IEEESec','IEEESubsec']
            tex.append((r'\section*{'+escape(text)+'}' if heading else escape(text))+'\n')
        elif isinstance(flow, Table):
            cells=[]
            for row in flow._cellvalues:
                cells.append([' '.join(x.getPlainText() if isinstance(x,Paragraph) else str(x) for x in v) if isinstance(v,(list,tuple)) else v.getPlainText() if isinstance(v,Paragraph) else str(v) for v in row])
            if cells:
                tex.extend([r'\begin{table}[ht]\centering\scriptsize',r'\begin{tabular}{'+'l'*len(cells[0])+'}',r'\toprule',*[' & '.join(escape(v) for v in r)+r'\\' for r in cells],r'\bottomrule\end{tabular}\end{table}'])
        elif isinstance(flow, KeepTogether):
            for child in flow._content: visit(child)
        elif isinstance(flow, Image):
            name=Path(flow.filename).name
            tex.extend([r'\begin{figure}[ht]\centering',r'\includegraphics[width=\columnwidth]{figures/'+name+'}',r'\end{figure}'])
    for flow in story[4:]:
        visit(flow)
    tex.append(r'\end{document}')
    (PAPER_DIR/'ieee_paper.tex').write_text('\n'.join(tex),encoding='utf-8')


def _append_pilot_evidence(story, styles):
    """Summarize reproducible measurements from the saved validation reports."""
    def load(name):
        return json.loads((EVAL_DIR / name).read_text(encoding='utf-8'))

    live = load('live_system_validation.json')
    holdout = load('workbook_replay.json')
    stress = load('concurrency_stress_test_results.json')
    rows = {m['model']: m for m in holdout['metrics']}
    checks = {c['name']: c for c in live['checks'] if c['passed']}
    story.append(Paragraph('VIII. ENDPOINT VERIFICATION AND LOCAL PILOT', styles['h1']))

    def paragraph(text):
        story.append(Paragraph(text, styles['body']))

    story.append(Paragraph('A. Evidence and endpoint provenance', styles['h2']))
    paragraph(f"The live suite completed {live['passed']} checks and exercised {len(live['scenario_results'])} "
              'claim scenarios. These included low-cost routine care, high-amount inpatient care, a '
              'billing anomaly, a date boundary and a zero-income case. The verification script records route, '
              'model identifier, elapsed time and whether a cloud model supplied a valid response. An HTTP 200 '
              'from the portal can contain a local fallback, so provider status and decision source are inspected separately.')
    paragraph('The primary FastAPI portal runs ML, DL and Agent K in the same process. The optional React '
              'interface sends ML and DL requests through the Node gateway to the checkpoint service. The '
              'suite also checked the portal scores against direct inference for all eleven checkpoints on '
              'eight held-out cases, one per encounter type and label. The workbook replay used local inference. '
              'The Gemini and OpenRouter probes used demo claims.')
    story.append(_ieee_table('TABLE XIV. EXECUTION PATHS USED FOR VALIDATION',
        ['Path', 'Verified output'], [
            ['Portal :8001', 'Six ML and five DL scores, Agent K tools and decision audit'],
            ['Gateway :3000', 'Model identifier and score agree with direct :8000 prediction'],
            ['Model service :8000', 'Named fitted checkpoint and 29-feature input contract'],
            ['Agentic service :8020', 'Six rule-agent stages and measured route'],
            ['Cloud providers', 'Model name, attempt status and schema result'],
        ], [91, 160], styles))
    paragraph('The endpoint tests verify execution and persistence. The held-out workbook estimates internal '
              'performance. Assessing transfer to another insurer would require independently labelled claims.')

    story.append(Paragraph('B. Agent K synthesis and custom decisions', styles['h2']))
    paragraph('Agent K separates evidence gathering from cloud synthesis. Local tools validate the claim, '
              'run the checkpoint suites, evaluate screening rules, retrieve nearest training cases and '
              'measure model disagreement. A counterfactual re-scores a selected case at the peer-median '
              'amount. The measured tool chain fixes the review route before any cloud narration starts.')
    paragraph('Gemini 3.5 Flash-Lite [21] receives the fixed route and counts of votes, triggered rules and '
              'missing evidence. It returns a summary, uncertainties and suggested review actions. If Gemini '
              'fails, Groq can narrate the same investigation. Local review checks remain available when both '
              'providers fail. The cloud probes send aggregate evidence.')
    agent_probe = checks.get('Agent K Gemini synthesis on three varied claims', {}).get('details') or []
    if agent_probe:
        completed = sum(r['provider'] == 'gemini' and r['source'] == 'live_llm' for r in agent_probe)
        paragraph(f'Gemini supplied schema-valid summaries in {completed} of {len(agent_probe)} live demo '
                  'investigations. The suite checked that every response retained the measured review route '
                  'and included a synthesis log. The archived report records each provider attempt and total '
                  'investigation time. The offline failure-injection suite covers cloud and local fallback.')
    paragraph('Decision Studio compares a quick ML assessment with an investigation that adds DL, cluster-free '
              'intake and Agent K signals. Reviewers can ask about screening, model disagreement or missing '
              'evidence. The portal can attach the result to the same saved claim after verifying ownership '
              'and matching intake values.')
    providers = []
    for provider in ('Respan', 'Parallel', 'Automatic'):
        detail = checks.get(f'Live custom decision call: {provider}', {}).get('details')
        if detail:
            attempts = ', '.join(f"{a['requested_model'].split('/')[0]} {a.get('http_status', a['status'])}"
                                 for a in detail['attempts'])
            source = detail['model_used'].split('/')[0].capitalize() if detail['decision_source'] == 'live_decisions' else 'Local rules'
            providers.append([provider, attempts, source])
    if providers:
        story.append(_ieee_table('TABLE XV. LIVE OPENROUTER DECISIONS PROBES',
            ['Requested', 'Model and HTTP status', 'Answer source'], providers, [57, 119, 75], styles))

    story.append(Paragraph('C. Review workload and workstation capacity', styles['h2']))
    names = ['XGBoost', 'TabTransformer', 'Agent K score', 'Agent K route', 'Local Decision rules',
             'Combined handoff', 'Autoencoder']
    routing = holdout['agent_routing']
    handoff = holdout['review_handoff']
    def metric_row(name):
        if name in ('Agent K route', 'Combined handoff'):
            (_, fp), (fn, tp) = (routing if name == 'Agent K route' else handoff)['referral_matrix']
        else:
            item = rows[{'Agent K score': 'AgentK', 'Local Decision rules': 'DecisionRules'}.get(name, name)]
            (_, fp), (fn, tp) = item['confusion_matrix']
        return [name, str(tp), str(fp), str(fn), f"{2 * tp / (2 * tp + fp + fn):.3f}"]

    story.append(_ieee_table('TABLE XVI. ERRORS ON 675 HELD-OUT WORKBOOK CLAIMS',
        ['Model or policy', 'TP', 'FP', 'FN', 'F1'], [metric_row(n) for n in names], [111, 35, 35, 35, 35], styles))
    overlap = handoff['referral_overlap']
    paragraph(f"Among {holdout['split']['holdout']} cases, {overlap['both']} were referred by both routes, "
              f"{overlap['agent_only']} by Agent K alone and {overlap['decision_only']} by local Decision rules alone. "
              f"The handoff referred all {holdout['split']['holdout_fraud_labels']} fraud labels and added "
              f"{overlap['agent_only']} legitimate referrals over the local rules alone. This is an internal workload "
              "estimate at the saved thresholds. The cloud probes measure response validity and service availability.")
    paragraph(f"The warmed local pipeline reached a median of {holdout['runtime_ms']['p50']:.0f} ms and a "
              f"95th percentile of {holdout['runtime_ms']['p95']:.0f} ms on the held-out run. In a separate "
              f"HTTP load test, {stress['successful_requests']} of {stress['total_requests']} requests completed "
              f"with {stress['concurrency_level']} simultaneous workers. The measured request p95 was "
              f"{stress['latency_ms']['p95']/1000:.2f} s. This run included request scheduling, inference and "
              'database writes. Cloud request latency is reported separately.')

    story.append(Paragraph('D. Local pilot procedure and reproducibility', styles['h2']))
    paragraph('The Gemini Model Lab lists the checkpoint names and the handoff. The follow-up records the '
              'evidence scope and provider attempts against the saved claim. The Submission Library serves '
              'the paper, slides and verification notes inside the portal.')
    paragraph('A company pilot would first use independently labelled historical claims and an agreed review '
              'protocol. Useful measures include fraud recall, review volume per thousand claims, yield per '
              'investigator hour and error rates by subgroup. Company data handling, access boundaries, '
              'backup recovery and provider selection should be agreed before collecting records. The '
              'submission includes demo inputs, measured JSON reports and a local launcher.')

    story.append(Paragraph('E. Scenario-level disagreement and failure handling', styles['h2']))
    by_scenario = {row['scenario']: row for row in live['scenario_results']}
    scenario_names = {
        'routine_pediatric_visit': 'Routine pediatric',
        'inpatient_cardiology_low_income': 'High-amount inpatient',
        'adult_billed_as_pediatrics': 'Adult with pediatric specialty',
        'emergency_split_billing': 'Emergency billing example',
        'zero_amount_zero_income_edge': 'Zero amount and income',
    }
    route_names = {'ROUTINE_REVIEW': 'Routine', 'MANUAL_REVIEW': 'Manual', 'ESCALATE_TO_SIU': 'SIU',
                   'APPROVED': 'Routine', 'FLAGGED_FOR_INVESTIGATION': 'Manual', 'ESCALATED_TO_SIU': 'SIU'}
    scenario_rows = []
    for key, name in scenario_names.items():
        result = by_scenario[key]
        scenario_rows.append([name, f"{result['agent_k_pct']:.1f}%", route_names[result['agent_route']],
                              route_names.get(result['decision'], result['decision'])])
    story.append(_ieee_table('TABLE XVII. SELECTED DEMO SCENARIO OUTCOMES',
        ['Scenario', 'Agent K score', 'Agent K route', 'Local policy'], scenario_rows, [111, 46, 47, 47], styles))
    paragraph('The adult pediatric example illustrates a disagreement. The Agent K evidence review routed it '
              'to manual review, while the local policy returned its routine recommendation. The emergency '
              'billing example produced the reverse pattern. The handoff preserves both referrals and shows '
              'the underlying routes. The adult pediatric example prompts the reviewer to verify the age '
              'and provider specialty against the encounter record.')
    paragraph('The load and failure tests distinguish three failure points. Input validation rejects an invalid '
              'request before scoring. A failed optional tool produces a degraded stage and a manual-review '
              'route when supervised evidence is insufficient. A failed cloud call leaves a structured '
              'local result. Agent K and Decision provider attempts are logged separately.')
    combined = handoff['routes']
    fraud_routes = handoff['fraud_labels_by_route']
    paragraph(f"The handoff placed {combined['MANUAL_REVIEW']} claims in manual review and "
              f"{combined['ESCALATE_TO_SIU']} in the SIU queue. The corresponding workbook fraud counts "
              f"were {fraud_routes['MANUAL_REVIEW']} and {fraud_routes['ESCALATE_TO_SIU']}. "
              "Manual and SIU queues require different amounts of investigation time, so aggregate "
              "referral counts alone cannot estimate staff demand.")
    paragraph("A follow-up study could time both queues using blinded reviewers. A paired comparison "
              "would record each reviewer's referral and resolution time with and without the handoff. "
              "Sampling routine claims from the same period would support a separate estimate of missed fraud.")


def build_archived_paper_pdf(output: Optional[Path] = None) -> str:
    """Compile the 10-page two-column IEEE-style student research paper PDF."""
    styles = _build_styles()
    out_pdf = output or PAPER_DIR / "IEEE_RESEARCH_PAPER.pdf"
    title = Paragraph(
        "Healthcare Insurance Claim Fraud Detection Across Four Approaches",
        styles["title"],
    )

    def author(name, role):
        return [
            Paragraph(name, styles["author_name"]),
            Paragraph(f"{role}<br/>Department of Data Science &amp; AI<br/>IIIT Dharwad, India", styles["author_affil"]),
        ]

    authors = Table([
        [author("J. Ganesh", "23BDS024"), author("B. Varshith", "23BDS011"),
         author("M. Jagadeshwar", "23BDS033")],
        ["", author("Prof. Ramesh Athe", "Faculty Adviser"), ""],
    ], colWidths=[CONTENT_W / 3] * 3)
    authors.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    header_h = title.wrap(CONTENT_W, PAGE_H)[1] + title.getSpaceAfter() + authors.wrap(CONTENT_W, PAGE_H)[1] + 9
    first_col_h = PAGE_H - MARGIN_TOP - MARGIN_BOT - header_h - 6.0
    col_y = MARGIN_BOT

    first_frames = [
        Frame(MARGIN_X, PAGE_H - MARGIN_TOP - header_h, CONTENT_W, header_h, id="p1_header", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0),
        Frame(MARGIN_X, col_y, COL_W, first_col_h, id="p1_left", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0),
        Frame(MARGIN_X + COL_W + GUTTER, col_y, COL_W, first_col_h, id="p1_right", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0),
    ]
    two_col_h = PAGE_H - MARGIN_TOP - MARGIN_BOT
    body_frames = [
        Frame(MARGIN_X, MARGIN_BOT, COL_W, two_col_h, id="col_left", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0),
        Frame(MARGIN_X + COL_W + GUTTER, MARGIN_BOT, COL_W, two_col_h, id="col_right", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0),
    ]

    doc = BaseDocTemplate(
        str(out_pdf),
        pagesize=letter,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=MARGIN_TOP,
        bottomMargin=MARGIN_BOT,
        title="Healthcare Insurance Claim Fraud Detection Across Four Approaches",
        author="J. Ganesh, B. Varshith, M. Jagadeshwar, Prof. Ramesh Athe",
    )
    doc.addPageTemplates(
        [
            PageTemplate(id="FirstPage", frames=first_frames, onPage=_draw_page_chrome),
            PageTemplate(id="TwoCol", frames=body_frames, onPage=_draw_page_chrome),
        ]
    )

    story = [title, authors, NextPageTemplate("TwoCol"), FrameBreak()]

    # Inline bold-italic Abstract & Index Terms (reference-inspired typography)
    story.append(
        Paragraph(
            '<i><b>Abstract - </b></i>This student project connects classical ML, tabular DL, an auditable agentic workflow and decision support in one local interface. The supplied workbook contains 4,500 claims, including 270 fraud labels. Retrospective experiments compare shared baseline, intake, no-amount and chronological regimes. Strong tree scores coexist with a poor Autoencoder result (F1 0.0299), demonstrating the difference between supervised classification and reconstruction anomalies. A separate balanced 100-case execution cohort exercises saved models, synthetic bills, audit persistence and offline failover. It is an internal demonstration sample that may overlap training data, not independent clinical validation. Provider telemetry distinguishes live calls from deterministic responses. We report uncertainty in dataset origin, Cluster construction, calibration and external validity. The work is an educational benchmark and reproducible software demonstration, not an autonomous insurer adjudication system.',
            styles["abstract"],
        )
    )
    story.append(
        Paragraph(
            "<i><b>Index Terms—</b></i>Healthcare Fraud Detection, Class Imbalance, XGBoost, Tabular Deep Learning, Agentic AI, Explainable AI, Large Language Models, Special Investigations Unit.",
            styles["keywords"],
        )
    )

    # ------------------------------------------------------------------
    # I. INTRODUCTION
    # ------------------------------------------------------------------
    story.append(Paragraph("I. INTRODUCTION", styles["h1"]))
    story.append(
        Paragraph(
            "Healthcare insurance fraud drains substantial resources from public and private payers worldwide through deceptive provider and subscriber practices, including phantom procedures, unbundled billing, diagnostic upcoding, and demographic anomalies. Manual post-payment auditing suffers from prohibitive adjudication delays: claims are frequently reimbursed months before retrospective reviews commence, while Special Investigations Unit (SIU) analysts experience severe triage fatigue from excessive false-positive queues.",
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            'The prototype ranks incoming claim vectors for human review. False negatives can miss fraud labels and false positives can create review work. No operational error costs are measured here. Four engineering questions guide the local demonstration: imbalance, leakage risk, uncertain cohort tags and inspectable outputs.',
            styles["body"],
        )
    )
    story.append(Paragraph("&bull; <b>Severe Class Imbalance:</b> Only 270 of 4,500 claims (6.0%) carry fraud labels; optimizing raw accuracy yields trivial majority predictors with zero fraud recall [1].", styles["bullet"]))
    story.append(Paragraph("&bull; <b>Post-Adjudication Target Leakage:</b> Attributes such as ClaimStatus (Approved, Denied, Pending) originate after human review and induce illusory test metrics that collapse at intake [2].", styles["bullet"]))
    story.append(Paragraph("&bull; <b>Intake Cluster Ablation &amp; Concept Drift:</b> Pre-computed cohort cluster assignments concentrate high-risk cohorts and must be ablated (28-feature contract) alongside chronological temporal validation to examine internal feature and date sensitivity.", styles["bullet"]))
    story.append(Paragraph("&bull; <b>Regulatory Explainability:</b> The student interface exposes input checks, score meaning, explanation method and provider provenance for human review. No legal compliance claim is made.", styles["bullet"]))

    story.append(
        Paragraph(
            'We implement an integrated student prototype with a shared claim schema, model inference, explanation displays and SQLite audit persistence. Four workspaces connect classical ML, five PyTorch architectures, bounded tool orchestration and decision-support narration. The running interpreter and provider status are recorded by current execution tests; historical experiments retain their original runtime manifests. A successful local demonstration does not establish production or clinical readiness.',
            styles["body"],
        )
    )
    story.extend(
        _ieee_figure(
            "system_architecture.png",
            "Fig. 1. End-to-end four-approach healthcare fraud intelligence architecture integrating Classical ML (Tier 1), PyTorch DL, Autonomous Agentic AI, multi-provider LLM Decision Intelligence (Tier 2), and SQLite audit persistence.",
            COL_W - 4,
            165,
            styles,
        )
    )

    # ------------------------------------------------------------------
    # II. RELATED WORK & COMPARATIVE POSITIONING
    # ------------------------------------------------------------------
    story.append(Paragraph("II. RELATED WORK", styles["h1"]))
    story.append(
        Paragraph(
            'Tree ensembles and neural methods offer different tabular inductive biases. The broad experiments of Grinsztajn et al. [6] motivate comparing both, without establishing which will generalize to this workbook. Precision-recall analysis is useful under class imbalance [4], but all discrimination metrics require context about prevalence, partitions and threshold policy.',
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            "In structured tabular deep learning, Gorishniy et al. [5] and Grinsztajn et al. [6] observed that vanilla MLPs struggle on irregular decision boundaries unless equipped with architectural inductive biases—such as identity residual skip connections, localized 1D convolutions, focal or class-weighted loss objectives [18], or transformer attention across projected feature tokens [14]. However, quantitative comparisons across unclustered intake contracts and chronological drift splits remain under-explored in healthcare billing literature.",
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            'SHAP [7] supplies a formal attribution framework, while ReAct [17] motivates combining tools and language models. This prototype uses bounded tool orchestration. A directional contribution chart must not be represented as exact SHAP, and generated explanations do not independently validate billing necessity.',
            styles["body"],
        )
    )

    # ------------------------------------------------------------------
    # III. DATASET ARCHITECTURE & FEATURE ENGINEERING
    # ------------------------------------------------------------------
    story.append(Paragraph("III. DATASET ARCHITECTURE &amp; LEAKAGE CONTROL", styles["h1"]))
    story.append(Paragraph("A. Cohort Composition and Clinical Economics", styles["h2"]))
    story.append(
        Paragraph(
            'The supplied workbook contains 4,500 rows: 4,230 Legitimate labels and 270 Fraud labels, spanning July 2022 to July 2024. Source origin, label collection procedure, currency and clinical adjudication criteria are undocumented. A SHA-256 hash establishes file identity, not authenticity or clinical validity. We therefore refer to workbook labels and dataset units rather than verified fraud or real insurance payouts.',
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            "Exploratory economic profiling reveals stark behavioral separation across payer segments: fraudulent claims cluster predominantly beneath a lower annual subscriber income bracket (mean $36,418.96, maximum $52,769.09) while invoicing substantially elevated billing amounts (mean $8,733.57 vs $4,776.80 for legitimate claims). Consequently, fraudulent submissions average 24.0% of stated patient annual income compared to only 5.5% among legitimate encounters.",
            styles["body"],
        )
    )
    story.extend(
        _ieee_figure(
            "billing_amount_distribution.png",
            "Fig. 2. Empirical claim billing amount distributions stratified by target class (N = 4,500), revealing pronounced upper-tail inflation across fraudulent submissions.",
            COL_W - 4,
            162,
            styles,
        )
    )

    story.append(Paragraph("B. Strict Leakage Guard and Four-Regime Feature Contracts", styles["h2"]))
    story.append(
        Paragraph(
            "We enforce a strict intake preprocessing contract isolating attributes genuinely observable prior to claim adjudication (Table I). Post-decision ClaimStatus and high-cardinality transactional identifiers (ClaimID, PatientID, ProviderID, DiagnosisCode, ProcedureCode, ProviderLocation) are dropped prior to feature encoding. ClaimDate is decomposed into ClaimYear, ClaimMonth, and ClaimDayOfWeek. Continuous predictors (7 baseline numerics) are standardized exclusively using training-split moments:",
            styles["body"],
        )
    )
    story.append(_eq("<i>z<sub>ij</sub></i> = (<i>x<sub>ij</sub></i> &minus; &mu;<sub><i>j</i></sub>) / &sigma;<sub><i>j</i></sub>", "1", styles))
    story.append(
        Paragraph(
            "where mean &mu;<sub><i>j</i></sub> and standard deviation &sigma;<sub><i>j</i></sub> are fitted strictly on <i>D</i><sub>train</sub> to eliminate cross-split statistical leakage. Combined with 22 one-hot binary indicators spanning six categorical predictors, the frozen tensor defines four evaluation regimes: Baseline (<i>D</i> = 29), Cluster-Ablated Intake (<i>D</i> = 28), Amount-Blinded Stress (<i>D</i> = 27), and Chronological Temporal Holdout (<i>D</i> = 28).",
            styles["body_noindent"],
        )
    )
    story.append(
        _ieee_table(
            "TABLE I. INTAKE FEATURE CONTRACT & LEAKAGE-EXCLUSION SPECIFICATION",
            ["Feature Group", "Attributes Included / Dropped", "Dims", "Regime Role"],
            [
                ["Leakage / IDs Dropped", "ClaimStatus, ClaimID, PatientID, ProviderID, DiagnosisCode, ProcedureCode, ProviderLocation", "0", "Excluded in all splits"],
                ["Numeric Intake Core", "ClaimAmount, PatientAge, PatientIncome, Year/Month/DoW", "6", "All 4 regimes (z-norm)"],
                ["Cohort Cluster Tag", "Cluster (empirical billing segment)", "1", "Baseline (29) only"],
                ["One-Hot Categoricals", "Gender, Marital, Employment, Specialty, ClaimType, SubMethod", "22", "Clinical context"],
                ["<b>Evaluation Contracts</b>", "Baseline (29), Intake (28), No-Amount (27), Temporal (28)", "27–29", "Frozen preprocessor"],
            ],
            [62, 108, 22, 59],
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "income_vs_claim_amount_scatter.png",
            "Fig. 3. Bivariate frontier plotting PatientIncome against ClaimAmount across all 4,500 empirical claims, highlighting the disproportionate income-to-billing zone.",
            COL_W - 4,
            162,
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "cluster_fraud_distribution.png",
            "Fig. 4. Empirical Cohort Cluster fraud prevalence (Cluster 1: 24.27% incidence), directly motivating the 28-feature Cluster-ablated intake regime.",
            COL_W - 4,
            155,
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "correlation_matrix_heatmap.png",
            "Fig. 5. Pairwise Pearson correlation matrix across continuous, temporal, and cohort predictors prior to categorical one-hot expansion.",
            COL_W - 4,
            160,
            styles,
        )
    )

    # ------------------------------------------------------------------
    # IV. APPROACHES 1 & 2: ML AND DEEP LEARNING FORMULATIONS
    # ------------------------------------------------------------------
    story.append(Paragraph("IV. APPROACH 1 &amp; APPROACH 2 MODELING", styles["h1"]))
    story.append(Paragraph("A. Approach 1: Rewritten Classical ML Suite", styles["h2"]))
    story.append(
        Paragraph(
            'Approach 1 serves five classical learners plus a separate scikit-learn DenseMLP reference. The stored random split contains 3,150 training, 675 validation and 675 test rows. Table III reads its saved default-threshold results. The shared four-regime experiment is reported separately at validation-selected thresholds. Historical test reuse makes these retrospective internal results.',
            styles["body"],
        )
    )
    story.append(Paragraph("1) <i>Cost-Sensitive Logistic Regression:</i> Minimizes L<sub>2</sub>-regularized weighted binary cross-entropy applying minority class penalty <i>w</i><sub>1</sub>/<i>w</i><sub>0</sub> &approx; 15.67 (C = 1.0).", styles["bullet"]))
    story.append(Paragraph("2) <i>Balanced Random Forest:</i> Aggregates <i>B</i> = 300 bootstrap Gini trees (max_depth = 12) optimizing variance reduction under class-balanced sample weights [9].", styles["bullet"]))
    story.append(Paragraph("3) <i>Regularized XGBoost:</i> Optimizes a second-order regularized objective via Taylor expansion over <i>K</i> = 200 additive trees (max_depth = 5, scale_pos_weight = 15.67) [10]:", styles["bullet"]))
    story.append(_eq("L<sup>(<i>t</i>)</sup> &approx; &Sigma;<sub><i>i</i></sub> [<i>g<sub>i</sub> f<sub>t</sub></i>(<i>x<sub>i</sub></i>) + <sup>1</sup>/<sub>2</sub> <i>h<sub>i</sub> f<sub>t</sub></i>(<i>x<sub>i</sub></i>)<sup>2</sup>] + &Omega;(<i>f<sub>t</sub></i>)", "2", styles))
    story.append(Paragraph("4) <i>SVM (RBF Kernel Score):</i> Projects intake features into infinite-dimensional RBF space (C = 1.0) [12] with a bounded sigmoid score; fitted calibration is not assumed [13].", styles["bullet"]))
    story.append(Paragraph("5) <i>Histogram Gradient Boosting:</i> Discretizes continuous attributes into 255 histogram buckets (max_depth = 6) for fast split evaluation [11], paired with gradient-boosted ensembles in 4-regime stress testing.", styles["bullet"]))

    story.append(
        _ieee_table(
            "TABLE II. CLASSICAL ML & PYTORCH HYPERPARAMETER REGISTRY",
            ["Model Family", "Key Optimization &amp; Structural Hyperparameters", "Imbalance Handling"],
            [
                ["Logistic Reg. / SVM", "C = 1.0, L<sub>2</sub> / RBF Kernel, sigmoid score, not assumed calibrated", "Balanced weights"],
                ["Random Forest", "n_estimators = 300, max_depth = 12, Gini split", "Balanced subsampling"],
                ["XGBoost / HistGB", "XGB: K = 200, depth = 5; HistGB: max_depth = 6", "scale_pos_weight = 15.67"],
                ["PyTorch (App. 2)", "AdamW (lr = 10<super>-3</super>, wd = 10<super>-4</super>), batch = 128, Dropout 0.20, pat. 15", "BCE pos_weight = 15.67"],
            ],
            [58, 126, 67],
            styles,
        )
    )

    story.append(
        _ieee_table(
            "TABLE III. APPROACH 1 CLASSICAL ML BENCHMARK ON HELD-OUT TEST SPLIT (N = 675, 29 FEATURES)",
            ["Model", "Val F1", "Acc", "Prec", "Rec", "Test F1", "ROC<br/>AUC", "PR<br/>AUC"],
            [
                ["Logistic Reg.", "0.8421", "0.9644", "0.6250", "<b>1.0000</b>", "0.7692", "0.9950", "0.9186"],
                ["Random Forest", "0.9877", "<b>0.9985</b>", "<b>1.0000</b>", "0.9750", "0.9873", "<b>1.0000</b>", "<b>0.9994</b>"],
                ["<b>XGBoost</b>", "0.9877", "<b>0.9985</b>", "0.9756", "<b>1.0000</b>", "<b>0.9877</b>", "<b>1.0000</b>", "<b>0.9994</b>"],
                ["SVM (RBF)", "0.8916", "0.9896", "0.9231", "0.9000", "0.9114", "0.9955", "0.9252"],
                ["<b>HistGradBoost</b>", "<b>1.0000</b>", "<b>0.9985</b>", "<b>1.0000</b>", "0.9750", "<b>0.9877</b>", "0.9992", "0.9744"],
                ["DenseMLP (skl)", "0.9070", "0.9867", "0.8974", "0.8750", "0.8916", "0.9959", "0.9517"],
            ],
            [52, 28.5, 28, 28, 28.5, 29, 28.5, 28.5],
            styles,
        )
    )

    story.append(Paragraph(
        'At a fixed threshold, Table III compares how many review referrals each model generates on the '
        'same held-out claims. The higher recall of a model can increase false referrals, so we report '
        'precision alongside recall. Table IV measures split-to-split variation with preprocessing '
        'fitted inside each fold. A validation-tuned threshold is evaluated separately in Section VII.',
        styles['body'],
    ))
    story.append(
        _ieee_table(
            "TABLE IV. STRATIFIED 5-FOLD CROSS-VALIDATION (MEAN &plusmn; STD)",
            ["Model Architecture", "CV F1 Score", "CV PR-AUC", "CV ROC-AUC"],
            [
                ["Logistic Regression", "0.8911 &plusmn; 0.0246", "0.9495 &plusmn; 0.0182", "0.9948 &plusmn; 0.0031"],
                ["Random Forest", "<b>0.9973 &plusmn; 0.0060</b>", "0.9982 &plusmn; 0.0021", "<b>0.9999 &plusmn; 0.0001</b>"],
                ["XGBoost", "<b>0.9973 &plusmn; 0.0060</b>", "0.9959 &plusmn; 0.0048", "<b>0.9999 &plusmn; 0.0001</b>"],
                ["SVM (RBF Kernel)", "0.9126 &plusmn; 0.0124", "0.9535 &plusmn; 0.0152", "0.9942 &plusmn; 0.0042"],
                ["<b>HistGradientBoosting</b>", "<b>0.9973 &plusmn; 0.0060</b>", "<b>0.9986 &plusmn; 0.0018</b>", "<b>0.9999 &plusmn; 0.0001</b>"],
            ],
            [79, 58, 58, 56],
            styles,
        )
    )

    story.append(Paragraph("B. Approach 2: Five PyTorch Deep Learning Architectures", styles["h2"]))
    story.append(
        Paragraph(
            "Approach 2 evaluates five specialized PyTorch neural topologies [15] trained on mini-batches of 128 claims via AdamW optimization (learning rate 1e-3, weight decay 1e-4), ReduceLROnPlateau scheduling, validation PR-AUC early stopping (patience = 15, max 100 epochs), and class-weighted binary cross-entropy with positive class weight <i>w</i><sub>+</sub> = 15.67:",
            styles["body"],
        )
    )
    story.append(_eq("L<sub>BCE</sub>(<i>y</i>, &sigma;(<i>z</i>)) = &minus;[<i>w</i><sub>+</sub> <i>y</i> log &sigma;(<i>z</i>) + (1 &minus; <i>y</i>) log(1 &minus; &sigma;(<i>z</i>))]", "3", styles))
    story.append(Paragraph("&bull; <b>Baseline MLP (4,033 params):</b> Dense feed-forward cascade (29 &rarr; 64 &rarr; 32 &rarr; 1) with BatchNorm1d, SiLU activations, and Dropout (0.20) regularization (best epoch " + _dl_epoch("mlp") + ").", styles["bullet"]))
    story.append(Paragraph("&bull; <b>ResidualMLP (18,625 params):</b> Projects input features to width 64 across two identity skip blocks <i>h</i><sup>(<i>l</i>+1)</sup> = ReLU(<i>h</i><sup>(<i>l</i>)</sup> + <i>F</i>(<i>h</i><sup>(<i>l</i>)</sup>)) mitigating gradient attenuation (best epoch " + _dl_epoch("residualmlp") + ").", styles["bullet"]))
    story.append(Paragraph("&bull; <b>1D-CNN (15,345 params):</b> Reshapes the 29-feature vector as a 1D signal convolved across two kernel-3 layers (channels 1 &rarr; 8 &rarr; 16) followed by flattened 464 &rarr; 32 &rarr; 1 projection (best epoch " + _dl_epoch("cnn1d") + ").", styles["bullet"]))
    story.append(Paragraph("&bull; <b>TabTransformer (84,993 params):</b> Projects each feature via learned embeddings (1 &rarr; 32) through 2 transformer encoder blocks (4 heads, dim_ff = 128) [14] (best epoch " + _dl_epoch("tabtransformer") + ").", styles["bullet"]))
    story.append(Paragraph("&bull; <b>Unsupervised Autoencoder (2,599 params):</b> Symmetric bottleneck (29 &rarr; 32 &rarr; 10 &rarr; 32 &rarr; 29) trained strictly on legitimate claims (<i>Y</i> = 0), flagging elevated reconstruction error above &tau; = 0.1286:", styles["bullet"]))
    story.append(_eq("<i>e</i>(<i>x</i>) = || <i>x</i> &minus; <i>D</i>(<i>E</i>(<i>x</i>)) ||<sub>2</sub><sup>2</sup>", "4", styles))

    story.append(
        _ieee_table(
            "TABLE V. APPROACH 2 PYTORCH ARCHITECTURAL COMPLEXITY &amp; HELD-OUT CONFUSION PROFILES (N = 675)",
            ["PyTorch Model", "Params", "Best Ep.", "Prec", "Rec", "Test F1", "Confusion [TN, FP / FN, TP]"],
            [
                ["MLP Baseline", "4,033", "34", "0.8478", "0.9750", "0.9070", "[628, 7 / 1, 39]"],
                ["ResidualMLP", "18,625", "20", "0.8000", "<b>1.0000</b>", "0.8889", "[625, 10 / 0, 40]"],
                ["<b>1D-CNN</b>", "15,345", "41", "<b>0.8333</b>", "<b>1.0000</b>", "<b>0.9091</b>", "[627, 8 / 0, 40]"],
                ["TabTransformer", "84,993", "34", "0.8163", "<b>1.0000</b>", "0.8989", "[626, 9 / 0, 40]"],
                ["Autoencoder (Recon)", "2,599", "MSE 0.13", "0.0370", "0.0250", "0.0299", "[609, 26 / 39, 1]"],
            ],
            [57, 29, 27, 25, 25, 27, 61],
            styles,
        )
    )
    story.append(Paragraph(
        'Reconstruction error records how unusual the input looks to the Autoencoder. It uses a different '
        'scale from supervised fraud scores and is displayed as an anomaly score in the portal. In Table V '
        'it misses 39 of 40 fraud-labelled claims at the recorded cutoff. Reviewers can inspect the anomaly '
        'score beside the supervised models when they disagree.',
        styles['body'],
    ))
    story.append(Paragraph(
        'The workbook replay checks the reconstructed test features and labels against the saved test '
        'arrays before scoring. The supervised DL mean uses the four classifiers. The reconstruction '
        'score is reported separately.',
        styles['body'],
    ))
    story.extend(
        _ieee_figure(
            "mlp_training_history.png",
            "Fig. 6. Approach 2 PyTorch MLP optimization curves tracking training/validation BCE loss convergence and PR-AUC early-stopping checkpoint selection at Epoch 34.",
            COL_W - 4,
            162,
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "mlp_confusion_matrix.png",
            "Fig. 7. Approach 2 baseline MLP confusion matrix at default 0.50 operating threshold (TN = 628, FP = 7, FN = 1, TP = 39).",
            COL_W - 4,
            156,
            styles,
        )
    )

    # ------------------------------------------------------------------
    # V. APPROACH 3 & 4: AGENTIC AI & DECISION ENGINE
    # ------------------------------------------------------------------
    story.append(Paragraph("V. APPROACHES 3 &amp; 4: AGENTIC AI &amp; DECISION INTELLIGENCE", styles["h1"]))
    story.append(Paragraph("A. Approach 3: Four-Stage Pipeline &amp; Seven-Tool Forensic Orchestrator", styles["h2"]))
    story.append(
        Paragraph(
            'Approach 3 combines a four-stage pipeline and a bounded investigation orchestrator. The trace separates input checks, model scores, rule flags and final narrative. It is an inspectable software workflow, not an independent fraud investigator or a demonstration of regulatory compliance.',
            styles["body"],
        )
    )
    story.append(Paragraph("1) <b>Stage 1 — Ingestion &amp; Economic Profiler Agent:</b> Computes claim-to-income multipliers, triggering elevated warning flags at &ge; 12.5% and extreme anomalies at &ge; 20.0% of subscriber income.", styles["bullet"]))
    story.append(Paragraph("2) <b>Stage 2 — Clinical &amp; Cohort Concordance Agent:</b> Audits patient age-to-specialty plausibility (e.g., Pediatrics billing for ages &ge; 19), upcoding on Routine visits (&ge; $6,500), and split Emergency claims (&lt; $200).", styles["bullet"]))
    story.append(Paragraph("3) <b>Stage 3 — Dual-Paradigm Consensus &amp; KNN Precedent Retrieval:</b> Executes five Classical ML models alongside three PyTorch checkpoints on the 28-feature intake contract and retrieves the <i>K</i> = 5 most similar historical claims from the training-only claim bank via L<sub>2</sub>-normalized cosine similarity:", styles["bullet"]))
    story.append(_eq("sim(<i>x</i><sup>*</sup>, <i>x</i><sup>(<i>k</i>)</sup>) = (<i>z</i>(<i>x</i><sup>*</sup>)<sup>T</sup> <i>z</i>(<i>x</i><sup>(<i>k</i>)</sup>)) / (||<i>z</i>(<i>x</i><sup>*</sup>)||<sub>2</sub> ||<i>z</i>(<i>x</i><sup>(<i>k</i>)</sup>)||<sub>2</sub>)", "5", styles))
    story.append(Paragraph("4) <b>Stage 4 — Evidence-Separated Forensic SIU Disposition:</b> Enforces strict quantitative grounding—synthesizing only tool-emitted probabilities, empirical neighbor fraud rate (<i>f</i><sub>KNN</sub>), and rule counts into APPROVED, FLAGGED_FOR_INVESTIGATION, or ESCALATED_TO_SIU.", styles["bullet"]))

    story.append(
        _ieee_table(
            "TABLE VI. APPROACH 3 SEVEN-TOOL INVESTIGATION ORCHESTRATOR CONTRACTS",
            ["Tool Identifier", "Execution Scope", "Output Signal", "Governance Role"],
            [
                ["get_claim_details", "Payload &amp; schema check", "Income-to-bill ratio", "Pre-screening gate"],
                ["run_ml_predictions", "5 Intake-28 classifiers", "Ensemble P(fraud)", "High-precision Tier 1"],
                ["run_dl_predictions", "MLP / ResMLP / 1D-CNN", "PyTorch logit prob.", "Structural check"],
                ["run_fraud_rules", "Deterministic clinical book", "Triggered flag codes", "Medical necessity"],
                ["find_similar_claims", "Train-only KNN (K=5)", "Peer fraud rate", "Precedent grounding"],
                ["compare_models", "Cross-approach spread", "ML vs DL delta", "Disagreement alert"],
                ["get_explanations", "Centroid deviation &phi;<sub>j</sub>", "Top risk drivers", "Audit rationale"],
            ],
            [62, 68, 56, 65],
            styles,
        )
    )
    story.append(
        Paragraph(
            'The local rule tool flags amount-to-income patterns, unusual age-specialty combinations, high routine bills, paper submissions and other coded thresholds. These rules are student heuristics for demonstration. They have not been reviewed as payer policy or clinical standards. Their trigger list is shown with model outputs so a reviewer can inspect disagreements; a rule flag alone cannot establish fraud.',
            styles["body"],
        )
    )
    story.append(_eq("<i>S</i><sub>rule</sub> = min(0.05 + 0.28<i>N</i><sub>HIGH</sub> + 0.14<i>N</i><sub>MED</sub>, 0.96)", "6", styles))
    story.append(
        Paragraph(
            'After compare_models the orchestrator reflects on its own evidence. When the fused score lies between 35% and 65%, any two signals disagree, or the signal spread reaches 40 points, it plans one extra tool, counterfactual_amount_check: the claim amount is replaced by the training-only median for the same specialty and claim type and the 28-feature intake trees are re-scored. A drop below 50% marks the case as amount-driven. The deep-dive changes the recommended review route (routine, manual or SIU) but never the fused score, so the benchmark numbers in Section VI are unaffected. Signals that could not be measured in a run are removed from the weighted fusion and the remaining weights are rescaled, instead of being replaced by a 50% placeholder.',
            styles["body"],
        )
    )

    story.append(Paragraph("B. Approach 4: Typed Decisions and Local Review Rules", styles["h2"]))
    story.append(Paragraph(_decision_provider_paragraph(), styles["body"]))
    story.append(
        Paragraph(
            "For local explanation, grouped training-mean replacement compares actual model predictions with perturbed inputs. Effects need not add to the original score and are not causal or exact SHAP. The earlier directional formulation used the reference &mu;<sub><i>j</i></sub>:",
            styles["body"],
        )
    )
    story.append(_eq("&phi;<sub><i>j</i></sub>(<i>x</i><sup>*</sup>) = (<i>x</i><sup>*</sup><sub><i>j</i></sub> &minus; &mu;<sub><i>j</i></sub>) &middot; <i>w<sub>j</sub></i>", "7", styles))
    story.append(
        Paragraph(
            'Positive and negative local bars describe score changes relative to a chosen reference. Reviewers can inspect those local explanations alongside model scores and screening flags. The cloud packet contains aggregate scores and counts. The local policy retains any existing referral when the cloud returns a low score, refuses the question or is unavailable.',
            styles["body"],
        )
    )
    story.append(Paragraph(
        'The study uses a cutoff of 0.80 for the screening question. The other questions report disagreement '
        'or missing evidence for inspection. They leave the local route unchanged. An external pilot would '
        'estimate referral workload at several cutoffs before selecting an operating point.',
        styles["body"],
    ))

    story.extend(
        _ieee_figure(
            "multi_model_roc.png",
            "Fig. 8. Held-out test Receiver Operating Characteristic (ROC) curves comparing Approach 1 classifiers (N = 675).",
            COL_W - 4,
            162,
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "multi_model_pr.png",
            "Fig. 9. Precision-Recall (PR) curves under 6.0% empirical fraud prevalence. Tree ensembles sustain near-unit Average Precision.",
            COL_W - 4,
            162,
            styles,
        )
    )

    # ------------------------------------------------------------------
    # VI. EXPERIMENTAL RESULTS & MULTI-PARADIGM BENCHMARKS
    # ------------------------------------------------------------------
    story.append(Paragraph("VI. EMPIRICAL EVALUATION ACROSS PARADIGMS", styles["h1"]))
    story.append(Paragraph("A. Classical Tree Ensembles vs Tabular Deep Learning", styles["h2"]))
    story.append(
        Paragraph(
            'Tables III and V report saved model artifacts at their stated operating policies. The historical shared multi-regime experiment uses validation-selected thresholds and is presented separately in Tables IX and X. These evaluations are retrospective internal results. Architecture variants, thresholds and saved checkpoints differ, so they must not be merged into one unlabeled ranking.',
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            'The tree comparators score strongly on the workbook. Independent evidence would be needed to test detection of phantom services, collusion or unnecessary treatment. Interactive timing includes preprocessing, explanation, persistence and optional network calls. Batch timing averages the cost across a portfolio.',
            styles["body"],
        )
    )
    story.append(
        _ieee_table(
            "TABLE VII. CROSS-PARADIGM TEST COMPARISON: CLASSICAL ML vs PYTORCH DEEP LEARNING (N = 675)",
            ["Architecture", "Family", "F1", "ROC<br/>AUC", "PR<br/>AUC", "Latency"],
            [
                ["<b>XGBoost</b>", "Tree Ensemble", "<b>0.9877</b>", "<b>1.0000</b>", "<b>0.9994</b>", "0.004 ms"],
                ["<b>HistGradientBoost</b>", "Tree Ensemble", "<b>0.9877</b>", "0.9992", "0.9744", "0.005 ms"],
                ["Random Forest", "Bagged Trees", "0.9873", "<b>1.0000</b>", "<b>0.9994</b>", "0.145 ms"],
                ["1D-CNN (PyTorch)", "Deep Learning", "0.9091", "0.9992", "0.9882", "0.002 ms"],
                ["Dense MLP (PyTorch)", "Deep Learning", "0.9070", "0.9973", "0.9538", "0.007 ms"],
                ["TabTransformer", "Self-Attn DL", "0.8989", "0.9994", "0.9911", "0.012 ms"],
                ["Residual MLP", "Deep Learning", "0.8889", "0.9975", "0.9561", "0.001 ms"],
                ["Autoencoder", "Anomaly Recon", "0.0299", "0.4602", "0.0523", "0.004 ms"],
            ],
            [72, 46, 28, 36, 34, 35],
            styles,
        )
    )

    story.extend(
        _ieee_figure(
            "cm_XGBoost.png",
            "Fig. 10. Held-out confusion matrix for XGBoost (TN = 634, FP = 1, FN = 0, TP = 40; zero undetected test fraud cases).",
            COL_W - 4,
            160,
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "model_comparison_prauc.png",
            "Fig. 11. Precision-Recall AUC comparison confirming tight discrimination by boosted and bagged trees over minority fraud cohorts.",
            COL_W - 4,
            160,
            styles,
        )
    )
    story.append(Paragraph(
        'Average precision summarises performance across score thresholds on this class-imbalanced set. '
        'For day-to-day review, a threshold fixes the number of false referrals and missed fraud cases. '
        'The paper therefore reports the fixed-threshold confusion counts as well as the ranking measures. '
        'Reviewers can use both when assessing the workload implied by a model.',
        styles['body'],
    ))
    story.append(Paragraph(
        'The reviewer handoff takes the more urgent of the Agent K and Decision routes after scoring. '
        'It records both routes and the reason for the selected priority. Agent K maps each triggered '
        'rule to a verification step and flags missing tools and model disagreements for inspection. '
        'These checks use local evidence and remain available during cloud outages.',
        styles['body'],
    ))
    story.extend(
        _ieee_figure(
            "model_comparison_roc.png",
            "Fig. 12. ROC-AUC comparative bar chart across classical ML and tabular neural learners.",
            COL_W - 4,
            154,
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "calibration_curves.png",
            "Fig. 13. Probability reliability curves for inspecting alignment between predicted fraud probabilities and empirical risk frequencies.",
            COL_W - 4,
            160,
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "error_analysis_fp_fn.png",
            "Fig. 14. Diagnostic error profile balancing False Positives (analyst workload) against False Negatives (unrecovered payout leakage).",
            COL_W - 4,
            160,
            styles,
        )
    )

    story.append(Paragraph("B. Four-Paradigm Indian Demonstration Cohort &amp; Bill Verification (50 Cases)", styles["h2"]))
    story.append(
        Paragraph(
            'A separate 50-case supplementary cohort combines workbook-derived values with synthetic Indian hospital metadata and generated bills. Hospital names and patient personas are demonstration content, not claims of hospital participation. Neither this cohort nor the balanced core 100 is an independent clinical dataset. Their role is to exercise parsing, PDF download, orchestration and audit behavior.',
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            'Earlier supplementary cohort summaries reported perfect internal rule-orchestration screening. These numbers do not establish generalization: source rows can overlap earlier training data, synthetic metadata can align with the rulebook and historical retrieval previously indexed the full workbook. The current validation report records actual scores and failures with a train-only retrieval bank. Decision triage is evaluated as a referral policy, not as a calibrated binary classifier.',
            styles["body"],
        )
    )
    story.extend(
        _ieee_figure(
            "four_paradigm_radar_comparison.png",
            "Fig. 15. Multi-axis comparative radar chart contrasting Classical ML, Tabular DL, Agentic AI, and LLM Adjudication.",
            COL_W - 4,
            164,
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "specialty_vs_claim_type_fraud_heatmap.png",
            "Fig. 16. Empirical fraud prevalence heatmap cross-tabulating clinical provider specialty against admission modality.",
            COL_W - 4,
            156,
            styles,
        )
    )
    story.append(
        _ieee_table(
            "TABLE VIII. VERIFIED INDIAN DEMONSTRATION AGENTIC AI AUDIT CASES (N = 50 COHORT)",
            ["Claim Ref", "Patient / Hospital", "Risk", "Verdict", "Engine"],
            [
                ["IND-AG-LEGIT-001", "A. Sharma (Narayana)", "0.000", "APPROVED", "Groq Qwen3.8"],
                ["IND-AG-FRAUD-002", "P. Deshmukh (Rainbow)", "0.975", "ESCALATED TO SIU", "Groq Qwen3.8"],
                ["IND-AG-LEGIT-003", "R. Kulkarni (IGICH)", "0.053", "APPROVED", "Groq Qwen3.8"],
                ["IND-AG-FRAUD-005", "A. Iyer (Apollo Chn)", "0.997", "ESCALATED TO SIU", "Heuristic"],
            ],
            [76, 61, 22, 54, 38],
            styles,
        )
    )

    story.append(Paragraph("C. End-to-End Forensic Walkthrough &amp; XAI Audit Trace", styles["h2"]))
    story.append(
        Paragraph(
            'For a viva walkthrough, compare one ordinary claim and one high-value or unusual claim. Inspect the actual model probabilities, the explanation method, each triggered rule and the final provider label. An approval is a demonstration triage suggestion, not payment authorization. A synthetic statement matching its source claim proves generated-document consistency only. The original archived examples below are illustrative snapshots rather than current cloud-call evidence.',
            styles["body"],
        )
    )
    story.append(Paragraph(
        'The Model Lab keeps the submitted fields fixed for a second decision. The reviewer can compare '
        'the quick ML explanation with the full investigation evidence. Both results are saved to the '
        'same claim reference.',
        styles['body'],
    ))

    # ------------------------------------------------------------------
    # VII. FOUR-REGIME ABLATION MATRIX, THREAT MODEL & PORTAL
    # ------------------------------------------------------------------
    story.append(Paragraph("VII. FOUR-REGIME ABLATIONS, THREAT MODEL &amp; PORTAL", styles["h1"]))
    story.append(Paragraph("A. 28-Feature Intake Ablation &amp; Four-Regime Stress Matrix", styles["h2"]))
    story.append(
        Paragraph(
            "Because upstream cohort Cluster assignments are often absent when claims enter live hospital intake gateways, we evaluate all classical ML and deep neural architectures systematically across four unified benchmark contracts (validation-tuned thresholds): (1) <i>Baseline</i> (29 features), (2) <i>Intake</i> (28 features excluding Cluster), (3) <i>No-Amount</i> (27 features blinding ClaimAmount), and (4) <i>Temporal</i> (28-feature chronological train/test ordering).",
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            'Tables IX and X show the stored four-regime experiment at validation-tuned thresholds. Removing Cluster leaves the tree models strong on this workbook; removing amount substantially reduces performance. This is a sensitivity result, not a causal intervention. Later-date evaluation probes one temporal partition of the same source and does not establish transfer across insurers, hospitals or future fraud mechanisms.',
            styles["body"],
        )
    )
    story.append(
        _ieee_table(
            "TABLE IX. REALISTIC INTAKE ABLATION WITHOUT CLUSTER FEATURE (N = 675, 28 FEATURES)",
            ["Model Architecture", "Family", "Test Acc", "Test F1", "ROC<br/>AUC", "PR<br/>AUC"],
            [
                ["<b>XGBoost</b>", "Tree Ensemble", "<b>0.9985</b>", "<b>0.9877</b>", "<b>1.0000</b>", "<b>1.0000</b>"],
                ["Random Forest", "Bagged Trees", "<b>0.9985</b>", "0.9873", "<b>1.0000</b>", "<b>1.0000</b>"],
                ["Gradient Boosting", "Boosted Trees", "<b>0.9985</b>", "0.9873", "0.9847", "0.9765"],
                ["1D-CNN (PyTorch)", "Deep Learning", "0.9867", "0.8767", "0.9975", "0.9667"],
                ["ResidualMLP", "Deep Learning", "0.9778", "0.8315", "0.9902", "0.8765"],
                ["DenseMLP (PyTorch)", "Deep Learning", "0.9763", "0.8222", "0.9913", "0.8866"],
                ["SVM (RBF)", "Kernel SVM", "0.9719", "0.7711", "0.9878", "0.8181"],
                ["Logistic Reg.", "Linear", "0.9600", "0.7327", "0.9887", "0.8525"],
            ],
            [62, 46, 35, 35, 36.5, 36.5],
            styles,
        )
    )
    story.append(
        _ieee_table(
            "TABLE X. FOUR-REGIME GENERALIZATION MATRIX: F1 / PR-AUC (VALIDATION-TUNED TEST)",
            ["Architecture", "Baseline (29f)", "Intake (28f)", "No-Amount (27f)", "Temporal (28f)"],
            [
                ["<b>XGBoost</b>", "<b>0.9877</b> / <b>1.000</b>", "<b>0.9877</b> / <b>1.000</b>", "0.3524 / 0.213", "<b>1.0000</b> / <b>1.000</b>"],
                ["Random Forest", "0.9750 / 0.999", "0.9873 / <b>1.000</b>", "<b>0.3636</b> / 0.207", "<b>1.0000</b> / <b>1.000</b>"],
                ["Gradient Boost", "0.9873 / 0.977", "0.9873 / 0.977", "<b>0.3636</b> / <b>0.240</b>", "<b>1.0000</b> / <b>1.000</b>"],
                ["1D-CNN (DL)", "0.9268 / 0.988", "0.8767 / 0.967", "0.2788 / 0.229", "0.8108 / 0.917"],
                ["ResidualMLP", "0.9286 / 0.957", "0.8315 / 0.877", "0.3438 / 0.225", "0.7229 / 0.798"],
                ["MLP (DL)", "0.9136 / 0.954", "0.8222 / 0.887", "0.3077 / 0.230", "0.6957 / 0.858"],
                ["SVM (RBF)", "0.8974 / 0.925", "0.7711 / 0.818", "0.3041 / 0.187", "0.7619 / 0.840"],
                ["Logistic Reg.", "0.7835 / 0.919", "0.7327 / 0.853", "0.3191 / 0.232", "0.7397 / 0.880"],
            ],
            [57, 48.5, 48.5, 48.5, 48.5],
            styles,
        )
    )
    story.append(Paragraph(
        'For each regime, the validation partition determines the operating threshold before test scoring. '
        'Comparing the same model across these regimes shows its sensitivity to feature availability or '
        'a later time window. The portal preserves all 32 model-regime rows for inspection.',
        styles['body'],
    ))
    story.append(Paragraph(
        'The four regimes answer different questions. Baseline and intake compare feature availability '
        'at claim submission. The no-amount run tests a weaker intake record. The temporal split checks '
        'transfer to later claims in the same workbook. Its strong tree results do not establish transfer '
        'to a different claims process or payer.',
        styles['body'],
    ))
    story.extend(
        _ieee_figure(
            "latency_vs_performance.png",
            "Fig. 17. Single-claim inference latency (ms) against Test F1 across classical ML and PyTorch neural models; marker radius scales with memory footprint.",
            COL_W - 4,
            158,
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "feature_importance_XGBoost.png",
            "Fig. 18. Top XGBoost gain attributions highlighting billing magnitude, subscriber income, cohort cluster, and encounter modality.",
            COL_W - 4,
            158,
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "feature_importance_RandomForest.png",
            "Fig. 19. Permutation &amp; Gini impurity importance ranking for Random Forest confirming consistent top risk predictors.",
            COL_W - 4,
            156,
            styles,
        )
    )
    story.append(Paragraph(
        'The No-Amount regime asks how much useful discrimination remains when billing magnitude is withheld. '
        'The lower F1 values in Table X indicate that encounter and demographic features alone carry less '
        'signal on this workbook. Reviewers can compare this pattern with the importance rankings and '
        'track whether the same dependency appears in a later dataset.',
        styles['body'],
    ))
    story.append(Paragraph(
        'An intake record with a missing billed amount should be checked at the source. Replacing '
        'a missing amount with zero would change both the model inputs and the policy-rule evidence.',
        styles['body'],
    ))
    story.extend(
        _ieee_figure(
            "model_comparison_f1.png",
            "Fig. 20. Comparative Validation vs Held-Out Test F1 score bar chart quantifying generalization margins across classical and neural learners.",
            COL_W - 4,
            154,
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "feature_importance_GradientBoosting.png",
            "Fig. 21. Histogram &amp; Gradient Boosting split importance scores across billing, income, and clinical predictors.",
            COL_W - 4,
            156,
            styles,
        )
    )
    story.extend(
        _ieee_figure(
            "feature_importance_DenseMLP.png",
            "Fig. 22. Saliency-derived neural feature attribution rankings for tabular DenseMLP, showing broader variance across continuous splits.",
            COL_W - 4,
            156,
            styles,
        )
    )

    story.append(Paragraph("B. Demonstration Triage Counts Across 150 Demonstration Bills", styles["h2"]))
    story.append(
        Paragraph(
            'The database contains a core demonstration cohort and a supplementary synthetic-metadata cohort, each with generated bills. Completion, classification and triage are different quantities. A completed request may make a wrong prediction, and a review referral is not a finding of fraud. The archive counts below are descriptive demonstration history. Earlier claims of an unmeasured fraction SIU savings, zero missed fraud in deployment or prevented payouts lack an independent operational baseline and are withdrawn.',
            styles["body"],
        )
    )
    story.append(
        _ieee_table(
            "TABLE XI. TIER-2 SIU ADJUDICATION LEDGER ACROSS 100 CORE + 50 INDIAN REAL CLAIMS",
            ["Verdict Tier", "Core 100 Cohort", "Indian 50 Cohort", "Operational Protocol"],
            [
                ["APPROVED", "37 claims", "21 claims", "Automated clearing"],
                ["FLAGGED / AUDIT", "14 claims", "6 claims", "Secondary desk audit"],
                ["ESCALATED TO SIU", "49 claims", "23 claims", "SIU subpoena &amp; review"],
            ],
            [62, 54, 54, 81],
            styles,
        )
    )

    story.append(Paragraph("C. Adversarial Threat Model &amp; Proposed Security Controls", styles["h2"]))
    story.append(
        Paragraph(
            'A future operational system would need stronger adversarial controls for bill splitting, provider impersonation, prompt injection, account abuse and audit modification. The local prototype demonstrates input validation, bounded tool execution, secret isolation and password hashing. These controls have not undergone an independent penetration test or clinical risk assessment. Uploaded text remains untrusted evidence.',
            styles["body"],
        )
    )

    story.append(Paragraph("D. Unified Portal Architecture, Authentication &amp; Model Q&amp;A", styles["h2"]))
    story.append(
        Paragraph(
            'The primary local portal presents all four workspaces in one place. A secondary React, Express and FastAPI stack remains available. Actual health and browser results are recorded in the verification report rather than inferred from a successful build. Model selection, synthetic bills, explanation displays and provider provenance support a reproducible faculty demonstration.',
            styles["body"],
        )
    )
    story.append(
        _ieee_table(
            "TABLE XII. UNIFIED PORTAL WORKSPACES &amp; PRODUCTION API SURFACE (PORT 8001)",
            ["Workspace / Route", "Core Responsibility", "Models / Engine", "Persistence / Output"],
            [
                ["/api/evaluate", "Live 29f &amp; Intake-28 scoring", "Approaches 1–4", "SQLite + XAI dossier"],
                ["/api/agentic/investigate", "7-Tool orchestration", "Train-only KNN + Rules", "Stepwise trace &amp; report"],
                ["/api/experiments/matrix", "4-Regime stress explorer", "32 evaluated rows", "metrics.csv + predictions"],
                ["/api/chat", "Multi-model Q&amp;A hub", "All 4 approaches", "User session logs"],
            ],
            [78, 52, 42, 79],
            styles,
        )
    )

    story.append(Paragraph("E. Regulatory Governance, Validity Limits &amp; Dual-Stack Specification", styles["h2"]))
    story.append(
        Paragraph(
            'No measured financial savings are claimed. The workbook does not document currency, actual reimbursements, investigator effort or confirmed loss recovery. Multiplying flagged amounts by an assumed investigation cost would be a hypothetical calculation rather than a project result. A prospective study would require independently adjudicated outcomes, reviewer time measurements and an explicit operational comparator.',
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            'Sensitive information should be minimized before any real deployment. This local demonstration excludes high-cardinality identifiers from prediction tensors and uses synthetic bill metadata. No legal or privacy compliance certification is claimed. Triage suggestions require human review, and provider telemetry records whether narration was live or local fallback.',
            styles["body"],
        )
    )
    story.append(
        _ieee_table(
            "TABLE XIII. DUAL-STACK PRODUCTION DEPLOYMENT ARCHITECTURE (LOCALHOST)",
            ["Layer / Service", "Unified Research Portal", "Enterprise 3-Tier Stack", "Responsibility"],
            [
                ["Web UI", "Vanilla ES6 + 4 Workspaces", "React 19 + Vite (5173)", "Clinical UI &amp; XAI charts"],
                ["API Gateway", "FastAPI Unified (8001)", "Express TypeScript (3000)", "Auth, validation &amp; routing"],
                ["ML / DL / AI", "In-process App. 1–4 + KNN", "FastAPI PyTorch (8000)", "Scoring &amp; 7-tool trace"],
                ["Storage", "SQLite claims_decision.db", "SQLite / Service Ledger", "Audits &amp; chat logs"],
            ],
            [48, 72, 68, 63],
            styles,
        )
    )

    # ------------------------------------------------------------------
    # VIII. CONCLUSION & FUTURE WORK
    # ------------------------------------------------------------------
    _append_pilot_evidence(story, styles)
    story.append(Paragraph("IX. CONCLUSION AND FUTURE WORK", styles["h1"]))
    story.append(
        Paragraph(
            'This study delivers a local student benchmark connecting model scores with visible evidence and audit records. It compares classical and neural models on internal partitions, demonstrates bounded investigation tools and records decision-provider provenance. The software supports examination and reproduction while retaining important limitations:',
            styles["body"],
        )
    )
    story.append(Paragraph('1) Tree ensembles perform strongly within the internal workbook. The reported ranking depends on the specific checkpoint, feature contract and operating threshold. This does not establish external fraud-detection performance.', styles["bullet"]))
    story.append(Paragraph('2) Intake and amount ablations expose sensitivity to feature availability. Chronological scores describe one source window. The Autoencoder failure is retained as an instructive negative result rather than hidden.', styles["bullet"]))
    story.append(Paragraph('3) Agentic and decision layers add inspectable tool traces and offline resilience. Demonstration completion is distinct from prediction accuracy. Independent clinical labels, external cohorts and blinded reviewer assessment remain necessary.', styles["bullet"]))
    story.append(
        Paragraph(
            'Future work should establish dataset provenance, isolate external claims and test subgroup errors. '
            'Investigators can record a referral reason before seeing model output to measure changes in agreement '
            'and workload. This provides a baseline for evaluating richer graph or multimodal models.',
            styles["body"],
        )
    )

    story.append(Paragraph("ACKNOWLEDGMENT", styles["h1"]))
    story.append(
        Paragraph(
            'This project was prepared as part of B.Tech DSAI Mini-Project 2 at IIIT Dharwad. The authors thank Prof. Ramesh Athe for advising the project.',
            styles["body"],
        )
    )

    # ------------------------------------------------------------------
    # REFERENCES
    # ------------------------------------------------------------------
    story.append(Paragraph("REFERENCES", styles["h1"]))
    refs = [
        "[1] H. He and E. A. Garcia, \"Learning from imbalanced data,\" IEEE Trans. Knowl. Data Eng., vol. 21, no. 9, pp. 1263–1284, Sept. 2009.",
        "[2] S. Kaufman, S. Rosset, C. Perlich, and O. Stitelman, \"Leakage in data mining: Formulation, detection, and avoidance,\" ACM Trans. Knowl. Discov. Data, vol. 6, no. 4, pp. 1–21, Dec. 2012.",
        "[3] R. A. Bauder and T. M. Khoshgoftaar, \"The effects of varying class distribution on learner behavior for Medicare fraud detection with imbalanced big data,\" Health Inf. Sci. Syst., 2018, doi: 10.1007/s13755-018-0051-3.",
        "[4] T. Saito and M. Rehmsmeier, \"The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets,\" PLoS ONE, vol. 10, no. 3, p. e0118432, 2015.",
        "[5] Y. Gorishniy, I. Rubachev, V. Khrulkov, and A. Babenko, \"Revisiting deep learning models for tabular data,\" in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 34, 2021, pp. 18932–18943.",
        "[6] L. Grinsztajn, E. Oyallon, and G. Varoquaux, \"Why do tree-based models still outperform deep learning on typical tabular data?,\" in Proc. NeurIPS Datasets Benchmarks Track, vol. 35, 2022.",
        "[7] S. M. Lundberg and S.-I. Lee, \"A unified approach to interpreting model predictions,\" in Proc. Adv. Neural Inf. Process. Syst. (NIPS), 2017, pp. 4765–4774.",
        "[8] J. M. Johnson and T. M. Khoshgoftaar, \"Survey on deep learning with class imbalance,\" J. Big Data, vol. 6, no. 1, pp. 1–54, Dec. 2019.",
        "[9] L. Breiman, \"Random forests,\" Mach. Learn., vol. 45, no. 1, pp. 5–32, Oct. 2001.",
        "[10] T. Chen and C. Guestrin, \"XGBoost: A scalable tree boosting system,\" in Proc. 22nd ACM SIGKDD Int. Conf. Knowl. Discov. Data Min., 2016, pp. 785–794.",
        "[11] G. Ke et al., \"LightGBM: A highly efficient gradient boosting decision tree,\" in Proc. Adv. Neural Inf. Process. Syst., 2017, pp. 3146–3154.",
        "[12] C. Cortes and V. Vapnik, \"Support-vector networks,\" Mach. Learn., vol. 20, no. 3, pp. 273–297, 1995.",
        "[13] J. Platt, \"Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods,\" Adv. Large Margin Classifiers, pp. 61–74, 1999.",
        "[14] X. Huang et al., \"TabTransformer: Tabular data modeling using contextual embeddings,\" arXiv:2012.06678, 2020.",
        "[15] A. Paszke et al., \"PyTorch: An imperative style, high-performance deep learning library,\" in Proc. NeurIPS, 2019, pp. 8024–8035.",
        "[16] F. Pedregosa et al., \"Scikit-learn: Machine learning in Python,\" J. Mach. Learn. Res., vol. 12, pp. 2825–2830, 2011.",
        "[17] S. Yao et al., \"ReAct: Synergizing reasoning and acting in language models,\" in Proc. Int. Conf. Learn. Represent. (ICLR), 2023.",
        "[18] T.-Y. Lin, P. Goyal, R. Girshick, K. He, and P. Dollar, \"Focal loss for dense object detection,\" in Proc. IEEE Int. Conf. Comput. Vis. (ICCV), 2017, pp. 2980–2988.",
        "[19] G. King and L. Zeng, \"Logistic regression in rare events data,\" Political Analysis, vol. 9, no. 2, pp. 137–163, 2001.",
        "[20] N. V. Chawla, K. W. Bowyer, L. O. Hall, and W. P. Kegelmeyer, \"SMOTE: Synthetic minority over-sampling technique,\" J. Artif. Intell. Res., vol. 16, pp. 321–357, 2002.",
        "[21] Google, \"Gemini 3.5 Flash-Lite,\" Gemini API documentation. [Online]. Available: https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite",
        "[22] OpenRouter, \"Free AI models,\" Decisions model catalogue. [Online]. Available: https://openrouter.ai/collections/free-models",
    ]
    for r in refs:
        story.append(Paragraph(r, styles["ref"]))

    if output is None:
        _publish_sources(story)
    doc.build(story)
    if output is None:
        dest = PAPER_DIR.parents[1] / 'submission/deliverables/IEEE_RESEARCH_PAPER.pdf'
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(out_pdf, dest)
    print(f"IEEE Two-Column Research Paper PDF compiled -> {out_pdf}")
    return str(out_pdf)


def build_ieee_paper_pdf(output: Optional[Path] = None) -> str:
    """Build the current evidence-verified PDF, LaTeX and Word companions."""
    from generate_verified_paper import build_verified_paper
    return build_verified_paper(output)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Render a draft without replacing the deliverables")
    build_ieee_paper_pdf(parser.parse_args().output)
