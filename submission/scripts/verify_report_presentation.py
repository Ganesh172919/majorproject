"""Cross-check the current report/deck against aggregate evidence and renders.

--reviewed confirms that the author has inspected every final page and slide.
This script cannot perform the visual review itself.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import pymupdf

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'submission'
W={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
A={'a':'http://schemas.openxmlformats.org/drawingml/2006/main'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name):
    return json.loads((OUT/'results'/name).read_text(encoding='utf-8'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reviewed',action='store_true')
    args=parser.parse_args()
    report=OUT/'deliverables/Project_Report.docx'
    pdf=OUT/'deliverables/PROJECT_REPORT.pdf'
    deck=OUT/'deliverables/Defense_Presentation.pptx'
    with ZipFile(report) as z:
        word=ET.fromstring(z.read('word/document.xml'))
        word_text='\n'.join(x.text or '' for x in word.findall('.//w:t',W))
        word_rows=[[''.join(x.text or '' for x in c.findall('.//w:t',W)) for c in row.findall('./w:tc',W)]
                   for row in word.findall('.//w:tr',W)]
    replay=read('workbook_replay_current.json')
    publication_path=OUT/'results/publication_study.json';publication=read('publication_study.json')
    pc=read('publication_study_verification.json')
    if pc['status']!='passed' or pc['result_sha256']!=digest(publication_path):raise ValueError('Verified publication study required')
    policy_labels={'model_only':'Model only','high_rules_only':'High rules only','model_or_high_rule':'Model or high rule','model_or_uncertainty':'Model or uncertainty','full':'Full policy','without_cost_proxy':'Without cost proxy','without_rules':'Without rules','without_uncertainty':'Without uncertainty'}
    for key,label in policy_labels.items():
        v=publication['analysis']['cohorts']['validation']['policies'][key];t=publication['analysis']['cohorts']['test']['policies'][key]
        expected=[label,str(v['referrals']),f"{v['f1']:.4f}",str(t['referrals']),str(t['matrix'][0][1]),f"{t['f1']:.4f}"]
        if expected not in word_rows:raise ValueError('Matched policy report row differs: '+key)
    for value in ['72 accepted corruptions','seventeen','Two thousand','Appendix E']:
        if value not in word_text:raise ValueError('Report omits publication scope: '+value)
    for r in replay['metrics']:
        cm=r['confusion_matrix']
        expected=[r['model'],*[f"{r[k]:.4f}" for k in ['precision','recall','f1']],f'{cm[1][1]} / {cm[0][1]} / {cm[1][0]}']
        if expected not in word_rows:raise ValueError('Report replay row mismatch: '+r['model'])
    modern=read('modern_baseline.json')
    india=json.loads((ROOT/'Approch-1/research/india_v1/results/research.json').read_text())
    public_path=ROOT/'Approch-1/research/india_v1/results/public_sensitivity.json'
    public=json.loads(public_path.read_text())
    if f"{public['ppp_reference']['value']:.6f}" not in word_text or '23 attributed observations' not in word_text:
        raise ValueError('Report omits current public evidence or PPP vintage')
    for row in india['paired_training']['rows']:
        expected=[row['model'],f"{row['baseline_f1']:.4f}",f"{row['india_v1_f1']:.4f}",f"{row['india_v1_ap_delta']:+.4f}"]
        if expected not in word_rows:raise ValueError('India synthetic ablation row mismatch: '+row['model'])
    shared=[r for r in read('metrics.json') if r['split']=='test' and r['policy']=='validation_f1']
    for r in [r for r in shared if r['scenario']=='baseline']:
        expected=[r['model'],*[f"{float(r[k]):.4f}" for k in ['precision','recall','f1','ap']]]
        if expected not in word_rows:raise ValueError('Shared baseline report row mismatch: '+r['model'])
        regime_row=[r['model'],*[f"{float(next(x for x in shared if x['scenario']==s and x['model']==r['model'])['f1']):.4f}" for s in ['baseline','intake','no_amount','temporal']]]
        if regime_row not in word_rows:raise ValueError('Shared regime report row mismatch: '+r['model'])
    for regime in modern['results']:
        for label,m in [(str(s['seed']),s['test']) for s in regime['seed_results']]+[('Mean ensemble',regime['seed_ensemble']['test'])]:
            expected=[regime['scenario'],label,f"{m['f1']:.4f}",f"{m['ap']:.4f}",f"{m['tp']} / {m['fp']} / {m['fn']}"]
            if expected not in word_rows:raise ValueError('Report modern row mismatch: '+str(expected))
    for value in ['0.8684','0.9994','219 of 675','179 legitimate','not establish superiority','52,776.375','7,462.89990234375','425 in-memory fits']:
        if value not in word_text:raise ValueError('Missing report qualification: '+value)
    with pymupdf.open(pdf) as rendered:
        pages=len(rendered)
        for i,p in enumerate(rendered):
            if not p.get_text().strip():raise ValueError(f'Blank report page: {i+1}')
            for x0,y0,x1,y1,*_ in p.get_text('blocks'):
                if x0<0 or y0<0 or x1>p.rect.width+1 or y1>p.rect.height+1:raise ValueError('Report text beyond page')
        rendered_text='\n'.join(p.get_text() for p in rendered)
        for value in ['Modern TabM Results','0.9639','0.9863','0.9873','0.3089']:
            if value not in rendered_text:raise ValueError('Report PDF is stale: '+value)
    slides=[]
    with ZipFile(deck) as z:
        for i in range(1,19):
            slides.append(ET.fromstring(z.read(f'ppt/slides/slide{i}.xml')))
        texts=['\n'.join(x.text or '' for x in s.findall('.//a:t',A)) for s in slides]
        native_tables={number:len(slide.findall('.//a:tbl',A)) for number,slide in enumerate(slides,1) if slide.findall('.//a:tbl',A)}
        if native_tables!={6:1,7:1,9:1,10:1,12:1,14:2,15:1,17:1}:
            raise ValueError('Unexpected or duplicated native result tables: '+str(native_tables))
        def slide_rows(number):
            return [[''.join(t.text or '' for t in c.findall('.//a:t',A)) for c in row.findall('./a:tc',A)]
                    for row in slides[number-1].findall('.//a:tr',A)]
        aliases={'GradientBoosting':'HistGB','LogisticRegression':'Logistic Reg.','TabTransformer':'TabTransf.'}
        for number,names in [(6,['XGBoost','GradientBoosting','RandomForest','SVM','DenseMLP','LogisticRegression']),
                             (9,['MLP','ResidualMLP','CNN1D','TabTransformer','Autoencoder'])]:
            rows=slide_rows(number)
            for name in names:
                r=next(r for r in replay['metrics'] if r['model']==name)
                expected=[aliases.get(name,name),*[f"{r[k]:.4f}" for k in ['precision','recall','f1','pr_auc']]]
                if expected not in rows:raise ValueError('Legacy slide row mismatch: '+name)
        for name in ['RandomForest','XGBoost','GradientBoosting','MLP','ResidualMLP','CNN1D']:
            expected=[aliases.get(name,name),*[f"{float(next(r for r in shared if r['scenario']==s and r['model']==name)['f1']):.4f}" for s in ['baseline','intake','no_amount','temporal']]]
            if expected not in slide_rows(10):raise ValueError('Regime slide row mismatch: '+name)
        for regime in modern['results']:
            a=regime['seed_ensemble']['test']['f1'];b=regime['reference_random_forest']['f1']
            ci=regime['paired_ensemble_minus_reference']['intervals']['delta_f1']
            expected=[regime['scenario'],f'{b:.4f}',f'{a:.4f}',f'{a-b:.4f}',f'[{ci[0]:.4f}, {ci[1]:.4f}]']
            if expected not in slide_rows(15):raise ValueError('Paired comparison slide row mismatch')
        if any(f'{i} / 18' not in texts[i-1] for i in range(2,19)):raise ValueError('Slide folio mismatch')
        for i in range(2,19):
            if f'ppt/notesSlides/notesSlide{i}.xml' not in z.namelist():raise ValueError('Missing slide notes')
        modern_rows=[]
        for row in slides[11].findall('.//a:tr',A):
            modern_rows.append([''.join(t.text or '' for t in c.findall('.//a:t',A)) for c in row.findall('./a:tc',A)])
        for regime in modern['results']:
            for label,m in [(str(s['seed']),s['test']) for s in regime['seed_results']]+[('Mean',regime['seed_ensemble']['test'])]:
                if [regime['scenario'],label,f"{m['f1']:.4f}",f"{m['ap']:.4f}"] not in modern_rows:
                    raise ValueError('Modern slide row mismatch')
        for value in ['state-of-the-art superiority','external insurer','0.8684','173 passed']:
            if value not in '\n'.join(texts):raise ValueError('Missing slide evidence: '+value)
        for forbidden in ['0.004 ms','Platt logistic calibration','10-page IEEE','SIU subpoena','HIPAA & False Claims']:
            if forbidden in '\n'.join(texts):raise ValueError('Stale slide claim: '+forbidden)
        for value in ['23 official public observations',f"{public['ppp_reference']['value']:.6f}",'0.7882','0.1601','46/50','31/50']:
            if value not in texts[17]:raise ValueError('Missing public-evidence slide value: '+value)
        tls=read('tls_transport_check.json')
        if tls['status']!='passed' or len(tls['checks'])!=8 or not all(c['passed'] for c in tls['checks']):
            raise ValueError('Completed HTTPS evidence required')
        if 'Eight loopback HTTPS checks passed' not in word_text or '8 TLS' not in texts[16]:
            raise ValueError('Report or slide omits the current HTTPS checks')
        ai=read('ai_functionality_check.json')
        if ai['status']!='passed' or '792' not in word_text or '792 scores' not in texts[16]:
            raise ValueError('Report or slide omits verified AI functionality')
        major=read('major_agent_evaluation.json')
        if major['status']!='passed' or major['cohort']['cases']!=675:
            raise ValueError('Major-agent study required')
        for value in ['Major-Project Evidence Investigator','275','216','0.27027']:
            if value not in word_text:raise ValueError('Report omits major-agent evidence: '+value)
        for value in ['675','275','0.2703','256 / 675','Accept 72','Partial 17']:
            if value not in texts[13]:raise ValueError('Major-agent slide evidence missing: '+value)
        for key,label in [('model_only','Model only'),('full','Full policy'),('without_cost_proxy','No cost proxy'),('without_rules','No rules'),('without_uncertainty','No uncertainty')]:
            row=publication['analysis']['cohorts']['test']['policies'][key]
            if [label,str(row['referrals']),str(row['matrix'][0][1]),f"{row['f1']:.4f}"] not in slide_rows(14):raise ValueError('Matched policy slide row differs: '+key)
        if ['3 coherent','72','Accept 72'] not in slide_rows(14):raise ValueError('Accepted-corruption blind spot missing')
    previews=OUT/'deliverables/previews/defense'
    manifest=json.loads((previews/'manifest.json').read_text())
    if manifest['pages']!=18 or manifest['sha256']!=digest(deck):raise ValueError('Slide preview manifest is stale')
    required=[report,pdf,deck,previews/'manifest.json',*[previews/f'{i}.png' for i in range(1,19)]]
    if any(not p.is_file() for p in required):raise ValueError('Missing report, deck or preview')
    evidence=['workbook_replay_current.json','research_verification.json','modern_baseline.json','modern_verification.json',
              'research_audit.json','research_supplement_verification.json','capacity_final.json','tls_transport_check.json','ai_functionality_check.json','claim_intelligence_check.json','major_agent_evaluation.json','major_browser_check.json','publication_study.json','publication_study_verification.json','publication_browser_check.json']
    receipt=dict(status='passed' if args.reviewed else 'needs_visual_review',verified_at_utc=datetime.now(timezone.utc).isoformat(),
      report_pages=pages,report_tables=len(word.findall('.//w:tbl',W)),defense_slides=18,
      native_table_slides=[i+1 for i,s in enumerate(slides) if s.findall('.//a:tbl',A)],
      replay_rows_matched=len(replay['metrics']),shared_report_rows_matched=16,modern_rows_matched=8,
      legacy_slide_rows_matched=11,shared_slide_rows_matched=6,paired_slide_rows_matched=2,
      all_pages_and_slides_visually_reviewed=args.reviewed,
      public_sensitivity_sha256=digest(public_path),
      publication_study_sha256=digest(publication_path),publication_policy_rows_matched=8,
      evidence={n:digest(OUT/'results'/n) for n in evidence},
      files={p.relative_to(ROOT).as_posix():dict(sha256=digest(p),bytes=p.stat().st_size) for p in required})
    (OUT/'results/report_presentation_verification.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:receipt[k] for k in ['status','report_pages','report_tables','defense_slides','native_table_slides','replay_rows_matched','modern_rows_matched']},indent=2))


if __name__=='__main__':main()
