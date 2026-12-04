"""Check canonical paper content, Word tables, rendered geometry and mirror hashes.

Run after exporting the Word companion to PDF. --reviewed records that a human
or the authoring agent has inspected every rendered page; it never does the
visual review automatically.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import re
from pathlib import Path

from docx import Document
import pymupdf

ROOT=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--word-pdf',type=Path,default=ROOT/'submission/.build/Research_Paper/Research_Paper.pdf')
    parser.add_argument('--reviewed',action='store_true',help='Confirm that every final rendered page has been visually inspected')
    args=parser.parse_args()
    canonical=json.loads((ROOT/'Approch-1/paper/paper_content.json').read_text(encoding='utf-8'))
    document=Document(ROOT/'submission/deliverables/Research_Paper.docx')
    text='\n'.join(p.text for p in document.paragraphs)+'\n'+'\n'.join(c.text for t in document.tables for row in t.rows for c in row.cells)
    for block in canonical['blocks']:
        if block['kind']=='table':
            values=[block['caption'],*block['headers'],*[str(v) for row in block['rows'] for v in row]]
        elif block['kind']=='figure':values=[block['caption']]
        else:values=[block['text']]
        if any(value not in text for value in values):raise ValueError('Word content differs from canonical manuscript')
    table_count=sum(b['kind']=='table' for b in canonical['blocks'])
    figure_count=sum(b['kind']=='figure' for b in canonical['blocks'])
    if len(document.tables)!=table_count or len(document.inline_shapes)!=figure_count:
        raise ValueError('Word table/figure count differs from manuscript')
    paper=ROOT/'Approch-1/paper/IEEE_RESEARCH_PAPER.pdf'
    mirror=ROOT/'submission/deliverables/IEEE_RESEARCH_PAPER.pdf'
    if paper.read_bytes()!=mirror.read_bytes():raise ValueError('Research PDF mirrors differ')
    study_path=ROOT/'submission/results/publication_study.json'
    study=json.loads(study_path.read_text());sv=json.loads((study_path.parent/'publication_study_verification.json').read_text())
    study_hash=hashlib.sha256(study_path.read_bytes()).hexdigest()
    if sv['status']!='passed' or sv['result_sha256']!=study_hash:raise ValueError('Publication study is unverified')
    names=['model_only','high_rules_only','model_or_high_rule','model_or_uncertainty','full','without_cost_proxy','without_rules','without_uncertainty']
    source_table=next(b for b in canonical['blocks'] if b['kind']=='table')
    for key,row in zip(names,source_table['rows'],strict=True):
        v=study['analysis']['cohorts']['validation']['policies'][key];t=study['analysis']['cohorts']['test']['policies'][key]
        if row[1:]!=[str(v['referrals']),f"{v['f1']:.4f}",str(t['referrals']),str(t['matrix'][0][1]),f"{t['f1']:.4f}"]:
            raise ValueError('Canonical policy table differs from checked evidence')
    abstract=next(b['text'] for b in canonical['blocks'] if b['kind']=='abstract').removeprefix('Abstract - ')
    abstract_words=len(abstract.split())
    if not 150<=abstract_words<=250:raise ValueError('Abstract must contain 150-250 words')
    figure_receipt=json.loads((study_path.parent/'publication_figures.json').read_text())
    if figure_receipt['source_sha256']!=study_hash:raise ValueError('Publication figures are stale')
    for name,digest in figure_receipt['figure_sha256'].items():
        if hashlib.sha256((ROOT/'Approch-1/paper/figures'/name).read_bytes()).hexdigest()!=digest:raise ValueError('Figure changed: '+name)
    tex=(ROOT/'Approch-1/paper/ieee_paper.tex').read_text()
    if canonical['title'] not in tex or r'\begin{abstract}' not in tex or tex.count(r'\bibitem{')!=8 or '.png}' in tex:
        raise ValueError('IEEEtran source must preserve canonical title, abstract, eight references and vector figures')
    font_records=[]
    with pymupdf.open(paper) as pdf:
        for xref in sorted({f[0] for p in pdf for f in p.get_fonts()}):
            name,extension,kind,data=pdf.extract_font(xref)
            if not data or kind=='Type3':raise ValueError('Conference PDF contains unembedded/Type3 font: '+name)
            font_records.append({'name':name,'type':kind,'embedded':True})
    page_counts=[]
    for path in [paper,args.word_pdf]:
        with pymupdf.open(path) as pdf:
            for page in pdf:
                if not page.get_text().strip():raise ValueError('Blank rendered document page')
                for x0,y0,x1,y1,*_ in page.get_text('blocks'):
                    if x0<0 or y0<0 or x1>page.rect.width+1 or y1>page.rect.height+1:
                        raise ValueError('Rendered text extends beyond a page')
            page_counts.append(len(pdf))
    files={}
    for name in ['Approch-1/paper/IEEE_RESEARCH_PAPER.pdf','submission/deliverables/IEEE_RESEARCH_PAPER.pdf',
                 'submission/deliverables/Research_Paper.docx','Approch-1/paper/ieee_paper.tex']:
        path=ROOT/name;files[name]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size)
    report=dict(verified_at_utc=datetime.now(timezone.utc).isoformat(),status='passed' if args.reviewed else 'needs_visual_review',
                pdf_pages=page_counts[0],word_rendered_pages=page_counts[1],word_tables=table_count,word_figures=figure_count,
                canonical_blocks_matched=len(canonical['blocks']),all_pages_visually_reviewed=args.reviewed,
                renderers=['ReportLab','native Microsoft Word','bundled Poppler'],files=files)
    report.update(publication_study_sha256=study_hash,abstract_words=abstract_words,embedded_fonts=font_records,
                  ieee_preflight_scope='Local content, geometry and embedded-font checks; no venue-specific or IEEE PDF eXpress certification.')
    capacity_path=ROOT/'submission/results/capacity_final.json'
    capacity=json.loads(capacity_path.read_text())
    if not capacity['target_outcomes']['login_latency_target_passed']:
        if f"{capacity['target_outcomes']['login_repetitions_meeting_target']} of three repetitions" not in text or f"{capacity['login_burst']['p95_ms']/1000:.2f} seconds" not in text:
            raise ValueError('Paper must disclose the current observed login latency miss')
    report['capacity_sha256']=hashlib.sha256(capacity_path.read_bytes()).hexdigest()
    ai_path=ROOT/'submission/results/ai_functionality_check.json'
    ai=json.loads(ai_path.read_text())
    if ai['status']!='passed' or ai['checkpoint_score_comparisons']!=792 or '792 scores' not in text:
        raise ValueError('Paper omits independently verified AI functionality')
    report['ai_functionality_sha256']=hashlib.sha256(ai_path.read_bytes()).hexdigest()
    intelligence_path=ROOT/'submission/results/claim_intelligence_check.json'
    intelligence=json.loads(intelligence_path.read_text())
    if intelligence['status']!='passed' or '48 two-decimal counterfactual grids' not in text or '64 empty and 611 singleton sets' not in text:
        raise ValueError('Paper omits checked intake intelligence scope')
    report['claim_intelligence_sha256']=hashlib.sha256(intelligence_path.read_bytes()).hexdigest()
    major_path=ROOT/'submission/results/major_agent_evaluation.json'
    major=json.loads(major_path.read_text())
    if major['status']!='passed' or major['cohort']['cases']!=675 or '275' not in text or '216' not in text or '0.2703' not in text:
        raise ValueError('Paper omits verified major-agent workload and its limits')
    report['major_agent_sha256']=hashlib.sha256(major_path.read_bytes()).hexdigest()
    tls=ROOT/'submission/results/tls_transport_check.json'
    tls_check=json.loads(tls.read_text())
    if tls_check['status']!='passed' or len(tls_check['checks'])!=8 or not all(c['passed'] for c in tls_check['checks']):
        raise ValueError('Eight completed HTTPS checks required')
    if 'Eight loopback HTTPS checks passed' not in text:
        raise ValueError('Paper omits the verified TLS scope')
    report['tls_transport_sha256']=hashlib.sha256(tls.read_bytes()).hexdigest()
    report['india_research_sha256']=hashlib.sha256((ROOT/'Approch-1/research/india_v1/results/research.json').read_bytes()).hexdigest()
    public_path=ROOT/'Approch-1/research/india_v1/results/public_sensitivity.json'
    public=json.loads(public_path.read_text())
    public_check=json.loads((public_path.parent/'public_sensitivity_verification.json').read_text())
    if public_check['status']!='passed' or public_check['result_sha256']!=hashlib.sha256(public_path.read_bytes()).hexdigest():
        raise ValueError('Public sensitivity evidence changed since independent replay')
    if '23 national observations' not in text or f"{public['ppp_reference']['value']:.6f}" not in text:
        raise ValueError('Paper omits fetched public observations or current PPP vintage')
    report['public_sensitivity_sha256']=hashlib.sha256(public_path.read_bytes()).hexdigest()
    (ROOT/'submission/results/document_verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    with pymupdf.open(paper) as pdf:
        geometry=[]
        for i,page in enumerate(pdf):
            blocks=[b for b in page.get_text('blocks') if b[1]<740]
            geometry.append(dict(page=i+1,body_bottom_left_pt=round(max([b[3] for b in blocks if b[0]<300],default=0),1),
                                 body_bottom_right_pt=round(max([b[3] for b in blocks if b[0]>=300],default=0),1)))
        layout=dict(status=report['status'],verified_at_utc=report['verified_at_utc'],pages=len(pdf),
          page_size_pt=list(pdf[0].rect)[2:],conclusion_pages=[i+1 for i,p in enumerate(pdf) if 'VII. CONCLUSION' in p.get_text()],
          reference_pages=[i+1 for i,p in enumerate(pdf) if 'REFERENCES' in p.get_text()],
          reference_count=sum(b['kind']=='ref' for b in canonical['blocks']),
          mirror_sha256=files['submission/deliverables/IEEE_RESEARCH_PAPER.pdf']['sha256'],page_geometry=geometry)
    (ROOT/'submission/results/ieee_layout_validation.json').write_text(json.dumps(layout,indent=2),encoding='utf-8')
    print(json.dumps({k:report[k] for k in ['status','pdf_pages','word_rendered_pages','word_tables','word_figures']},indent=2))


if __name__=='__main__':main()
