"""Check canonical paper content, Word tables, rendered geometry and mirror hashes.

Run after exporting the Word companion to PDF. --reviewed records that a human
or the authoring agent has inspected every rendered page; it never does the
visual review automatically.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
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
