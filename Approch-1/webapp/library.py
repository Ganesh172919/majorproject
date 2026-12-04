"""In-site previews of the project files. Paths come from the fixed catalog."""

from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from src.pdf_runtime import execute as pdf_execute
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, Response

ROOT = Path(__file__).resolve().parents[2]
DELIVERABLES = ROOT / 'submission/deliverables'
PRESENTATION = DELIVERABLES / 'Defense_Presentation.pptx'
SLIDES = DELIVERABLES / 'previews/defense'
CATALOG = {
    'paper': ('IEEE research paper', 'pdf', DELIVERABLES / 'IEEE_RESEARCH_PAPER.pdf'),
    'mini-project-report': ('Historical Mini Project Report', 'pdf', DELIVERABLES / 'MINI_PROJECT_REPORT.pdf'),
    'presentation': ('Defense presentation', 'slides', PRESENTATION),
    'report': ('Project report PDF', 'pdf', DELIVERABLES / 'PROJECT_REPORT.pdf'),
    'technical': ('Technical report', 'pdf', DELIVERABLES / 'TECHNICAL_REPORT.pdf'),
    'report-word': ('Project report Word document', 'word', DELIVERABLES / 'Project_Report.docx'),
    'paper-word': ('Research draft Word document', 'word', DELIVERABLES / 'Research_Paper.docx'),
    'viva': ('Viva questions', 'text', DELIVERABLES / 'VIVA_VOCE_PREPARATION_GUIDE.md'),
    'logbook': ('Project logbook', 'text', DELIVERABLES / 'PROJECT_LOGBOOK.md'),
    'improvements': ('Improvements and verification', 'text', DELIVERABLES / 'IMPROVEMENTS.md'),
    'research-audit': ('Research audit (shortcut, CV, calibration, conformal, cost, fairness)', 'text',
                       DELIVERABLES / 'RESEARCH_AUDIT.md'),
    'latex': ('IEEE LaTeX source', 'source', ROOT / 'Approch-1/paper/ieee_paper.tex'),
    'statement': ('Project statement', 'pdf', ROOT / 'Medical_Insurance_Claim_Fraud_Detection_Project_Statement.pdf'),
}
router = APIRouter(prefix='/api/library', tags=['submission library'])


def document(key):
    entry = CATALOG.get(key)
    if not entry or not entry[2].is_file():
        raise HTTPException(404, 'Document is unavailable')
    return entry


@lru_cache(maxsize=4)
def fingerprint(path, modified, size):
    return sha256(path.read_bytes()).hexdigest()


def slide_count(source):
    try:
        info = json.loads((SLIDES / 'manifest.json').read_text(encoding='utf-8'))
        stat = source.stat()
        count = int(info['pages'])
        if (0 < count <= 100 and info['sha256'] == fingerprint(source, stat.st_mtime_ns, stat.st_size)
                and all((SLIDES / f'{number}.png').is_file() for number in range(1, count + 1))):
            return count
    except (OSError, ValueError, KeyError, TypeError):
        pass
    raise HTTPException(503, 'Slides need a preview of the current PowerPoint file')


def word_blocks(path):
    blocks = []
    for element in Document(path).iter_inner_content():
        if isinstance(element, Paragraph) and element.text.strip():
            style = element.style.name if element.style else ''
            blocks.append({'kind': 'heading' if style.startswith(('Title', 'Heading')) else 'paragraph',
                           'text': element.text})
        elif isinstance(element, Table):
            blocks.append({'kind': 'table', 'rows': [[cell.text for cell in row.cells] for row in element.rows]})
    return blocks


@router.get('/{key}')
def preview_metadata(key: str):
    title, kind, path = document(key)
    info = {'title': title, 'kind': kind}
    if kind == 'pdf':
        return pdf_metadata(title, path)
    elif kind == 'slides':
        info['pages'] = slide_count(path)
    elif kind == 'word':
        info['blocks'] = word_blocks(path)
    else:
        info['text'] = path.read_text(encoding='utf-8')
    return info


def pdf_metadata(title, path):
    try:
        return {'title':title,'kind':'pdf',**pdf_execute('metadata',str(path))}
    except RuntimeError as exc:
        raise HTTPException(503,str(exc)) from exc


@lru_cache(maxsize=24)
def raster_page(path, modified, number):
    return render_pdf_page(path, number)


def render_pdf_page(path, number):
    try:
        return pdf_execute('page',str(path),number)
    except IndexError as exc:
        raise HTTPException(404,'Page is outside this document') from exc
    except RuntimeError as exc:
        raise HTTPException(503,str(exc)) from exc


def pdf_page_response(path, number, private=False):
    image = render_pdf_page(path, number) if private else raster_page(path, path.stat().st_mtime_ns, number)
    return Response(image, media_type='image/png',
                    headers={'Cache-Control': 'private, no-store' if private else 'no-cache'})


@router.get('/{key}/page/{number}')
def preview_page(key: str, number: int):
    _, kind, path = document(key)
    if kind == 'slides' and 1 <= number <= slide_count(path):
        return FileResponse(SLIDES / f'{number}.png', media_type='image/png')
    if kind == 'pdf':
        return pdf_page_response(path, number)
    raise HTTPException(404, 'Page is outside this document')
