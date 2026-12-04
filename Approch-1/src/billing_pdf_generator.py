"""
Medical Billing Statement PDF Generator for Benchmark Claims.
=============================================================
Generates authentic hospital billing statements (PDF format) for each of the
100 benchmark claims (50 Legitimate, 50 Fraudulent/Anomalous).

Each statement includes:
  - Professional Hospital/Clinic Letterhead with geographic identifiers
  - Patient and Policyholder demographics
  - Attending Physician, NPI, and Specialty taxonomy
  - Itemized CPT/HCPCS procedure codes and ICD-10 diagnostic codes
  - Detailed line-item financial billing breakdown
  - SIU Audit Ground-Truth metadata stamp (for verification)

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
from pathlib import Path
from typing import Dict, Any, List
from fpdf import FPDF
from fpdf.enums import XPos, YPos

HOSPITAL_PROVIDERS = {
    "Cardiology": {
        "name": "Apex Heart & Vascular Institute",
        "address": "742 Medical Center Blvd, Suite 400, Chicago, IL 60611",
        "phone": "(312) 555-0199",
        "physician": "Dr. Aris Thorne, MD, FACC",
        "npi": "1487293810"
    },
    "Pediatrics": {
        "name": "Evergreen Children's Health Center",
        "address": "1200 Lakeview Parkway, Seattle, WA 98101",
        "phone": "(206) 555-0144",
        "physician": "Dr. Maya Lin, MD, FAAP",
        "npi": "1938472619"
    },
    "Orthopedics": {
        "name": "Summit Orthopedic & Spine Surgery",
        "address": "880 Mountain Crest Way, Denver, CO 80202",
        "phone": "(303) 555-0182",
        "physician": "Dr. Robert Vance, MD, FAAOS",
        "npi": "1726354891"
    },
    "Oncology": {
        "name": "St. Jude Comprehensive Oncology Pavilion",
        "address": "500 Hope Valley Road, Boston, MA 02115",
        "phone": "(617) 555-0133",
        "physician": "Dr. Eleanor Vance, MD, PhD",
        "npi": "1827364510"
    },
    "General Practice": {
        "name": "Metro General Community Hospital",
        "address": "350 University Avenue, Philadelphia, PA 19104",
        "phone": "(215) 555-0120",
        "physician": "Dr. Samuel Patel, MD",
        "npi": "1638291045"
    }
}

PROCEDURE_CATALOG = {
    "Cardiology": [
        ("93000", "Electrocardiogram (ECG/EKG) routine 12-lead", 240.0),
        ("93306", "Echocardiography, transthoracic real-time 2D", 1450.0),
        ("93458", "Left heart catheterization with coronary angiogram", 8200.0),
        ("92928", "Percutaneous transcatheter placement of intracoronary stent", 14600.0)
    ],
    "Pediatrics": [
        ("99392", "Preventive medicine evaluation, established patient (age 1-4)", 185.0),
        ("90471", "Immunization administration (first vaccine)", 45.0),
        ("99213", "Office outpatient visit, moderate complexity", 140.0),
        ("87880", "Streptococcus rapid direct optical test", 55.0)
    ],
    "Orthopedics": [
        ("73560", "Radiologic examination, knee; 1 or 2 views", 175.0),
        ("72148", "MRI lumbar spine without contrast", 1850.0),
        ("29881", "Arthroscopy, knee, surgical with meniscectomy", 6400.0),
        ("27447", "Total knee arthroplasty (knee replacement)", 19800.0)
    ],
    "Oncology": [
        ("96413", "Chemotherapy administration, IV infusion technique", 2800.0),
        ("78815", "PET-CT scan whole body with radiopharmaceutical", 4200.0),
        ("88305", "Surgical pathology examination, Level IV", 620.0),
        ("99215", "Office outpatient visit, high complexity medical decision", 280.0)
    ],
    "General Practice": [
        ("99214", "Office visit, established patient, level 4 decision", 195.0),
        ("80053", "Comprehensive metabolic panel (CMP)", 75.0),
        ("85025", "Complete blood count (CBC) with differential", 50.0),
        ("99283", "Emergency department visit, moderate severity", 850.0)
    ]
}


class MedicalBillingPDF(FPDF):
    """Custom FPDF layout for professional healthcare billing statements."""

    def __init__(self, provider_info: Dict[str, str]):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.provider = provider_info
        self.set_auto_page_break(auto=True, margin=15)
        self.set_margins(18, 18, 18)

    def header(self):
        # Hospital Header Banner
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(26, 54, 93)  # Navy
        self.cell(0, 6, self.provider["name"].upper(), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        
        self.set_font("Helvetica", "", 8)
        self.set_text_color(100, 100, 100)
        self.cell(0, 4, f"{self.provider['address']} | Tel: {self.provider['phone']}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.cell(0, 4, f"Attending Physician: {self.provider['physician']} | NPI: {self.provider['npi']}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        self.set_draw_color(200, 215, 235)
        self.set_line_width(0.6)
        self.line(18, self.get_y() + 2, 192, self.get_y() + 2)
        self.ln(6)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "I", 7.5)
        self.set_text_color(130, 130, 130)
        self.cell(
            0, 10,
            "Confidential Healthcare Billing Statement -- For Official Claim Verification & SIU Audit Use Only",
            align="C"
        )


def generate_billing_pdf(claim: Dict[str, Any], output_dir: Path) -> str:
    """
    Generates a single synthetic billing PDF statement for a benchmark claim.

    Parameters:
        claim: Claim dictionary containing demographic, clinical, and financial attributes.
        output_dir: Destination folder to write the PDF file.

    Returns:
        String absolute path of the generated PDF.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    ref = claim.get("claim_reference", "CLM-UNKNOWN")
    from .atomic_output import write_bytes, filename_token
    pdf_path = output_dir / f"BILL_{filename_token(ref)}.pdf"

    spec = claim.get("ProviderSpecialty", "General Practice")
    base_provider = HOSPITAL_PROVIDERS.get(spec, HOSPITAL_PROVIDERS["General Practice"])
    provider = {
        "name": claim.get("hospital_name") or base_provider["name"],
        "address": claim.get("hospital_address") or (
            f"{claim.get('city', 'Dharwad')}, India" if claim.get("hospital_name") else base_provider["address"]
        ),
        "phone": claim.get("hospital_phone") or base_provider["phone"],
        "physician": claim.get("physician_name") or base_provider["physician"],
        "npi": claim.get("provider_npi") or base_provider["npi"],
    }

    pdf = MedicalBillingPDF(provider)
    pdf.add_page()

    # Invoice / Claim Header
    pdf.set_fill_color(245, 248, 252)
    pdf.set_draw_color(210, 225, 240)
    pdf.rect(18, pdf.get_y(), 174, 18, style="DF")
    pdf.set_xy(22, pdf.get_y() + 2.5)

    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(26, 54, 93)
    pdf.cell(90, 5, "ITEMIZED MEDICAL BILLING STATEMENT", new_x=XPos.RIGHT, new_y=YPos.TOP)
    
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(70, 70, 70)
    pdf.cell(78, 5, f"Claim Ref: {ref}", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    pdf.set_xy(22, pdf.get_y() + 1)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(100, 100, 100)
    claim_date = str(claim.get("ClaimDate", "2026-04-15"))
    pdf.cell(90, 4, f"Service Date: {claim_date} | Claim Type: {claim.get('ClaimType', 'Outpatient')}", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(78, 4, f"Cluster ID: {claim.get('Cluster', 0)}", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(7)

    # Patient & Policy Summary Box (Two columns)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(30, 64, 175)
    pdf.cell(87, 5, "PATIENT & SUBSCRIBER INFORMATION", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(87, 5, "SUBMISSION & REIMBURSEMENT DETAILS", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1)

    y_start = pdf.get_y()
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(40, 40, 40)
    
    # Left column: Patient
    patient_name = claim.get("patient_name")
    patient_lines = []
    if patient_name:
        patient_lines.append(f"Patient Name: {patient_name}")
    patient_lines.extend([
        f"Patient Age: {claim.get('PatientAge', 45)} yrs | Gender: {claim.get('PatientGender', 'F')}",
        f"Marital Status: {claim.get('PatientMaritalStatus', 'Married')}",
        f"Employment: {claim.get('PatientEmploymentStatus', 'Employed')}",
        f"Annual Income: ${claim.get('PatientIncome', 50000.0):,.2f}"
    ])
    for line in patient_lines:
        pdf.set_x(18)
        pdf.cell(87, 4.2, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    y_patient = pdf.get_y()

    # Right column: Submission
    pdf.set_xy(105, y_start)
    sub_lines = [
        f"Submission Method: {claim.get('ClaimSubmissionMethod', 'Online')}",
        f"Billing Entity: {provider['name']}",
        f"Specialty: {spec}",
        f"Billing Currency: USD ($)"
    ]
    for line in sub_lines:
        pdf.set_x(105)
        pdf.cell(87, 4.2, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    pdf.set_y(max(y_patient, pdf.get_y()) + 4)

    # Itemized Charges Table
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(30, 64, 175)
    pdf.cell(0, 5, "ITEMIZED CLINICAL PROCEDURES & CODING", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1)

    # Table Header
    pdf.set_fill_color(230, 238, 250)
    pdf.set_draw_color(180, 205, 230)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(26, 54, 93)

    pdf.cell(20, 5.5, "CPT Code", border=1, align="C", fill=True)
    pdf.cell(90, 5.5, "Procedure Description & Diagnostic Details", border=1, align="L", fill=True)
    pdf.cell(16, 5.5, "Units", border=1, align="C", fill=True)
    pdf.cell(24, 5.5, "Unit Charge", border=1, align="R", fill=True)
    pdf.cell(24, 5.5, "Total Billed", border=1, align="R", fill=True)
    pdf.ln()

    # Determine charges and itemization
    claim_amount = float(claim.get("ClaimAmount", 1200.0))
    is_fraud = int(claim.get("ground_truth_label", 0)) == 1
    procedures = PROCEDURE_CATALOG.get(spec, PROCEDURE_CATALOG["General Practice"])

    pdf.set_font("Helvetica", "", 7.8)
    pdf.set_text_color(40, 40, 40)

    # Construct line items scaling to claim_amount
    p1 = procedures[0]
    p2 = procedures[min(1, len(procedures)-1)]
    base_sum = p1[2] + p2[2]
    
    if claim_amount > 10000:
        # High-value procedure
        p_major = procedures[-1]
        line_items = [
            (p_major[0], p_major[1], 1, claim_amount * 0.85, claim_amount * 0.85),
            (p1[0], f"Ancillary: {p1[1]}", 1, claim_amount * 0.15, claim_amount * 0.15)
        ]
    else:
        scale = claim_amount / max(base_sum, 1.0)
        line_items = [
            (p1[0], p1[1], 1, p1[2] * scale, p1[2] * scale),
            (p2[0], p2[1], 1, p2[2] * scale, p2[2] * scale)
        ]

    for item in line_items:
        pdf.cell(20, 5.2, item[0], border=1, align="C")
        pdf.cell(90, 5.2, item[1][:52], border=1, align="L")
        pdf.cell(16, 5.2, str(item[2]), border=1, align="C")
        pdf.cell(24, 5.2, f"${item[3]:,.2f}", border=1, align="R")
        pdf.cell(24, 5.2, f"${item[4]:,.2f}", border=1, align="R")
        pdf.ln()

    pdf.ln(3)

    # Financial Total Summary Box
    pdf.set_x(100)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_fill_color(245, 248, 252)
    pdf.cell(46, 5.5, "Gross Charges Billed:", border=1, align="R", fill=True)
    pdf.cell(46, 5.5, f"${claim_amount:,.2f}", border=1, align="R", fill=True)
    pdf.ln()

    pdf.set_x(100)
    pdf.set_font("Helvetica", "", 8)
    copay = min(claim_amount * 0.10, 250.0)
    pdf.cell(46, 4.8, "Patient Copay / Deductible:", border=1, align="R")
    pdf.cell(46, 4.8, f"-${copay:,.2f}", border=1, align="R")
    pdf.ln()

    pdf.set_x(100)
    pdf.set_font("Helvetica", "B", 8.8)
    pdf.set_text_color(30, 64, 175)
    pdf.cell(46, 5.5, "Total Claimed from Payer:", border=1, align="R", fill=True)
    pdf.cell(46, 5.5, f"${claim_amount - copay:,.2f}", border=1, align="R", fill=True)
    pdf.ln(8)

    # SIU Audit & Research Verification Badge
    y_badge = pdf.get_y()
    pdf.set_fill_color(254, 242, 242) if is_fraud else pdf.set_fill_color(240, 253, 244)
    pdf.set_draw_color(239, 68, 68) if is_fraud else pdf.set_draw_color(34, 197, 94)
    pdf.rect(18, y_badge, 174, 22, style="DF")

    pdf.set_xy(22, y_badge + 2.5)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_text_color(185, 28, 28) if is_fraud else pdf.set_text_color(21, 128, 61)
    status_text = "[ANOMALOUS / FRAUDULENT GROUND-TRUTH TEST CASE]" if is_fraud else "[CONFIRMED LEGITIMATE BENCHMARK TEST CASE]"
    pdf.cell(0, 4.5, f"RESEARCH AUDIT CLASSIFICATION: {status_text}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_xy(22, y_badge + 7.5)
    pdf.set_font("Helvetica", "", 7.5)
    pdf.set_text_color(60, 60, 60)
    fraud_note = (
        "Claim exhibits known healthcare fraud anomalies (elevated billing ratio, unusual specialty-to-procedure "
        "cost variance, or outlier inpatient coding). Seeded for automated SIU stress testing and decision validation."
        if is_fraud else
        "Claim matches standard clinical utilization parameters for the designated specialty. Clean baseline "
        "used for false-positive avoidance testing and automated electronic clearing."
    )
    pdf.multi_cell(166, 3.8, fraud_note)

    write_bytes(pdf_path,bytes(pdf.output()))
    return str(pdf_path)
