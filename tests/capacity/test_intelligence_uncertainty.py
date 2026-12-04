"""Uncertainty sets and displayed counterfactuals must retain their actual meaning."""
from pathlib import Path
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Approch-1'))
from src.claim_intelligence import _calibrate, conformal_set, counterfactuals, _route, _templates
from src.inference_integrity import InferenceIntegrityError

CLAIM=dict(ClaimAmount=1000.,PatientIncome=85000.01,PatientAge=45,PatientGender='F',
           ProviderSpecialty='Cardiology',PatientMaritalStatus='Married',PatientEmploymentStatus='Employed',
           ClaimType='Routine',ClaimSubmissionMethod='Online',ClaimDate='2024-03-15')


class TwoMoneyColumns:
    def transform(self,frame):return frame[['ClaimAmount','PatientIncome']].to_numpy(dtype=float)


class NarrowThresholdModel:
    classes_=np.array([0,1])
    def predict_proba(self,features):
        income=features[:,1]
        score=np.where((income>4250.00025)&(income<4250.00075),.8,.1)
        return np.column_stack([1-score,score])


class ConstantModel:
    classes_=np.array([0,1])
    def predict_proba(self,features):return np.tile([.9,.1],(len(features),1))


class IntelligenceUncertaintyTests(unittest.TestCase):
    def test_empty_set_is_preserved_and_requires_manual_review(self):
        result=conformal_set(.5,{'conformal':{'alpha':.1,'quantiles':{'0':.1,'1':.1}}})
        self.assertEqual(result['labels'],[])
        self.assertTrue(result['empty'])
        self.assertTrue(result['ambiguous'])
        self.assertFalse(result['filled_from_argmax'])
        route=_route(.5,.9,1.,150.,result,{'fired':[]})
        self.assertEqual(route['route'],'MANUAL_REVIEW')

    def test_missing_parameters_do_not_claim_single_label_evidence(self):
        route=_route(.01,.5,1.,150.,{'available':False},{'fired':[]})
        self.assertEqual(route['route'],'MANUAL_REVIEW')
        self.assertTrue(any('unavailable' in r.lower() for r in route['reasons']))

    def test_isotonic_label_requires_valid_fitted_mapping(self):
        for mapping in (None,{}, {'x':[1,0],'y':[0,1]}, {'x':[0,0],'y':[0,1]},
                        {'x':[0,1],'y':[1,0]}, {'x':[0,1],'y':[0]},
                        {'x':[0,1],'y':[-1,2]}, {'x':[0,1],'y':[0,float('nan')]}):
            with self.subTest(mapping=mapping):
                with self.assertRaises(InferenceIntegrityError):
                    _calibrate(np.array([.5]),{'calibration_served':'isotonic','isotonic':mapping})
        np.testing.assert_allclose(_calibrate(np.array([.25,.75]),
            {'calibration_served':'isotonic','isotonic':{'x':[0,1],'y':[.1,.9]}}),[.3,.7])

    def test_invalid_empirical_set_parameters_are_rejected(self):
        for alpha,quantiles in [(-.1,{'0':.1,'1':.1}),(1.,{'0':.1,'1':.1}),
            (float('nan'),{'0':.1,'1':.1}),(.1,{'0':float('inf'),'1':.1}),
            (.1,{'0':-.1,'1':.1}),(.1,{'0':.1,'1':1.1}),(.1,{'0':.1})]:
            with self.subTest(alpha=alpha,quantiles=quantiles):
                with self.assertRaises(InferenceIntegrityError):
                    conformal_set(.5,{'conformal':{'alpha':alpha,'quantiles':quantiles}})

    def test_rounding_cannot_produce_a_false_counterfactual(self):
        values=counterfactuals(NarrowThresholdModel(),TwoMoneyColumns(),CLAIM,.5,{})
        income=next(r for r in values if r['field']=='PatientIncome')
        # The old unrounded grid has a crossing at 4250.0005. Its displayed
        # value, 4250.00, does not cross. A display-safe search must reject it.
        self.assertFalse(income['found'])

    def test_no_crossing_message_is_limited_to_tested_values(self):
        values=counterfactuals(ConstantModel(),TwoMoneyColumns(),CLAIM,.5,{})
        for result in values:
            self.assertFalse(result['found'])
            self.assertIn('grid',result['detail'].lower())
            self.assertEqual(result['search_points'],401)
            self.assertEqual(result['value_precision'],2)

    def test_raw_score_and_cost_proxy_are_explicit(self):
        uncertainty={'available':False}
        route=_route(.1,.2,100.,150.,uncertainty,{'fired':[]})
        summary,_=_templates(CLAIM,.1,.1,.2,150.,100.,uncertainty,{'fields':[]},[],
            {'fired':[]},{'clauses':[]},route,[],{'calibration_served':'raw'})
        self.assertIn('proxy',' '.join(summary).lower())
        self.assertIn('unvalidated',' '.join(summary).lower())
        high=_route(.9,.2,900.,150.,{'available':True,'ambiguous':False},
                    {'fired':[{'scope':'claim','severity':'HIGH'}]})
        self.assertNotIn('calibrated',' '.join(high['reasons']).lower())

    def test_singleton_and_two_label_sets_keep_exact_membership(self):
        for score,q,expected in [(.05,.2,['Legitimate']),(.95,.2,['Fraud']),(.5,.8,['Legitimate','Fraud'])]:
            result=conformal_set(score,{'conformal':{'alpha':.1,'quantiles':{'0':q,'1':q}}})
            self.assertEqual(result['labels'],expected)
            self.assertFalse(result['filled_from_argmax'])


if __name__=='__main__':unittest.main(verbosity=2)
