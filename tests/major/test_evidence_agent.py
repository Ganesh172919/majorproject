"""Fault injection for the major project's independently bounded agent service."""
from copy import deepcopy
from pathlib import Path
import hashlib,json,math,os,sys,unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Approach-3-Agentic-AI'))
from app.services.evidence_agent import EvidenceInvestigator,EvidenceError,AuthenticationRequired,FIELDS,canonical,verify_assessment,resolve_pointer
from app.api.evidence import portal_origins
from app.main import app
from fastapi.testclient import TestClient

CLAIM=dict(ClaimAmount=1000.,PatientIncome=65000.,PatientAge=45,PatientGender='F',PatientMaritalStatus='Married',
    PatientEmploymentStatus='Employed',ProviderSpecialty='Cardiology',ClaimType='Routine',ClaimSubmissionMethod='Online',ClaimDate='2024-03-15')


def assessment(claim=CLAIM,p=.1):
    margin=round(math.log(p/(1-p)),4)
    labels=['Legitimate'] if p<=.2 else ['Fraud'] if p>=.8 else []
    return dict(claim=deepcopy(claim),requires_human_review=True,score_is_validated_probability=False,
        decision_score=p,raw_decision_score=p,decision_threshold=.5,probability=round(p,6),raw_probability=round(p,6),model_flag=p>=.5,
        model={'feature_count':28,'calibration_served':'raw','artifact_sha256':{'XGBoost.joblib':'a'*64,'preprocessor.joblib':'b'*64},'audit_sha256':'c'*64},
        treeshap={'base_log_odds':margin,'margin_log_odds':margin,'additivity_error':0.,
                 'fields':[{'field':field,'label':field,'log_odds':0.,'direction':'neutral'} for field in sorted(FIELDS)]},
        conformal={'available':True,'coverage_guarantee':False,'filled_from_argmax':False,'alpha':.1,
                   'quantiles':{'0':.2,'1':.2},'labels':labels,'empty':not labels,'ambiguous':len(labels)!=1},
        route={'route':'ROUTINE_REVIEW' if p<.2 else 'MANUAL_REVIEW'},policy_evidence={'clauses':[]},rules={'fired':[]},
        counterfactuals=[{'field':field,'found':False,'search_points':401,'value_precision':2} for field in ('ClaimAmount','PatientIncome')])


