import hashlib,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Approch-1'))
from src.decision_binding import decision_request_binding,CLAIM_FIELDS

class DecisionBindingTests(unittest.TestCase):
    def setUp(self):self.claim={key:1 for key in CLAIM_FIELDS}
    def test_binding_covers_every_consumed_field_and_selected_options(self):
        base=decision_request_binding(self.claim,{})
        self.assertEqual(base['sha256'],hashlib.sha256(base['canonical_request'].encode()).hexdigest())
        for key in CLAIM_FIELDS:
            self.assertNotEqual(base['sha256'],decision_request_binding({**self.claim,key:2},{})['sha256'])
        for key,value in [('decision_provider','heuristic'),('decision_model_id','free-control'),('decision_focus','disagreement'),
                          ('decision_evidence_scope','investigation'),('decision_allow_backup',True),('agent_reasoning','gemini'),('claim_id',2)]:
            self.assertNotEqual(base['sha256'],decision_request_binding(self.claim,{key:value})['sha256'])
    def test_keys_identifiers_outcomes_and_metadata_are_never_echoed(self):
        result=decision_request_binding({**self.claim,'ClaimStatus':'private-outcome','india_metadata':{'name':'private-name'}},
          {'custom_openrouter_key':'private-key','user_id':999,'reviewer_note':'private-note'})
        for private in ['private-outcome','private-name','private-key','private-note','user_id']:
            self.assertNotIn(private,result['canonical_request'])
        self.assertEqual(set(json.loads(result['canonical_request'])['claim']),set(CLAIM_FIELDS))
    def test_missing_or_nonfinite_claim_cannot_be_bound(self):
        with self.assertRaises(KeyError):decision_request_binding({}, {})
        with self.assertRaises(ValueError):decision_request_binding({**self.claim,'ClaimAmount':float('nan')},{})
if __name__=='__main__':unittest.main()
