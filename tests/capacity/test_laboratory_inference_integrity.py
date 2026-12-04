"""Portable laboratory and calibration cannot hide corrupt model outputs."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Approch-1'))
sys.path.insert(0,str(ROOT/'submission/scripts'))
from common import scores, ModelOutputError


class LaboratoryIntegrityTests(unittest.TestCase):
    def test_lab_rejects_raw_neural_infinity_and_invalid_classifier_output(self):
        class Corrupt(torch.nn.Module):
            def forward(self,x):return torch.full((len(x),),float('inf'))
        with self.assertRaises(ModelOutputError):scores(Corrupt(),np.zeros((2,28)),True)
        for output in ([[0.,np.nan]],[[2.,-1.]],[['invalid','output']]):
            model=SimpleNamespace(classes_=np.array([0,1]),predict_proba=lambda _:output)
            with self.assertRaises(ModelOutputError):scores(model,np.zeros((1,28)))

    def test_lab_http_returns_503_without_score_when_evidence_is_invalid(self):
        from fastapi.testclient import TestClient
        import serve
        claim=dict(ClaimAmount=1000,ClaimDate='2024-03-15',PatientAge=45,PatientGender='F',PatientIncome=65000,
                   ProviderSpecialty='Cardiology',PatientMaritalStatus='Married',PatientEmploymentStatus='Employed',
                   ClaimType='Routine',ClaimSubmissionMethod='Online')
        prep=SimpleNamespace(transform=lambda _:np.zeros((1,28)))
        with patch.object(serve,'preprocessor',return_value=prep),patch.object(serve,'model',return_value=object()), \
             patch.object(serve,'scores',side_effect=ModelOutputError('private internal detail')):
            response=TestClient(serve.app).post('/api/predict',json={'claim':claim})
        self.assertEqual(response.status_code,503)
        self.assertEqual(set(response.json()),{'detail'})
        self.assertNotIn('private internal detail',response.text)

    def test_calibration_cannot_clip_invalid_raw_evidence_into_valid_probability(self):
        from src.claim_intelligence import _calibrate
        from src.inference_integrity import InferenceIntegrityError
        for value in (float('inf'),float('nan'),-.1,1.1):
            with self.assertRaises(InferenceIntegrityError):_calibrate(np.array([value]),{})
        with self.assertRaises(InferenceIntegrityError):
            _calibrate(np.array([.5]),{'calibration_served':'isotonic','isotonic':{'x':[0,1],'y':[float('nan'),1]}})
        np.testing.assert_array_equal(_calibrate(np.array([0.,1.]),{}),[0.,1.])


if __name__=='__main__':unittest.main(verbosity=2)
