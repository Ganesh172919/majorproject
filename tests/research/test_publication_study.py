"""Independent numerical and fault-oracle controls for the publication study."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result);return result
study=module('publication_study','scripts/verify/publication_study.py')
fixture=module('evidence_fixture','tests/major/test_evidence_agent.py')
kernel=sys.modules['app.services.evidence_agent']
verifier=module('publication_verifier','scripts/verify/verify_publication_study.py')


class PublicationStudyTests(unittest.TestCase):
    def test_confusion_counts_and_rates_have_known_values(self):
        result=study.metric([0,0,0,1,1],[0,1,0,0,1])
        self.assertEqual(result['matrix'],[[2,1],[1,1]])
        self.assertEqual(result['precision'],.5);self.assertEqual(result['recall'],.5)
        self.assertEqual(result['f1'],.5);self.assertEqual(result['legitimate_referral_rate'],1/3)
        self.assertEqual(study.metric([0,0,1],[0,0,0])['f1'],0.)

    def test_invalid_metric_inputs_cannot_be_silently_coerced(self):
        for truth,pred in [([],[]),([0,1],[1]),([0,.5],[0,1]),([0,1],[0,2]),([0,float('nan')],[0,1]),([[0,1]],[[1,0]])]:
            with self.subTest(truth=truth,pred=pred),self.assertRaises(ValueError):study.metric(truth,pred)

    def test_paired_identity_has_exact_zero_intervals(self):
        result=study.paired_bootstrap([0,0,1,1],[0,1,1,0],[0,1,1,0],repetitions=100)
        for row in result['effects'].values():self.assertEqual(row,{'difference':0.,'ci95':[0.,0.]})

    def test_paired_legitimate_rate_direction_and_repeatability(self):
        args=([0,0,1,1],[1,0,1,1],[0,0,1,1])
        first=study.paired_bootstrap(*args,repetitions=100,seed=42)
        self.assertEqual(first,study.paired_bootstrap(*args,repetitions=100,seed=42))
        self.assertEqual(first['effects']['legitimate_referral_rate']['difference'],.5)
        self.assertEqual(first['effects']['recall']['difference'],0.)

    def test_balanced_attribution_is_a_real_accepted_blind_spot(self):
        original=fixture.assessment();saved=deepcopy(original)
        changed=study.corrupt('balanced_attribution',original,fixture.CLAIM)
        self.assertNotEqual(changed['treeshap']['fields'],original['treeshap']['fields'])
        self.assertAlmostEqual(sum(x['log_odds'] for x in changed['treeshap']['fields']),sum(x['log_odds'] for x in original['treeshap']['fields']))
        kernel.verify_assessment(changed,fixture.CLAIM)
        self.assertEqual(original,saved)

    def test_coordinated_forgery_passes_self_consistency_but_changes_score(self):
        original=fixture.assessment();changed=study.corrupt('self_consistent_forgery',original,fixture.CLAIM)
        kernel.verify_assessment(changed,fixture.CLAIM)
        self.assertNotEqual(changed['decision_score'],original['decision_score'])
        self.assertEqual(changed['model']['artifact_sha256'],original['model']['artifact_sha256'])

    def test_fault_oracle_distinguishes_partial_rejection_and_unexercised(self):
        claim=fixture.CLAIM;original=fixture.assessment(claim,.9)
        original['counterfactuals'][0].update(found=True,value=100.)
        def actual(candidate):return fixture.assessment(candidate,.1 if candidate['ClaimAmount']==100. else .9)
        result=study.fault_study([(claim,original)],actual,kernel)
        get=lambda fault,checker:next(r for r in result['rows'] if r['fault']==fault and r['checker']==checker)
        self.assertEqual(get('optional_timeout','full_agent')['outcomes'],{'partial_unverified':1})
        self.assertEqual(get('false_crossing','full_agent')['outcomes'],{'partial_unverified':1})
        self.assertEqual(get('recheck_lineage_change','full_agent')['outcomes'],{'rejected':1})
        self.assertEqual(get('optional_timeout','arithmetic_gate')['outcomes'],{'not_exercised':1})
        self.assertEqual(get('same_id_clause_substitution','full_agent')['eligible_cases'],0)

    def test_bad_clean_control_invalidates_the_study(self):
        original=fixture.assessment();original['model']['feature_count']=29
        with self.assertRaisesRegex(ValueError,'Clean controls failed'):
            study.fault_study([(fixture.CLAIM,original)],lambda claim:fixture.assessment(claim),kernel)

    def test_independent_verifier_rejects_changed_metrics_and_denominators(self):
        analysis=json.loads((ROOT/'submission/results/publication_study.json').read_text())['analysis']
        self.assertEqual(verifier.verify_analysis(analysis)['cohort_cases'],1350)
        for change in [lambda a:a['cohorts']['test']['policies']['model_only'].update(f1=.123),
                       lambda a:a['fault_study']['rows'][0].update(eligible_cases=23),
                       lambda a:a['cohorts']['test']['policies'].pop('model_only')]:
            modified=deepcopy(analysis);change(modified)
            with self.assertRaises(ValueError):verifier.verify_analysis(modified)


if __name__=='__main__':unittest.main()
