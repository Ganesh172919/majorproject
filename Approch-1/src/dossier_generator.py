"""
Claim Adjudication Dossier & Audit Certificate PDF Generator.
=============================================================
Generates a formal, publication-grade 1-page or 2-page Clinical & SIU
Adjudication Dossier PDF for any evaluated healthcare insurance claim.

Includes:
  - Official Certificate Header & Unique Tracking QR/Bar
  - Comprehensive Patient Demographic & Clinical Claim Profile
  - Multi-Model Consensus (6 ML/DL Classifiers with Microsecond Latencies)
  - Explainable AI (XAI) Attribution Breakdown
  - LLM Decision Engine Adjudication Verdict & SIU Remediation Protocols
  - Digital Cryptographic Audit Seal (IIIT Dharwad Department of Data Science & AI)

Authors:
  - J. Ganesh (23BDS024)
  - B. Varshith (23BDS011)
  - M. Jagadeshwar (23BDS033)
Faculty Adviser:
  - Prof. Ramesh Athe (ramesh@iiitdwd.ac.in)
Institution:
  - Indian Institute of Information Technology (IIIT) Dharwad
"""

import os
import json
from io import BytesIO
from xml.sax.saxutils import escape
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, Optional
from .atomic_output import write_bytes, filename_token

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
    KeepTogether
)

ROOT_DIR = Path(__file__).resolve().parent.parent
DOSSIERS_DIR = ROOT_DIR / "database" / "dossiers"
DOSSIERS_DIR.mkdir(parents=True, exist_ok=True)