class MajorEvidenceTests(unittest.TestCase):
    def test_singleton_handoff_and_full_payload_digest(self):
        result=EvidenceInvestigator(lambda c,t:assessment(c)).run(CLAIM)
        self.assertEqual(result['budget']['tool_calls'],1)
        self.assertEqual(result['status'],'verified')
        self.assertTrue(result['recommendation']['requires_human_review'])
        payload={k:v for k,v in result.items() if k!='proof'}
        self.assertEqual(result['proof']['canonical_payload'],canonical(payload))
        self.assertEqual(result['proof']['sha256'],hashlib.sha256(canonical(payload).encode()).hexdigest())
        for r in result['reasoning']:
            for ref in r['evidence_refs']:resolve_pointer(result['evidence'],ref)

    def test_reflection_rechecks_displayed_value_with_model(self):
        def tool(c,t):
            row=assessment(c,.1 if c['ClaimAmount']==100. else .9)
            row['counterfactuals'][0].update(found=True,value=100.)
            return row
        result=EvidenceInvestigator(tool).run(CLAIM)
        self.assertEqual(result['budget']['tool_calls'],2)
        self.assertEqual(result['verification']['counterfactuals_verified'],1)

    def test_false_crossing_is_never_presented_as_verified(self):
        def tool(c,t):
            row=assessment(c,.9);row['counterfactuals'][0].update(found=True,value=100.)
            return row
        result=EvidenceInvestigator(tool).run(CLAIM)
        self.assertEqual(result['status'],'partial')
        self.assertEqual(result['verification']['counterfactuals_verified'],0)
        self.assertNotEqual(result['recommendation']['route'],'ROUTINE_REVIEW')

    def test_source_change_aborts_investigation(self):
        calls=[]
        def tool(c,t):
            row=assessment(c,.1 if calls else .9);row['counterfactuals'][0].update(found=True,value=100.)
            if calls:row['model']['audit_sha256']='d'*64
            calls.append(1);return row
        with self.assertRaises(EvidenceError):EvidenceInvestigator(tool).run(CLAIM)

    def test_invalid_scores_or_threshold_decisions_are_rejected(self):
        for key,value in [('decision_score',float('nan')),('raw_decision_score',float('inf')),('decision_threshold',-1),
                          ('model_flag',True),('score_is_validated_probability',True),('probability',.5)]:
            row=assessment();row[key]=value
            with self.subTest(key=key),self.assertRaises(EvidenceError):verify_assessment(row,CLAIM)

    def test_invalid_artifact_or_feature_contract_is_rejected(self):
        for modify in [lambda r:r['model'].update(feature_count=29),lambda r:r['model'].update(artifact_sha256={}),
                       lambda r:r['model'].update(audit_sha256=None)]:
            row=assessment();modify(row)
            with self.assertRaises(EvidenceError):verify_assessment(row,CLAIM)

    def test_corrupt_attributions_or_margin_are_rejected(self):
        for modify in [lambda r:r['treeshap'].update(base_log_odds=0),
                       lambda r:r['treeshap']['fields'][0].update(field='ClaimStatus'),
                       lambda r:r['treeshap'].update(margin_log_odds=0),
                       lambda r:r['treeshap'].update(additivity_error=.01)]:
            row=assessment();modify(row)
            with self.assertRaises(EvidenceError):verify_assessment(row,CLAIM)

    def test_empty_sets_are_preserved_and_require_review(self):
        row=assessment(p=.5)
        result=EvidenceInvestigator(lambda c,t:row).run(CLAIM)
        self.assertEqual(result['evidence']['assessment']['conformal']['labels'],[])
        self.assertEqual(result['recommendation']['route'],'MANUAL_REVIEW')
        row['conformal'].update(labels=['Fraud'],filled_from_argmax=True)
        with self.assertRaises(EvidenceError):verify_assessment(row,CLAIM)

    def test_unavailable_policy_reference_is_rejected(self):
        row=assessment();row['rules']['fired']=[{'id':'R01','severity':'HIGH','policy_refs':['POL-9.9']}]
        with self.assertRaises(EvidenceError):verify_assessment(row,CLAIM)

    def test_claim_binding_and_tool_mutation_are_rejected(self):
        def bad_tool(c,t):c['PatientAge']=99;return assessment(c)
        with self.assertRaises(EvidenceError):EvidenceInvestigator(bad_tool).run(CLAIM)
        self.assertEqual(CLAIM['PatientAge'],45)

    def test_deadline_and_three_call_budget(self):
        clock=[0.]
        def slow(c,t):clock[0]+=13;return assessment(c)
        with self.assertRaises(EvidenceError):EvidenceInvestigator(slow,lambda:clock[0]).run(CLAIM)
        def three(c,t):
            row=assessment(c,.9 if c==CLAIM else .1)
            for r in row['counterfactuals']:r.update(found=True,value=100.)
            return row
        self.assertEqual(EvidenceInvestigator(three).run(CLAIM)['budget']['tool_calls'],3)

    def test_tool_errors_fail_without_an_invented_recommendation(self):
        def failed(c,t):raise TimeoutError('fixture')
        with self.assertRaises(EvidenceError):EvidenceInvestigator(failed).run(CLAIM)
        called=[]
        def revoked(c,t):
            if called:raise AuthenticationRequired('fixture')
            called.append(1);row=assessment(c,.9);row['counterfactuals'][0].update(found=True,value=100.);return row
        with self.assertRaises(AuthenticationRequired):EvidenceInvestigator(revoked).run(CLAIM)

    def test_origin_whitelist_rejects_external_redirect_targets(self):
        for value in ['https://example.com','http://example.com','http://127.0.0.1:8001/path','http://user:password@127.0.0.1:8001']:
            with patch.dict(os.environ,{'UNIFIED_WEBAPP_URLS':value}),self.assertRaises(EvidenceError):portal_origins()

    def test_api_auth_schema_and_critical_failure_have_no_score(self):
        client=TestClient(app);url='/agentic/evidence/investigate'
        self.assertEqual(client.post(url,json=CLAIM).status_code,401)
        for key,value in [('ClaimStatus','Approved'),('tool_url','http://example.com'),('PatientAge',45.5)]:
            response=client.post(url,json={**CLAIM,key:value},headers={'cookie':'fixture=not-a-real-session'})
            self.assertEqual(response.status_code,422)
        with patch('app.api.evidence.EvidenceInvestigator.run',side_effect=EvidenceError('fixture')):
            response=client.post(url,json=CLAIM,headers={'cookie':'fixture=not-a-real-session'})
        self.assertEqual(response.status_code,503);self.assertIsNone(response.json()['score'])


if __name__=='__main__':unittest.main()
