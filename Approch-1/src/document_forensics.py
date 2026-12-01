"""Document intelligence and forensics for uploaded claim documents.

Pipeline for one uploaded file (PDF, PNG or JPEG, at most 10 MB):

1. Type sniffing by magic bytes and SHA-256 fingerprint.
2. Text: the PDF text layer (PyMuPDF). Scanned PDFs and images have no text
   layer; with the uploader's explicit consent the page image is sent to a
   vision-language model (Gemini ``generateContent`` with a JSON schema).
   Without consent or network the report says so instead of guessing.
3. Field extraction: totals, dates, ICD-10 and CPT codes, demographics and
   itemized lines, each with its source.
4. Consistency: line items against totals, document against claim (amount
   within 5 %, date, age, gender, claim type, specialty).
5. Forensic signals: incremental PDF saves, modification after creation,
   editing software in metadata, active content, font mixing, JPEG error-level
   analysis, and near-duplicate detection with a 64-bit difference hash (dHash).
   Only hashes are stored, never the document.

The benchmark bills print a ground-truth banner ("RESEARCH AUDIT
CLASSIFICATION"). That line is removed before extraction so the label can
never reach a feature, rule or explanation.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import requests

from .config import GEMINI_BASE_URL, GEMINI_KEY_POOL, GEMINI_MODEL
from .database import get_connection
from .logger import get_logger

logger = get_logger("approach1.document_forensics")

MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 30
DUPLICATE_HAMMING = 6
EDITING_TOOLS = re.compile(r"photoshop|gimp|canva|pdfescape|sejda|ilovepdf|smallpdf|pdf-xchange|nitro|phantompdf|"
                           r"inkscape|pixlr|paint\.net|affinity", re.I)
LABEL_BANNER = re.compile(r"^.*RESEARCH AUDIT CLASSIFICATION.*$|^.*GROUND[- ]TRUTH.*$|^.*Seeded for automated SIU.*$",
                          re.I | re.M)
MONEY = r"[$₹]?\s?(?:Rs\.?\s?)?(-?[0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]{2})|-?[0-9]+\.[0-9]{2})"
ICD10 = re.compile(r"\b([A-TV-Z][0-9][0-9A-Z]\.[0-9A-Z]{1,4})\b")
CPT = re.compile(r"(?m)^\s*([0-9]{5})\s*$|\bCPT[:\s#]*([0-9]{5})\b")
VLM_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "document_type": {"type": "STRING"},
        "patient_age": {"type": "INTEGER", "nullable": True},
        "patient_gender": {"type": "STRING", "nullable": True},
        "service_date": {"type": "STRING", "nullable": True},
        "claim_type": {"type": "STRING", "nullable": True},
        "specialty": {"type": "STRING", "nullable": True},
        "total_billed": {"type": "NUMBER", "nullable": True},
        "net_claimed": {"type": "NUMBER", "nullable": True},
        "diagnosis_codes": {"type": "ARRAY", "items": {"type": "STRING"}},
        "line_items": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
            "code": {"type": "STRING"}, "description": {"type": "STRING"},
            "quantity": {"type": "NUMBER"}, "unit_charge": {"type": "NUMBER"}, "total": {"type": "NUMBER"}}}},
        "legibility": {"type": "STRING"},
    },
    "required": ["document_type", "diagnosis_codes", "line_items", "legibility"],
}


# --------------------------------------------------------------------------- storage
@contextmanager
def _db():
    """Connection that commits on success and is always closed."""
    with closing(get_connection()) as conn, conn:
        yield conn


def _ensure_table() -> None:
    with _db() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS document_fingerprints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            sha256 TEXT NOT NULL,
            dhash TEXT,
            kind TEXT NOT NULL,
            total_amount REAL,
            claim_reference TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_docfp_sha ON document_fingerprints(sha256)")


def _hamming(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def find_duplicates(sha: str, dhash: Optional[str], user_id: Optional[int]) -> List[Dict[str, Any]]:
    """Earlier uploads with the same bytes or a near-identical first page.

    Another account's match is reported without its claim reference.
    """
    _ensure_table()
    with _db() as conn:
        rows = [dict(r) for r in conn.execute(
            "SELECT id, user_id, sha256, dhash, kind, total_amount, claim_reference, created_at "
            "FROM document_fingerprints ORDER BY id DESC LIMIT 5000")]
    matches = []
    for row in rows:
        exact = row["sha256"] == sha
        distance = _hamming(dhash, row["dhash"]) if dhash and row.get("dhash") else None
        if exact or (distance is not None and distance <= DUPLICATE_HAMMING):
            own = user_id is not None and row["user_id"] == user_id
            matches.append({"match": "identical bytes" if exact else f"visually near-identical (dHash distance {distance})",
                            "seen_at": row["created_at"], "same_account": own,
                            "claim_reference": row["claim_reference"] if own else None})
    return matches[:5]


def remember(sha: str, dhash: Optional[str], kind: str, total: Optional[float], user_id: Optional[int],
             claim_reference: Optional[str]) -> None:
    _ensure_table()
    with _db() as conn:
        exists = conn.execute("SELECT 1 FROM document_fingerprints WHERE sha256 = ? AND IFNULL(user_id, -1) = IFNULL(?, -1)",
                              (sha, user_id)).fetchone()
        if not exists:
            conn.execute("INSERT INTO document_fingerprints (user_id, sha256, dhash, kind, total_amount, claim_reference) "
                         "VALUES (?, ?, ?, ?, ?, ?)", (user_id, sha, dhash, kind, total, claim_reference))


# --------------------------------------------------------------------------- image helpers
def dhash_image(image) -> str:
    """64-bit difference hash: robust to rescaling and recompression."""
    small = image.convert("L").resize((9, 8))
    pixels = list(small.getdata())
    bits = 0
    for row in range(8):
        for col in range(8):
            left, right = pixels[row * 9 + col], pixels[row * 9 + col + 1]
            bits = (bits << 1) | (1 if left > right else 0)
    return f"{bits:016x}"


def error_level(image) -> Dict[str, float]:
    """JPEG error-level analysis (Krawetz, 2007): residual after re-saving at quality 90.

    A weak, informational signal: edited regions often recompress differently.
    """
    from PIL import Image, ImageChops

    buffer = io.BytesIO()
    rgb = image.convert("RGB")
    rgb.save(buffer, "JPEG", quality=90)
    resaved = Image.open(io.BytesIO(buffer.getvalue()))
    diff = ImageChops.difference(rgb, resaved).convert("L")
    histogram = diff.histogram()
    total = sum(histogram) or 1
    mean = sum(i * c for i, c in enumerate(histogram)) / total
    high = sum(histogram[40:]) / total
    return {"ela_mean": round(mean, 3), "ela_high_fraction": round(high, 5)}


# --------------------------------------------------------------------------- extraction
def _money(text: str) -> Optional[float]:
    try:
        return float(text.replace(",", ""))
    except (TypeError, ValueError):
        return None


def _labelled_amount(text: str, labels: str) -> Optional[float]:
    match = re.search(rf"(?:{labels})\s*[:\-]?\s*{MONEY}", text, re.I)
    return _money(match.group(1)) if match else None


def _parse_date(value: str) -> Optional[str]:
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %B %Y", "%d %b %Y", "%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def extract_fields(text: str) -> Dict[str, Any]:
    """Structured fields from document text. Every field records how it was found."""
    clean = LABEL_BANNER.sub("", text)
    fields: Dict[str, Any] = {}
    sources: Dict[str, str] = {}

    def put(name, value, how):
        if value is not None and value != "":
            fields[name] = value
            sources[name] = how

    gross = _labelled_amount(clean, r"Gross Charges Billed|Gross Total|Total Charges|Grand Total|Total Amount Billed|Bill Total")
    net = _labelled_amount(clean, r"Total Claimed from Payer|Net Payable|Amount Due|Balance Due|Total Claim Billed|Net Amount")
    put("total_billed", gross, "labelled total")
    put("net_claimed", net, "labelled net amount")
    match = re.search(r"(?:Service Date|Date of Service|Admission Date|Bill Date|Date)\s*[:\-]\s*([0-9]{4}-[0-9]{2}-[0-9]{2}|"
                      r"[0-9]{1,2}[/-][0-9]{1,2}[/-][0-9]{4}|[0-9]{1,2} [A-Za-z]+ [0-9]{4}|[A-Za-z]+ [0-9]{1,2}, [0-9]{4})", clean, re.I)
    if match:
        put("service_date", _parse_date(match.group(1)), "labelled date")
    match = re.search(r"(?:Patient Age|Age)\s*[:\-]?\s*([0-9]{1,3})\s*(?:yrs|years|y/o|yo|Y)\b", clean, re.I)
    put("patient_age", int(match.group(1)) if match else None, "labelled age")
    match = re.search(r"(?:Gender|Sex)\s*[:\-]\s*(Male|Female|M|F)\b", clean, re.I)
    if match:
        put("patient_gender", match.group(1)[0].upper(), "labelled gender")
    match = re.search(r"Claim Type\s*[:\-]\s*(Emergency|Inpatient|Outpatient|Routine)", clean, re.I)
    put("claim_type", match.group(1).title() if match else None, "labelled claim type")
    match = re.search(r"Specialty\s*[:\-]\s*(Cardiology|General Practice|Neurology|Orthopedics|Pediatrics|Oncology)", clean, re.I)
    put("specialty", match.group(1).title() if match else None, "labelled specialty")
    match = re.search(r"Claim Ref\s*[:\-]\s*([A-Za-z0-9\-]+)", clean)
    put("claim_reference", match.group(1) if match else None, "labelled reference")
    match = re.search(r"NPI\s*[:\-]?\s*([0-9]{10})\b", clean)
    put("provider_npi", match.group(1) if match else None, "labelled NPI")
    icd = sorted(set(ICD10.findall(clean)))
    put("diagnosis_codes", icd or None, "ICD-10 pattern")
    items = parse_line_items(clean)
    put("line_items", items or None, "itemized table")
    cpts = sorted({item["code"] for item in items if item.get("code")} |
                  {a or b for a, b in CPT.findall(clean) if (a or b)})
    put("procedure_codes", cpts or None, "CPT pattern")
    return {"fields": fields, "sources": sources, "label_banner_removed": bool(LABEL_BANNER.search(text))}


def parse_line_items(text: str) -> List[Dict[str, Any]]:
    """Itemized lines in either one-line ``code desc qty unit total`` or the stacked layout of the benchmark bills."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    items: List[Dict[str, Any]] = []
    single = re.compile(rf"^([0-9]{{5}})\s+(.+?)\s+([0-9]+)\s+{MONEY}\s+{MONEY}$")
    i = 0
    while i < len(lines):
        match = single.match(lines[i])
        if match:
            items.append({"code": match.group(1), "description": match.group(2), "quantity": int(match.group(3)),
                          "unit_charge": _money(match.group(4)), "total": _money(match.group(5))})
            i += 1
            continue
        if re.fullmatch(r"[0-9]{5}", lines[i]) and i + 4 < len(lines):
            qty, unit, total = lines[i + 2], lines[i + 3], lines[i + 4]
            unit_m, total_m = re.fullmatch(MONEY, unit), re.fullmatch(MONEY, total)
            if re.fullmatch(r"[0-9]+", qty) and unit_m and total_m:
                items.append({"code": lines[i], "description": lines[i + 1], "quantity": int(qty),
                              "unit_charge": _money(unit_m.group(1)), "total": _money(total_m.group(1))})
                i += 5
                continue
        i += 1
    return items


