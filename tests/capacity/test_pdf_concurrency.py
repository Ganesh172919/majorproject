"""Atomic generated files and isolated PyMuPDF rendering with fabricated data."""
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from io import BytesIO
import json
import multiprocessing
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Approch-1'))
from pypdf import PdfReader
from src import atomic_output, pdf_runtime
from src.dossier_generator import generate_claim_dossier_pdf

OUT=ROOT/'.build/india-capacity/pdf-checks'
FIXTURE=dict(id=1,claim_reference='FIXTURE-REVIEW-001',claim_amount=1250.,patient_income=65000.,patient_age=45,
    patient_gender='F',claim_date='2024-03-15',patient_marital_status='Married',patient_employment_status='Employed',
    provider_specialty='Cardiology',claim_type='Routine',claim_submission_method='Online',cluster=0,
    evaluations=[dict(model_name=name,fraud_probability=.12,predicted_class=0,threshold=.5,latency_ms=12) for name in
        ['LogisticRegression','RandomForest','XGBoost','SVM','GradientBoosting','DenseMLP','DL:MLP','DL:ResidualMLP','DL:CNN1D','DL:TabTransformer','DL:Autoencoder']],
    audit=dict(verdict='APPROVED',engine='Fixture local study rules',confidence_score=.12,
        clinical_reasoning='Fabricated verification record. A human reviewer must check original evidence.',
        recommended_actions_json=json.dumps(['Check the source bill; this is a test.']),
        xai_attributions_json=json.dumps({'attributions':[{'feature':'ClaimAmount','impact_score':-.02}]})))


def write_shared(path):
    generate_claim_dossier_pdf(FIXTURE,Path(path))
    return True


class PdfConcurrency(unittest.TestCase):
    def test_atomic_generation_survives_twelve_concurrent_writers(self):
        OUT.mkdir(parents=True,exist_ok=True)
        path=OUT/'review-record.pdf'
        with ProcessPoolExecutor(3,mp_context=multiprocessing.get_context('spawn')) as pool:
            completed=list(pool.map(write_shared,[str(path)]*12))
        self.assertTrue(all(completed))
        text='\n'.join(page.extract_text() for page in PdfReader(BytesIO(path.read_bytes())).pages)
        self.assertIn('HEALTHCARE CLAIM REVIEW RECORD',text)
        self.assertIn('RESEARCH REVIEW RECORD',text)
        self.assertNotIn('OFFICIAL AUDIT CERTIFICATION',text)
        self.assertNotIn('empirical fraud threshold',text)
        self.assertFalse(list(OUT.glob('*.tmp')))

    def test_failed_replacement_preserves_existing_file(self):
        OUT.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=OUT) as directory:
            path=Path(directory)/'owned-fixture.bin';path.write_bytes(b'original')
            with patch.object(atomic_output.os,'replace',side_effect=PermissionError('Fixture: reader holds file')):
                with self.assertRaises(PermissionError):atomic_output.write_bytes(path,b'new')
            self.assertEqual(path.read_bytes(),b'original')
            self.assertEqual(len(list(Path(directory).iterdir())),1)

    def test_renderer_isolated_and_rejects_invalid_pages(self):
        OUT.mkdir(parents=True,exist_ok=True)
        path=generate_claim_dossier_pdf(FIXTURE,OUT/'render-fixture.pdf')
        try:
            # Two requests fit the documented admission bound, including a cold
            # worker start. Overload rejection is checked separately below.
            with ThreadPoolExecutor(2) as pool:
                result=list(pool.map(lambda _:pdf_runtime.execute('metadata',str(path)),range(2)))
            self.assertTrue(all(row['pages']>=1 for row in result))
            self.assertTrue(pdf_runtime.execute('page',str(path),1).startswith(b'\x89PNG'))
            with self.assertRaises(IndexError):pdf_runtime.execute('page',str(path),999)
            with self.assertRaises(ValueError):pdf_runtime.execute('forensics',b'invalid PDF',10)
        finally:pdf_runtime.shutdown()

    def test_two_occupied_slots_reject_overload_without_starting_a_worker(self):
        acquired=0
        try:
            for _ in range(2):
                self.assertTrue(pdf_runtime._slots.acquire(blocking=False));acquired+=1
            with patch.object(pdf_runtime.multiprocessing,'get_context') as start:
                with self.assertRaisesRegex(RuntimeError,'PDF renderer busy'):
                    pdf_runtime.execute('metadata',b'not-read-while-busy')
                start.assert_not_called()
        finally:
            for _ in range(acquired):pdf_runtime._slots.release()
        # Both original permits, and no extra permit, are available afterwards.
        self.assertTrue(pdf_runtime._slots.acquire(blocking=False))
        self.assertTrue(pdf_runtime._slots.acquire(blocking=False))
        try:self.assertFalse(pdf_runtime._slots.acquire(blocking=False))
        finally:
            pdf_runtime._slots.release();pdf_runtime._slots.release()

    def test_untrusted_report_text_is_literal(self):
        OUT.mkdir(parents=True,exist_ok=True)
        fixture={**FIXTURE,'audit':{**FIXTURE['audit'],'clinical_reasoning':'<img src="missing-private-fixture.png"/> & literal text'}}
        path=generate_claim_dossier_pdf(fixture,OUT/'literal-text.pdf')
        text=' '.join(p.extract_text() for p in PdfReader(BytesIO(path.read_bytes())).pages)
        self.assertIn('<img src="missing-private-fixture.png"/>',text)


if __name__=='__main__':unittest.main(verbosity=2)
