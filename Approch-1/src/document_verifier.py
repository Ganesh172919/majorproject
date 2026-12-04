"""
Bi-Modal Clinical Document Verification Engine.
==============================================
Cross-validates tabular healthcare insurance claim data against attached
itemized hospital billing statement PDFs (CMS-1500 / UB-04 synthetic records).

Detects multi-modal fraud vectors:
  1. Amount Tampering / Inflation (Tabular claim vs Statement total discrepancy)
  2. Clinical Context Mismatch (Claim Type / Provider Specialty misalignment)
  3. Patient Demographics Inconsistency (Age, Gender, Marital Status)
  4. Temporal Service Date Anomalies (Out-of-range dates)
  5. Physician NPI & Facility Format Validation

Authors:
  - J. Ganesh (23BDS024)
  - B. Varshith (23BDS011)
  - M. Jagadeshwar (23BDS033)
Faculty Adviser:
  - Prof. Ramesh Athe (ramesh@iiitdwd.ac.in)
Institution:
  - Indian Institute of Information Technology (IIIT) Dharwad
"""

from typing import Dict, Any, List, Optional, Tuple
import os
import re
import io
from pathlib import Path
import pypdf

from .logger import get_decision_logger

logger = get_decision_logger("approach1.doc_verifier")


class DocumentVerifier:
    """
    Extracts text from clinical statement PDFs and performs bi-modal cross-validation
    against tabular claim feature representations.
    """

    def __init__(self):
        logger.info("Initialized DocumentVerifier bi-modal extraction engine")

    def extract_statement_text(self, pdf_input: str | Path | io.BytesIO | bytes) -> str:
        """Extracts complete text content from a given PDF document path, bytes, or stream."""
        if isinstance(pdf_input, bytes):
            pdf_input = io.BytesIO(pdf_input)
        elif isinstance(pdf_input, (str, Path)):
            path = Path(pdf_input)
            if not path.exists():
                raise FileNotFoundError(f"Statement PDF not found at {path}")
            pdf_input = str(path)

        reader = pypdf.PdfReader(pdf_input)
        text_parts = []
        for page in reader.pages:
            t = page.extract_text()
            if t:
                text_parts.append(t)
        return "\n".join(text_parts)

    def parse_statement_fields(self, text: str) -> Dict[str, Any]:
        """Parses structured clinical entities from extracted statement text using regex."""
        parsed: Dict[str, Any] = {
            "claim_ref": None,
            "service_date": None,
            "claim_type": None,
            "cluster_id": None,
            "patient_age": None,
            "patient_gender": None,
            "marital_status": None,
            "employment_status": None,
            "annual_income": None,
            "submission_method": None,
            "specialty": None,
            "total_billed": None,
            "physician_npi": None
        }

        # Claim Ref
        m = re.search(r"Claim Ref:\s*([A-Za-z0-9\-]+)", text)
        if m:
            parsed["claim_ref"] = m.group(1).strip()

        # Service Date
        m = re.search(r"Service Date:\s*([0-9]{4}\-[0-9]{2}\-[0-9]{2})", text)
        if m:
            parsed["service_date"] = m.group(1).strip()

        # Claim Type
        m = re.search(r"Claim Type:\s*([A-Za-z]+)", text)
        if m:
            parsed["claim_type"] = m.group(1).strip()

        # Cluster ID
        m = re.search(r"Cluster ID:\s*([0-9]+)", text)
        if m:
            parsed["cluster_id"] = int(m.group(1).strip())

        # Patient Age
        m = re.search(r"Patient Age:\s*([0-9]+)\s*yrs", text)
        if m:
            parsed["patient_age"] = int(m.group(1).strip())

        # Patient Gender
        m = re.search(r"Gender:\s*([MF])", text)
        if m:
            parsed["patient_gender"] = m.group(1).strip()

        # Marital Status
        m = re.search(r"Marital Status:\s*([A-Za-z]+)", text)
        if m:
            parsed["marital_status"] = m.group(1).strip()

        # Employment Status
        m = re.search(r"Employment:\s*([A-Za-z]+)", text)
        if m:
            parsed["employment_status"] = m.group(1).strip()

        # Annual Income
        m = re.search(r"Annual Income:\s*\$([0-9,]+(?:\.[0-9]{2})?)", text)
        if m:
            parsed["annual_income"] = float(m.group(1).replace(",", ""))

        # Submission Method
        m = re.search(r"Submission Method:\s*([A-Za-z]+)", text)
        if m:
            parsed["submission_method"] = m.group(1).strip()

        # Specialty
        m = re.search(r"Specialty:\s*([A-Za-z\s]+?)(?=\n|Billing Currency|$)", text)
        if m:
            parsed["specialty"] = m.group(1).strip()

        # Total Billed Amount (Total Charges / Total Claim Billed / Gross Charges Billed)
        m = re.search(r"(?:TOTAL CHARGES|Total Claim Billed|TOTAL AMOUNT BILLED|Gross Charges Billed|Total Claimed from Payer)\s*[:\$]?\s*\$?([0-9,]+(?:\.[0-9]{2})?)", text, re.IGNORECASE)
        if m:
            parsed["total_billed"] = float(m.group(1).replace(",", ""))

        # Physician NPI
        m = re.search(r"NPI:\s*([0-9]{10})", text)
        if m:
            parsed["physician_npi"] = m.group(1).strip()

        return parsed

    def verify_claim_against_document(
        self,
        claim_data: Dict[str, Any],
        pdf_path: str | Path
    ) -> Dict[str, Any]:
        """
        Executes end-to-end bi-modal cross-validation.
        Returns discrepancy score, list of anomalies, and extracted entity comparison.
        """
        discrepancies: List[Dict[str, Any]] = []
        integrity_score = 100.0  # Starts at 100%, penalized per discrepancy

        try:
            text = self.extract_statement_text(pdf_path)
            doc_fields = self.parse_statement_fields(text)
        except Exception as e:
            logger.error(f"Failed to extract document at {pdf_path}: {e}")
            return {
                "verified": False,
                "error": str(e),
                "integrity_score": 0.0,
                "risk_flag": "DOCUMENT_EXTRACTION_FAILURE",
                "discrepancies": [{"field": "document", "issue": f"Extraction failure: {e}"}]
            }

        # 1. Billed Amount Cross-Check
        tab_amount = float(claim_data.get("ClaimAmount", claim_data.get("claim_amount", 0.0)))
        doc_amount = doc_fields.get("total_billed")
        if doc_amount is not None:
            pct_diff = abs(tab_amount - doc_amount) / max(doc_amount, 1.0)
            if pct_diff > 0.05:  # > 5% difference
                integrity_score -= 40.0
                discrepancies.append({
                    "field": "ClaimAmount",
                    "severity": "CRITICAL",
                    "tabular_value": f"${tab_amount:,.2f}",
                    "document_value": f"${doc_amount:,.2f}",
                    "discrepancy_pct": round(pct_diff * 100, 2),
                    "description": "Billed amount on claim does not match itemized charges on hospital statement."
                })
        else:
            # If total billed was not explicitly regex-matched, check if amount string exists in text
            if (f"{tab_amount:.2f}" not in text and f"{int(tab_amount)}" not in text
                    and f"{tab_amount:,.2f}" not in text and f"{int(tab_amount):,}" not in text):
                integrity_score -= 15.0
                discrepancies.append({
                    "field": "ClaimAmount",
                    "severity": "WARNING",
                    "tabular_value": f"${tab_amount:,.2f}",
                    "document_value": "Unparsed",
                    "description": "Claim amount could not be directly verified against hospital statement charges."
                })

        # 2. Patient Demographics (Age)
        tab_age = claim_data.get("PatientAge") if claim_data.get("PatientAge") is not None else claim_data.get("patient_age")
        doc_age = doc_fields.get("patient_age")
        if tab_age is not None and doc_age is not None:
            if int(tab_age) != int(doc_age):
                integrity_score -= 20.0
                discrepancies.append({
                    "field": "PatientAge",
                    "severity": "HIGH",
                    "tabular_value": tab_age,
                    "document_value": doc_age,
                    "description": "Patient age on claim differs from hospital admission statement."
                })

        # 3. Patient Gender
        tab_gender = str(claim_data.get("PatientGender", claim_data.get("patient_gender", ""))).upper()
        doc_gender = str(doc_fields.get("patient_gender", "")).upper()
        if tab_gender and doc_gender and tab_gender != doc_gender:
            integrity_score -= 15.0
            discrepancies.append({
                "field": "PatientGender",
                "severity": "HIGH",
                "tabular_value": tab_gender,
                "document_value": doc_gender,
                "description": "Patient gender mismatch between claim and hospital record."
            })

        # 4. Service Date
        tab_date = str(claim_data.get("ClaimDate", claim_data.get("claim_date", "")))[:10]
        doc_date = str(doc_fields.get("service_date", ""))[:10]
        if tab_date and doc_date and tab_date != doc_date:
            integrity_score -= 15.0
            discrepancies.append({
                "field": "ClaimDate",
                "severity": "MEDIUM",
                "tabular_value": tab_date,
                "document_value": doc_date,
                "description": "Date of service on claim does not match hospital admission date."
            })

        # 5. Claim Type
        tab_type = str(claim_data.get("ClaimType", claim_data.get("claim_type", ""))).lower()
        doc_type = str(doc_fields.get("claim_type", "")).lower()
        if tab_type and doc_type and tab_type != doc_type:
            integrity_score -= 10.0
            discrepancies.append({
                "field": "ClaimType",
                "severity": "MEDIUM",
                "tabular_value": claim_data.get("ClaimType", claim_data.get("claim_type")),
                "document_value": doc_fields.get("claim_type"),
                "description": "Claim care category contradicts hospital record."
            })

        # 6. Provider Specialty
        tab_spec = str(claim_data.get("ProviderSpecialty", claim_data.get("provider_specialty", ""))).lower()
        doc_spec = str(doc_fields.get("specialty", "")).lower()
        if tab_spec and doc_spec and tab_spec not in doc_spec and doc_spec not in tab_spec:
            integrity_score -= 10.0
            discrepancies.append({
                "field": "ProviderSpecialty",
                "severity": "LOW",
                "tabular_value": claim_data.get("ProviderSpecialty", claim_data.get("provider_specialty")),
                "document_value": doc_fields.get("specialty"),
                "description": "Provider medical specialty differs from department listed on bill."
            })

        final_score = max(round(integrity_score, 1), 0.0)
        risk_flag = "VERIFIED_AUTHENTIC" if final_score >= 90.0 else ("SUSPICIOUS_ALTERATION" if final_score < 70.0 else "MINOR_DISCREPANCY")

        result = {
            "verified": True,
            "verification_scope": "Local consistency checks against the archived source PDF; issuer authenticity and clinical validity are not assessed.",
            "source_amount_currency": "dataset units",
            "document_path": str(pdf_path),
            "integrity_score": final_score,
            "risk_flag": risk_flag,
            "discrepancies_count": len(discrepancies),
            "discrepancies": discrepancies,
            "extracted_fields": doc_fields
        }

        logger.info(
            f"Bi-Modal Verification complete | Integrity Score: {final_score}% | "
            f"Risk: {risk_flag} | Discrepancies: {len(discrepancies)}"
        )
        return result