# --------------------------------------------------------------------------- consistency
def consistency_checks(fields: Dict[str, Any], claim: Optional[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    checks: List[Dict[str, Any]] = []
    facts: Dict[str, Any] = {}
    items = fields.get("line_items") or []
    if items:
        bad_lines = [item for item in items if item["unit_charge"] is not None and item["total"] is not None
                     and abs(item["quantity"] * item["unit_charge"] - item["total"]) > 0.02]
        line_sum = round(sum(item["total"] or 0 for item in items), 2)
        gross = fields.get("total_billed")
        sum_ok = gross is None or abs(line_sum - gross) <= max(0.01 * gross, 0.05)
        checks.append({"check": "Line items add up", "status": "PASS" if sum_ok and not bad_lines else "FAIL",
                       "detail": f"{len(items)} lines sum to {line_sum:,.2f}" + (f"; stated total {gross:,.2f}" if gross else "")
                       + (f"; {len(bad_lines)} line(s) where quantity × unit ≠ total" if bad_lines else "")})
        facts["doc_line_items_mismatch"] = not (sum_ok and not bad_lines)
    if not claim:
        return checks, facts
    amount = float(claim.get("ClaimAmount") or 0)
    candidates = [v for v in (fields.get("net_claimed"), fields.get("total_billed")) if v]
    if candidates and amount > 0:
        best = min(candidates, key=lambda v: abs(v - amount))
        ratio = abs(best - amount) / max(best, 1.0)
        facts["doc_amount_difference_ratio"] = round(ratio, 4)
        checks.append({"check": "Claimed amount matches bill", "status": "PASS" if ratio <= 0.05 else "FAIL",
                       "detail": f"claim {amount:,.2f} vs bill {best:,.2f} ({ratio * 100:.1f}% difference; limit 5%, POL-6.3)"})
    elif amount > 0:
        checks.append({"check": "Claimed amount matches bill", "status": "UNVERIFIED", "detail": "No total found in the document"})
    comparisons = (("service_date", "ClaimDate", lambda d, c: d == str(c)[:10]),
                   ("patient_age", "PatientAge", lambda d, c: int(d) == int(c)),
                   ("patient_gender", "PatientGender", lambda d, c: str(d).upper()[:1] == str(c).upper()[:1]),
                   ("claim_type", "ClaimType", lambda d, c: str(d).lower() == str(c).lower()),
                   ("specialty", "ProviderSpecialty", lambda d, c: str(d).lower() == str(c).lower()))
    mismatches = 0
    for doc_key, claim_key, same in comparisons:
        if doc_key in fields and claim.get(claim_key) not in (None, ""):
            ok = same(fields[doc_key], claim[claim_key])
            mismatches += 0 if ok else 1
            checks.append({"check": f"{claim_key} matches", "status": "PASS" if ok else "FAIL",
                           "detail": f"claim {claim[claim_key]} vs document {fields[doc_key]}"})
    facts["doc_field_mismatches"] = mismatches
    return checks, facts


# --------------------------------------------------------------------------- VLM
def vlm_extract(content: bytes, mime: str, timeout: float = 25.0) -> Dict[str, Any]:
    """Ask Gemini to read a scanned bill and return JSON matching ``VLM_SCHEMA``."""
    if not GEMINI_KEY_POOL:
        return {"status": "unavailable", "reason": "no Gemini API key configured"}
    base = GEMINI_BASE_URL.rstrip("/").removesuffix("/openai")
    model = os.getenv("DOCUMENT_VLM_MODEL", GEMINI_MODEL)
    body = {
        "systemInstruction": {"parts": [{"text": "You read medical bills for an insurance reviewer. Extract only what is "
                                                  "printed. Use null when a field is absent. Do not infer fraud."}]},
        "contents": [{"role": "user", "parts": [
            {"inline_data": {"mime_type": mime, "data": base64.b64encode(content).decode("ascii")}},
            {"text": "Extract the bill fields. Amounts as numbers without currency symbols. Dates as YYYY-MM-DD."}]}],
        "generationConfig": {"responseMimeType": "application/json", "responseSchema": VLM_SCHEMA,
                             "temperature": 0.0, "maxOutputTokens": 2048},
    }
    reasons = []
    for key in GEMINI_KEY_POOL[:2]:
        try:
            response = requests.post(f"{base}/models/{model}:generateContent", headers={"x-goog-api-key": key},
                                     json=body, timeout=timeout, allow_redirects=False)
            if response.status_code != 200:
                reasons.append(f"HTTP {response.status_code}")
                if response.status_code not in (401, 403):
                    break
                continue
            parts = response.json()["candidates"][0]["content"]["parts"]
            data = json.loads("".join(p.get("text", "") for p in parts if not p.get("thought")))
            return {"status": "ok", "model": model, "data": data}
        except requests.RequestException:
            reasons.append("network request failed")
            break
        except (KeyError, IndexError, ValueError, TypeError):
            reasons.append("invalid model response")
            break
    return {"status": "failed", "model": model, "reason": "; ".join(reasons) or "no response"}


def _fields_from_vlm(data: Dict[str, Any]) -> Dict[str, Any]:
    fields: Dict[str, Any] = {}
    for key in ("patient_age", "patient_gender", "service_date", "claim_type", "specialty", "total_billed", "net_claimed"):
        if data.get(key) not in (None, ""):
            fields[key] = data[key]
    if data.get("diagnosis_codes"):
        fields["diagnosis_codes"] = [c for c in data["diagnosis_codes"] if isinstance(c, str)][:20]
    items = []
    for item in (data.get("line_items") or [])[:60]:
        try:
            items.append({"code": str(item.get("code", "")), "description": str(item.get("description", ""))[:200],
                          "quantity": int(float(item.get("quantity", 1))), "unit_charge": float(item.get("unit_charge")),
                          "total": float(item.get("total"))})
        except (TypeError, ValueError):
            continue
    if items:
        fields["line_items"] = items
    return fields


# --------------------------------------------------------------------------- main entry
def sniff(content: bytes) -> Optional[Tuple[str, str]]:
    if content.startswith(b"%PDF-"):
        return "pdf", "application/pdf"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", "image/png"
    if content.startswith(b"\xff\xd8\xff"):
        return "jpeg", "image/jpeg"
    return None


def analyze_document(content: bytes, claim: Optional[Dict[str, Any]] = None, *, user_id: Optional[int] = None,
                     allow_cloud_vlm: bool = False, remember_fingerprint: bool = True,
                     claim_reference: Optional[str] = None) -> Dict[str, Any]:
    if len(content) > MAX_BYTES:
        raise ValueError("Document must be at most 10 MB")
    kind = sniff(content)
    if kind is None:
        raise ValueError("Upload a PDF, PNG or JPEG document")
    kind, mime = kind
    sha = hashlib.sha256(content).hexdigest()
    signals: List[Dict[str, Any]] = []
    text, pages, metadata, preview_hash = "", 0, {}, None
    from PIL import Image

    if kind == "pdf":
        import pymupdf
        try:
            pdf = pymupdf.open(stream=content, filetype="pdf")
        except Exception as exc:  # malformed upload
            raise ValueError("The PDF could not be opened") from exc
        with pdf:
            if pdf.needs_pass:
                raise ValueError("Encrypted PDFs cannot be analysed; upload an unprotected copy")
            pages = len(pdf)
            metadata = {k: v for k, v in (pdf.metadata or {}).items() if v}
            fonts = set()
            for page in list(pdf)[:MAX_PAGES]:
                text += page.get_text() + "\n"
                fonts.update(font[3] for font in page.get_fonts())
            if pages:
                pix = pdf[0].get_pixmap(matrix=pymupdf.Matrix(0.6, 0.6), alpha=False)
                preview = Image.open(io.BytesIO(pix.tobytes("png")))
                preview_hash = dhash_image(preview)
            image_only = len(text.strip()) < 40
        saves = content.count(b"%%EOF")
        if saves > 1:
            signals.append({"signal": "Incremental saves", "severity": "MEDIUM",
                            "detail": f"The file was saved {saves - 1} more time(s) after it was first written."})
        created, modified = metadata.get("creationDate", ""), metadata.get("modDate", "")
        if created and modified and created[:16] != modified[:16]:
            signals.append({"signal": "Modified after creation", "severity": "MEDIUM",
                            "detail": f"Created {created[2:16]}, modified {modified[2:16]}."})
        tool = " ".join(str(metadata.get(k, "")) for k in ("producer", "creator"))
        if EDITING_TOOLS.search(tool):
            signals.append({"signal": "Editing software in metadata", "severity": "MEDIUM", "detail": tool.strip()[:120]})
        if re.search(rb"/JavaScript|/JS\s|/Launch|/EmbeddedFile", content):
            signals.append({"signal": "Active or embedded content", "severity": "HIGH",
                            "detail": "The PDF contains JavaScript, a launch action or an embedded file."})
        if len(fonts) > 6:
            signals.append({"signal": "Many fonts", "severity": "LOW",
                            "detail": f"{len(fonts)} different fonts; pasted text often brings its own font."})
    else:
        try:
            image = Image.open(io.BytesIO(content))
            image.load()
        except Exception as exc:
            raise ValueError("The image could not be opened") from exc
        pages, image_only = 1, True
        preview_hash = dhash_image(image)
        exif = image.getexif() if hasattr(image, "getexif") else {}
        software = str(exif.get(305, "")) if exif else ""
        if software:
            metadata["software"] = software[:120]
        if exif and exif.get(306):
            metadata["datetime"] = str(exif.get(306))
        if EDITING_TOOLS.search(software):
            signals.append({"signal": "Editing software in metadata", "severity": "MEDIUM", "detail": software[:120]})
        if kind == "jpeg":
            metadata["error_level_analysis"] = error_level(image)
        metadata["dimensions"] = f"{image.width}x{image.height}"

    extraction = extract_fields(text) if text.strip() else {"fields": {}, "sources": {}, "label_banner_removed": False}
    vlm = None
    if image_only:
        if allow_cloud_vlm:
            vlm = vlm_extract(content, mime)
            if vlm.get("status") == "ok":
                vlm_fields = _fields_from_vlm(vlm["data"])
                extraction["fields"].update(vlm_fields)
                extraction["sources"].update({key: f"vision-language model ({vlm['model']})" for key in vlm_fields})
        else:
            vlm = {"status": "not_requested",
                   "reason": "No text layer. Tick 'Allow cloud reading' to send this page to the vision-language model."}

    checks, facts = consistency_checks(extraction["fields"], claim)
    duplicates = find_duplicates(sha, preview_hash, user_id)
    if duplicates:
        signals.append({"signal": "Duplicate document", "severity": "HIGH",
                        "detail": f"Matches {len(duplicates)} earlier upload(s): {duplicates[0]['match']}."})
    facts["doc_duplicate"] = bool(duplicates)
    facts["doc_tamper_signal_count"] = sum(s["signal"] in {"Incremental saves", "Modified after creation",
                                                            "Editing software in metadata", "Active or embedded content",
                                                            "Many fonts"} for s in signals)
    failed = sum(c["status"] == "FAIL" for c in checks)
    high = sum(s["severity"] == "HIGH" for s in signals)
    medium = sum(s["severity"] == "MEDIUM" for s in signals)
    integrity = max(0, 100 - 30 * high - 12 * medium - 15 * failed)
    if remember_fingerprint:
        remember(sha, preview_hash, kind, extraction["fields"].get("total_billed"), user_id, claim_reference)
    verdict = ("CONSISTENT" if integrity >= 85 and not image_only else
               "NEEDS_READING" if image_only and not extraction["fields"] else
               "REVIEW" if integrity >= 55 else "SUSPECT")
    return {
        "kind": kind, "sha256": sha, "dhash": preview_hash, "pages": pages, "bytes": len(content),
        "text_layer": not image_only, "metadata": metadata,
        "extracted": extraction["fields"], "field_sources": extraction["sources"],
        "label_banner_removed": extraction.get("label_banner_removed", False),
        "vlm": vlm, "checks": checks, "signals": signals, "duplicates": duplicates,
        "facts": facts, "integrity_score": integrity, "verdict": verdict,
        "stored": "SHA-256 and dHash only" if remember_fingerprint else "nothing",
        "analysed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
