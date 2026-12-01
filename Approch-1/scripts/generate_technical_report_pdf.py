"""Generate the technical report from the same evidence as the Word report.

The narrative is shared with submission/scripts/build_documents.py. This avoids
maintaining a second hardcoded set of results and unsupported readiness claims.
"""
from __future__ import annotations
import importlib.util
import json
import shutil
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, KeepTogether

ROOT=Path(__file__).resolve().parents[2]
SPEC=importlib.util.spec_from_file_location('student_report',ROOT/'submission/scripts/build_documents.py')
REPORT=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(REPORT)


def build_technical_report():
    out=ROOT/'Approch-1/documentation/APPROACH_1_TECHNICAL_REPORT.pdf';out.parent.mkdir(parents=True,exist_ok=True)
    styles=getSampleStyleSheet()
    for name in ['Normal','Title','Heading1','Heading2']:
        styles[name].fontName='Times-Roman';styles[name].textColor=colors.black
    styles['Normal'].fontSize=10.5;styles['Normal'].leading=14;styles['Normal'].spaceAfter=9
    styles['Title'].fontName='Times-Bold';styles['Title'].fontSize=24;styles['Title'].leading=29
    styles['Heading1'].fontName='Times-Bold';styles['Heading1'].fontSize=15;styles['Heading1'].leading=19
    styles['Heading2'].fontName='Times-Bold'
    small=ParagraphStyle('small',parent=styles['Normal'],fontSize=8,leading=10,spaceAfter=3)
    story=[]
    def p(text,kind='Normal'):story.append(Paragraph(escape(text),styles[kind]))
    def table(headers,rows):
        vals=[[Paragraph(escape(str(v)),small) for v in row] for row in [headers,*rows]]
        weights=[2.3]+[1]*(len(headers)-1)
        t=Table(vals,colWidths=[475*w/sum(weights) for w in weights],repeatRows=1)
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e9edf0')),('LINEBELOW',(0,0),(-1,0),.7,colors.black),('LINEBELOW',(0,-1),(-1,-1),.5,colors.black),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
        story.extend([t,Spacer(1,10)])
    p('Health Insurance Fraud Detection Technical Report','Title')
    p('IIIT Dharwad BTech Mini Project 2')
    p('J. Ganesh (23BDS024), B. Varshith (23BDS011), M. Jagadeshwar (23BDS033)')
    p('Faculty adviser: Prof. Ramesh Athe')
    p('Evidence review: 11 November 2026')
    p('This report describes a local student benchmark and demonstration. It preserves failures and distinguishes measured results from synthetic examples. No clinical endorsement, production certification or institutional signature is implied.')
    for title,paras in REPORT.report_chapters():
        story.append(PageBreak());p(title,'Heading1')
        for text in paras:p(text)
        if title.startswith('8 '):
            p('Shared retrospective baseline test at validation-selected thresholds','Heading2')
            vals=[r for r in REPORT.recorded_rows() if r['scenario']=='baseline']
            table(['Model','Precision','Recall','F1','AP'],[[r['model'],*[f'{float(r[k]):.4f}' for k in ['precision','recall','f1','ap']]] for r in vals])
            p('Source: submission/results/metrics.csv. Historical training manifest records Python 3.12.14. Current Python 3.15 execution is separate.')
    story.append(PageBreak());p('Current Measured Execution Results','Heading1')
    path=ROOT/'Approch-1/evaluation/cross_paradigm_validation.json'
    if path.exists():
        data=json.loads(path.read_text(encoding='utf-8'))
        p('Balanced 100 cases exercise execution and may overlap training. Held-out 675 use the stored natural-prevalence test split. DecisionRules evaluates review referral rather than calibrated fraud probability.')
        for name,cohort in data.get('cohorts',{}).items():
            p(name.replace('_',' '),'Heading2')
            table(['Model','N','Precision','Recall','F1','Mean ms'],[[r['model'],r['n'],*[f"{r[k]:.4f}" for k in ['precision','recall','f1']],f"{r['latency_mean_ms']:.2f}"] for r in cohort.get('metrics',[])])
        p('Full records, model hashes, runtime metadata, failure counts and limitations remain in Approch-1/evaluation/cross_paradigm_validation.json. Live provider tests are separate from local fallback results.')
    else:p('Current execution report was unavailable at build time. No new completion rate or model metrics are invented; rebuild after validation completes.')
    p('Reproduction and Submission Evidence','Heading2')
    p('See Project_Report.docx, VIVA_VOCE_PREPARATION_GUIDE.md and PROJECT_LOGBOOK.md for the full academic narrative, examiner questions and honest timeline. The research manuscript sources and original result artifacts accompany the PDF.')
    def footer(c,d):
        c.setFont('Times-Roman',8);c.drawString(54,27,'IIIT Dharwad student project | Internal benchmark');c.drawRightString(541,27,str(d.page))
    SimpleDocTemplate(str(out),pagesize=A4,rightMargin=60,leftMargin=60,topMargin=52,bottomMargin=48,title='Health Insurance Fraud Detection Technical Report',author='J. Ganesh; B. Varshith; M. Jagadeshwar').build(story,onFirstPage=footer,onLaterPages=footer)
    shutil.copyfile(out,ROOT/'submission/deliverables/TECHNICAL_REPORT.pdf')
    print(f'Technical report generated -> {out}')
    return str(out)


if __name__=='__main__':build_technical_report()
