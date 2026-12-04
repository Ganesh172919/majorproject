"""Portal fault injection, including raw logits and explanation replacement queries."""
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import torch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Approch-1'))
from src.inference_integrity import InferenceIntegrityError, classifier_scores
from src.agentic_engine import _score_intake_features
from src.xai import explain_single_claim


def probabilities(value):
    return SimpleNamespace(classes_=np.array([0,1]),predict_proba=lambda _:value)


class PortalInferenceIntegrityTests(unittest.TestCase):
    def test_classifier_contract_checks_every_batch_row(self):
        for output in ([[.4,.6],[np.nan,.7]], [[.4,.6],[2.,-1.]], [[.4,.6]], [[.4,.6],[.2,.2]]):
            with self.assertRaises(InferenceIntegrityError):
                classifier_scores(probabilities(output),np.zeros((2,29)))
        model=probabilities([[.4,.6]])
        model.classes_=np.array([1,0])
        with self.assertRaises(InferenceIntegrityError):classifier_scores(model,np.zeros((1,29)))

    def test_invalid_margins_and_missing_interface_cannot_invent_half_score(self):
        for margin in ([np.inf],[-np.inf],[np.nan],[1,2]):
            model=SimpleNamespace(classes_=np.array([0,1]),decision_function=lambda _:margin)
            with self.assertRaises(InferenceIntegrityError):classifier_scores(model,np.zeros((1,29)))
        with self.assertRaises(InferenceIntegrityError):
            classifier_scores(SimpleNamespace(classes_=np.array([0,1])),np.zeros((1,29)))

    def test_intake_neural_nonfinite_logit_is_not_normal_evidence(self):
        class Neural(torch.nn.Module):
            def forward(self,_):return torch.tensor([float('inf')])
        resources={'thresholds':{},'ml_models':{'RandomForest':probabilities([[.9,.1]])},'dl_models':{'MLP':Neural()}}
        with self.assertRaises(InferenceIntegrityError):
            _score_intake_features(resources,np.zeros((1,28),dtype=np.float32),False)

    def test_explanation_rejects_bad_replacement_query_even_when_original_is_valid(self):
        model=probabilities([[.4,.6],[.9,.1],[np.nan,np.nan],[.6,.4]])
        with self.assertRaises(InferenceIntegrityError):
            explain_single_claim(np.ones(2),['Amount','Age'],np.zeros(2),model)

    def test_directional_explanation_matches_independent_known_score_changes(self):
        class LinearProbability:
            classes_=np.array([0,1])
            def predict_proba(self,features):
                score=.1+.2*features[:,0]+.3*features[:,1]
                return np.column_stack([1-score,score])
        result=explain_single_claim(np.ones(2),['Amount','Age'],np.zeros(2),LinearProbability())
        values={r['feature']:r for r in result['all_attributions']}
        self.assertEqual(result['score'],.6)
        self.assertEqual(result['baseline_score'],.1)
        self.assertEqual(values['Amount']['impact_score'],.2)
        self.assertEqual(values['Amount']['replacement_score'],.4)
        self.assertEqual(values['Age']['impact_score'],.3)
        self.assertFalse(result['is_causal'])
        self.assertFalse(result['is_additive'])

    def test_portal_http_failure_has_no_score_or_verdict_and_ties_remain_flagged(self):
        from fastapi.testclient import TestClient
        from webapp import app as portal
        from src import database as db
        claim=dict(ClaimAmount=1250.,ClaimDate='2024-03-15',PatientAge=45,PatientGender='F',ProviderSpecialty='Cardiology',
                   PatientIncome=65000.,PatientMaritalStatus='Married',PatientEmploymentStatus='Employed',
                   ClaimType='Routine',ClaimSubmissionMethod='Online',Cluster=0)
        bad=probabilities([[0,np.inf]])
        resources={'models':{'RandomForest':bad},'preprocessor':object()}
        with tempfile.TemporaryDirectory() as directory,patch.object(db,'DATABASE_PATH',str(Path(directory)/'fixture.db')):
            db.init_db()
            with patch.object(portal,'require_user',return_value={'id':1}),patch.object(portal,'get_loaded_resources',return_value=resources), \
                 patch.object(portal,'transform_single_claim',return_value=np.zeros((1,29))):
                response=TestClient(portal.app).post('/api/simulate',json=claim)
            self.assertEqual(response.status_code,503)
            self.assertEqual(set(response.json()),{'detail'})
            self.assertNotIn('consensus_risk',response.text)
        rows=portal.score_baseline_models({'RandomForest':probabilities([[.5,.5]])},np.zeros((1,29)))
        self.assertEqual(rows['RandomForest']['verdict'],'Fraud')


if __name__=='__main__':unittest.main(verbosity=2)
