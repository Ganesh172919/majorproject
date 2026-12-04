"""On-demand synthetic INR display copies. Archived source bills are read-only.

The itemisation is an illustrative allocation of the tabular total, not extracted
clinical evidence, an insurer tariff, or a recognised procedure-code catalogue.
"""
from functools import partial
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
import matplotlib

from .atomic_output import filename_token, write_immutable_bytes
from .config import DATABASE_DIR, INR_PER_MODEL_UNIT
from .money import format_inr, units_to_inr

FONT = 'INRDisplaySans'
if FONT not in pdfmetrics.getRegisteredFontNames():
    pdfmetrics.registerFont(TTFont(FONT, str(Path(matplotlib.get_data_path()) / 'fonts/ttf/DejaVuSans.ttf')))


def bill_data(claim, source_path):
    total = units_to_inr(claim.get('claim_amount', 0))
    # Allocate in integer paise so the displayed line totals always add up.
    paise = round(total * 100)
    primary = round(paise * .85)
    rows = [
        {'package_code': 'DEMO-PKG-01', 'description': 'Illustrative primary service allocation',
         'quantity': 1, 'unit_price': primary / 100, 'total': primary / 100},
        {'package_code': 'DEMO-PKG-02', 'description': 'Illustrative ancillary service allocation',
         'quantity': 1, 'unit_price': (paise - primary) / 100, 'total': (paise - primary) / 100},
    ]
    digest = sha256(Path(source_path).read_bytes()).hexdigest()
    return {
        'claim_id': claim['id'], 'claim_reference': claim['claim_reference'],
        'hospital_name': 'Synthetic study hospital', 'patient_name': 'Synthetic study record',
        'hospital_rohini_id': 'DEMO-ONLY (not registered)',
        'doctor_registration_no': 'DEMO-ONLY (not registered)',
        'admission_date': claim.get('claim_date', ''), 'discharge_date': claim.get('claim_date', ''),
        'diagnosis_primary': 'No clinical diagnosis inferred by this display copy', 'icd10_code': 'Not assigned',
        'line_items': rows, 'total_billed': total, 'tamper_hash': digest, 'source_bill_sha256': digest,
        'amount_currency': 'INR', 'inr_per_model_unit': INR_PER_MODEL_UNIT,
        'is_flagged': False, 'synthetic': True,
        'anomaly_notes': [
            'Illustrative allocations of the tabular total; not extracted source line items.',
            'The archived source PDF is unchanged. Its checksum identifies bytes, not issuer authenticity.',
            'The configured INR mapping is a study presentation convention, not a verified exchange rate.',
        ],
    }


def inr_bill(claim, source_path, output_dir=None):
    data = bill_data(claim, source_path)
    identity = sha256((json.dumps(data, sort_keys=True, allow_nan=False) + '-render-v2').encode()).hexdigest()[:16]
    folder = Path(output_dir) if output_dir is not None else DATABASE_DIR / 'benchmark_bills_inr'
    path = folder / f"{filename_token(data['claim_reference'])}-{identity}-INR.pdf"
    if not path.exists():
        buffer = BytesIO()
        normal = ParagraphStyle('INRBody', fontName=FONT, fontSize=9, leading=14, textColor=colors.HexColor('#203044'))
        title = ParagraphStyle('INRTitle', parent=normal, fontSize=20, leading=26, spaceAfter=12)
        small = ParagraphStyle('INRSmall', parent=normal, fontSize=8, leading=12)
        p = lambda value, style=normal: Paragraph(escape(str(value)), style)
        story = [p('Synthetic hospital bill', title), p('RESEARCH DISPLAY COPY - NOT A PAYMENT DOCUMENT'), Spacer(1, 14)]
        for label, value in [
            ('Claim reference', data['claim_reference']), ('Hospital', data['hospital_name']),
            ('ROHINI ID', data['hospital_rohini_id']), ('Doctor registration no.', data['doctor_registration_no']),
            ('Record', data['patient_name']), ('Service date', data['admission_date']),
            ('Billing currency', 'INR (₹)'), ('INR per dataset unit', INR_PER_MODEL_UNIT),
        ]:
            story.append(p(f'{label}: {value}'))
        story.append(Spacer(1, 18))
        table = [[p(x, small) for x in ('Procedure / package code', 'Illustrative allocation', 'Qty', 'Unit price', 'Line total')]]
        for row in data['line_items']:
            table.append([p(row['package_code'], small), p(row['description'], small), p(row['quantity'], small),
                          p(format_inr(row['unit_price']), small), p(format_inr(row['total']), small)])
        table.append(['', p('Total billed', small), '', '', p(format_inr(data['total_billed']), small)])
        grid = Table(table, colWidths=[93, 155, 38, 104, 104], repeatRows=1)
        grid.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#edf2f7')),
            ('BOX', (0, 0), (-1, -1), .5, colors.HexColor('#b8c4d1')),
            ('LINEBELOW', (0, 0), (-1, 0), .5, colors.HexColor('#b8c4d1')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 7),
            ('RIGHTPADDING', (0, 0), (-1, -1), 7), ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.extend([grid, Spacer(1, 20)])
        for note in data['anomaly_notes']:
            story.extend([p(note, small), Spacer(1, 7)])
        story.extend([Spacer(1, 10), p('Archived source PDF SHA-256', small), p(data['source_bill_sha256'], small),
                      Spacer(1, 10), p('Package codes and registration identifiers above are synthetic placeholders.', small)])
        SimpleDocTemplate(buffer, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40,
                          title='Synthetic INR bill', author='Research platform').build(
                              story, canvasmaker=partial(Canvas, invariant=1))
        write_immutable_bytes(path, buffer.getvalue())
    data['inr_pdf_sha256'] = sha256(path.read_bytes()).hexdigest()
    return data, path