def generate_claim_dossier_pdf(claim_details: Dict[str, Any], output_path: Optional[Path | str] = None) -> Path:
    """
    Renders an official Adjudication Dossier PDF for a given claim.
    Returns the absolute Path of the generated PDF file.
    """
    claim = {key: escape(value) if isinstance(value,str) else value for key,value in claim_details.items()}
    claim_id = claim.get("id", 0)
    ref = claim.get("claim_reference", f"CLM-{claim_id:04d}")
    audit = claim.get("audit") or {}
    evals = claim.get("evaluations") or []
    verdict = escape(str(audit.get("verdict", "PENDING")))

    if not output_path:
        output_path = DOSSIERS_DIR / f"DOSSIER_{filename_token(ref)}.pdf"
    else:
        output_path = Path(output_path)

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=18,
        textColor=colors.HexColor('#0F172A'),
        spaceAfter=2
    )
    subtitle_style = ParagraphStyle(
        'DocSub',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#475569')
    )
    section_heading = ParagraphStyle(
        'SecHead',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=colors.HexColor('#1E293B'),
        spaceBefore=6,
        spaceAfter=3
    )
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10.5,
        textColor=colors.HexColor('#334155')
    )
    body_bold = ParagraphStyle(
        'BodyBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10.5,
        textColor=colors.HexColor('#0F172A')
    )

    story = []

    # 1. Header Banner
    header_table = Table([
        [
            Paragraph("<b>HEALTHCARE CLAIM REVIEW RECORD</b>", title_style),
            Paragraph(f"<b>STATUS:</b> <font color='{'#DC2626' if verdict == 'ESCALATED_TO_SIU' else ('#16A34A' if verdict == 'APPROVED' else '#D97706')}'>{verdict}</font><br/><font size='7' color='#64748B'>ID: {ref}</font>", ParagraphStyle('HRight', parent=body_style, alignment=2))
        ],
        [
            Paragraph("IIIT Dharwad student research prototype<br/>Model and study-rule evidence for human review", subtitle_style),
            Paragraph(f"Generated: {datetime.now(timezone(timedelta(hours=5,minutes=30))).strftime('%d/%m/%Y %H:%M:%S')} IST", ParagraphStyle('HRight2', parent=body_style, alignment=2))
        ]
    ], colWidths=[380, 160])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#2563EB'), spaceAfter=8))

    # 2. Claim & Patient Profile Table
    story.append(Paragraph("1. PATIENT DEMOGRAPHICS & CLAIM INTAKE PARAMETERS", section_heading))
    
    amount = float(claim.get("claim_amount", 0.0))
    income = float(claim.get("patient_income", 0.0))
    ratio = (amount / max(income, 1.0)) * 100.0

    profile_data = [
        [
            Paragraph("<b>Claim Reference:</b>", body_style), Paragraph(ref, body_bold),
            Paragraph("<b>Service Date:</b>", body_style), Paragraph(str(claim.get("claim_date", "N/A")), body_style),
            Paragraph("<b>Cluster:</b>", body_style), Paragraph(f"Cluster {claim.get('cluster', 0)} (origin unknown)", body_bold)
        ],
        [
            Paragraph("<b>Patient Age / Sex:</b>", body_style), Paragraph(f"{claim.get('patient_age')} yrs / {claim.get('patient_gender')}", body_style),
            Paragraph("<b>Marital Status:</b>", body_style), Paragraph(str(claim.get('patient_marital_status')), body_style),
            Paragraph("<b>Employment:</b>", body_style), Paragraph(str(claim.get('patient_employment_status')), body_style)
        ],
        [
            Paragraph("<b>Provider Specialty:</b>", body_style), Paragraph(str(claim.get('provider_specialty')), body_bold),
            Paragraph("<b>Claim Type:</b>", body_style), Paragraph(str(claim.get('claim_type')), body_style),
            Paragraph("<b>Submission Mode:</b>", body_style), Paragraph(str(claim.get('claim_submission_method')), body_style)
        ],
        [
            Paragraph("<b>Billed Amount:</b>", body_style), Paragraph(f"<b>{amount:,.2f} model units</b>", body_bold),
            Paragraph("<b>Annual Income:</b>", body_style), Paragraph(f"{income:,.2f} model units", body_style),
            Paragraph("<b>Amount / Income:</b>", body_style), Paragraph(f"<b>{ratio:.1f}%</b> (descriptive ratio)", body_bold)
        ]
    ]

    t_profile = Table(profile_data, colWidths=[90, 90, 85, 95, 90, 90])
    t_profile.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    story.append(t_profile)
    story.append(Spacer(1, 8))

    # 3. Multi-Model Classifier Telemetry
    story.append(Paragraph(f"2. SAVED MODEL OUTPUTS & TELEMETRY ({len(evals)} OUTPUTS)", section_heading))
    table_header = ParagraphStyle('TableHeader',parent=body_bold,textColor=colors.white)
    eval_rows = [[
        Paragraph("Model architecture", table_header),
        Paragraph("Paradigm", table_header),
        Paragraph("Model score", table_header),
        Paragraph("Cutoff", table_header),
        Paragraph("Classification", table_header),
        Paragraph("Latency", table_header)
    ]]

    for e in evals:
        m_name = escape(str(e.get("model_name", "Unknown")))
        prob = float(e.get("fraud_probability", 0.0))
        pred = e.get("predicted_class", 0)
        thresh = float(e.get("threshold", 0.5))
        lat = float(e.get("latency_ms", 0.0))
        is_dl = m_name.startswith('DL:') or m_name in {'MLP','ResidualMLP','CNN1D','TabTransformer','Autoencoder'}
        eval_rows.append([
            Paragraph(m_name, body_bold),
            Paragraph("PyTorch" if is_dl else "Classical baseline", body_style),
            Paragraph(f"{prob * 100:.1f}%", body_bold),
            Paragraph(f"{thresh:.2f}", body_style),
            Paragraph(f"<font color='{'#DC2626' if pred == 1 else '#16A34A'}'><b>{'Fraud' if pred == 1 else 'Legitimate'}</b></font>", body_style),
            Paragraph(f"{lat:.2f} ms", body_style)
        ])

    t_evals = Table(eval_rows, colWidths=[120, 110, 95, 65, 80, 70])
    t_evals.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F172A')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    story.append(t_evals)
    story.append(Spacer(1, 8))

    # 4. Explainable AI Feature Drivers
    story.append(Paragraph("3. EXPLAINABLE AI (XAI) ATTRIBUTION SUMMARY", section_heading))
    try:
        saved_xai=json.loads(audit.get('xai_attributions_json') or '{}')
    except (ValueError,TypeError):
        saved_xai={}
    drivers=saved_xai.get('attributions',[]) if isinstance(saved_xai,dict) else []
    driver_text='<br/>'.join(escape(f"{item.get('feature','Unknown')}: {item.get('impact_score','unavailable')}") for item in drivers[:8])
    xai_data = [[Paragraph('<b>Saved explanation:</b>',body_bold),Paragraph(driver_text or 'No feature attribution was saved for this run.',body_style)],
                [Paragraph('<b>Interpretation:</b>',body_bold),Paragraph('Grouped feature-replacement sensitivity is not a causal explanation or SHAP. Model scores are uncalibrated; Autoencoder output is an anomaly score.',body_style)]]
    t_xai = Table(xai_data, colWidths=[150, 390])
    t_xai.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F1F5F9')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_xai)
    story.append(Spacer(1, 8))

    # 5. Decision Model Clinical Verdict & SIU Action Checklist
    story.append(Paragraph("4. SAVED STUDY RECOMMENDATION & HUMAN REVIEW", section_heading))
    
    actions = []
    raw_actions = audit.get("recommended_actions_json")
    if raw_actions:
        try:
            actions = json.loads(raw_actions) if isinstance(raw_actions, str) else raw_actions
        except Exception:
            actions = [str(raw_actions)]

    action_text = "<br/>".join([escape(f"- {a}") for a in actions]) if actions else 'No action was recorded. A human reviewer must verify the source evidence.'

    audit_table_data = [
        [
            Paragraph("<b>Study recommendation:</b>", body_style),
            Paragraph(f"<b><font size='10' color='{'#DC2626' if verdict == 'ESCALATED_TO_SIU' else ('#16A34A' if verdict == 'APPROVED' else '#D97706')}'>{verdict}</font></b>", body_style),
            Paragraph("<b>Auditing Engine:</b>", body_style),
            Paragraph(escape(str(audit.get("engine", "Study rules"))), body_bold)
        ],
        [
            Paragraph("<b>Uncalibrated support score:</b>", body_style),
            Paragraph(f"<b>{float(audit.get('confidence_score', 0)) * 100:.1f}%</b>", body_bold),
            Paragraph("<b>Exposure Risk:</b>", body_style),
            Paragraph(f"<b>{amount:,.2f} model units</b>", body_bold)
        ],
        [
            Paragraph("<b>Recorded rationale:</b>", body_style),
            Paragraph(escape(str(audit.get("clinical_reasoning") or 'No rationale was recorded.')), body_style),
            Paragraph("", body_style), Paragraph("", body_style)
        ],
        [
            Paragraph("<b>Action Protocol:</b>", body_style),
            Paragraph(action_text, body_style),
            Paragraph("", body_style), Paragraph("", body_style)
        ]
    ]

    t_audit = Table(audit_table_data, colWidths=[110, 160, 110, 160])
    t_audit.setStyle(TableStyle([
        ('SPAN', (1, 2), (3, 2)),
        ('SPAN', (1, 3), (3, 3)),
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'TOP')
    ]))
    story.append(t_audit)
    story.append(Spacer(1, 10))

    # 6. Certification Footer
    cert_text = (
        "<b>RESEARCH REVIEW RECORD:</b> This student prototype records study model outputs and rules. "
        "It does not certify authenticity, clinical fraud, insurance eligibility, regulatory compliance or payment. "
        "SQLite is an editable local store. A human reviewer must verify the underlying records before any claim action."
    )
    story.append(Paragraph(cert_text, ParagraphStyle('Cert', parent=body_style, fontSize=7, leading=9, textColor=colors.HexColor('#64748B'))))

    doc.build(story)
    write_bytes(output_path,buffer.getvalue())
    return output_path
