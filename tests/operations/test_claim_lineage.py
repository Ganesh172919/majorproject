"""Owner-scoped amendment integrity and agent handoff controls; no model retraining."""
from contextlib import closing
from copy import deepcopy
from pathlib import Path
import json,sqlite3,sys,tempfile,unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Approch-1'))
sys.path.insert(0,str(ROOT/'Approach-3-Agentic-AI'))
from src import fraud_prevention as service
from src.prevention_schemas import OperationalClaim,SaveRequest
from app.services.prevention_agent import PreventionInvestigator
from app.services.evidence_agent import EvidenceError,AuthenticationRequired,digest
from app.api import prevention as agent_api
from app.main import app as agent_app
from tests.major.test_evidence_agent import assessment


class LineageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'ledger.db';self.counter=0
        self.patch=patch.object(service,'get_connection',self.connection);self.patch.start()
        with closing(self.connection()) as conn,conn:
            conn.executescript('CREATE TABLE users(id INTEGER PRIMARY KEY);INSERT INTO users VALUES(1);INSERT INTO users VALUES(2);')
    def tearDown(self):self.patch.stop();self.tmp.cleanup()
    def connection(self):
        conn=sqlite3.connect(self.path,timeout=10);conn.row_factory=sqlite3.Row;conn.execute('PRAGMA foreign_keys=ON');return conn
    def claim(self,ref='A',**changes):
        return OperationalClaim.model_validate({'claim_ref':ref,'member_ref':'M1','provider_ref':'P1','claim_type':'Outpatient',
            'service_start':'2024-03-15','service_end':'2024-03-15','amount_inr':'100.00',**changes})
    def save(self,rows,user=1,history=True):
        self.counter+=1;return service.save_run(user,SaveRequest(records=rows,include_history=history,request_key='lineage-'+str(self.counter).zfill(20)))

    def test_disabling_comparison_cannot_fork_an_existing_amendment(self):
        a=self.claim();self.save([a]);self.save([self.claim('B',replaces_claim_ref='A')])
        with self.assertRaises(service.PreventionError):self.save([a,self.claim('C',replaces_claim_ref='A')],history=False)
        with closing(self.connection()) as conn:self.assertEqual(conn.execute('SELECT count(*) FROM prevention_claims').fetchone()[0],2)

    def test_replaced_saved_claim_cannot_start_a_new_agent_investigation(self):
        old=self.save([self.claim()]);self.save([self.claim('B',replaces_claim_ref='A')])
        with self.assertRaises(service.PreventionError) as caught:service.agent_context(1,old['id'],'A')
        self.assertEqual(caught.exception.status,409)
        self.assertFalse(service.get_run(1,old['id'])['report']['records'][0]['superseded'])

    def test_lineage_is_root_to_current_and_preserves_exact_deltas(self):
        old=self.save([self.claim(amount_inr='100.10')])
        self.save([self.claim('B',replaces_claim_ref='A',amount_inr='100.20')])
        last=self.save([self.claim('C',replaces_claim_ref='B',amount_inr='90.00')])
        result=service.claim_lineage(1,'B')
        self.assertEqual([r['claim_ref'] for r in result['nodes']],['A','B','C'])
        self.assertEqual(result['current_claim_ref'],'C');self.assertFalse(result['requested_is_current'])
        self.assertEqual(result['nodes'][1]['amount_change_inr'],'0.10');self.assertEqual(result['nodes'][2]['amount_change_inr'],'-10.20')
        self.assertEqual(result['nodes'][0]['latest_case']['run_id'],old['id']);self.assertEqual(result['nodes'][-1]['latest_case']['run_id'],last['id'])
        self.assertEqual(result['content_sha256'],digest({k:v for k,v in result.items() if k!='content_sha256'}))

    def test_current_run_annotations_do_not_rewrite_saved_evidence(self):
        first=self.save([self.claim()]);before=json.dumps(first['report'],sort_keys=True)
        self.save([self.claim('B',replaces_claim_ref='A')]);result=service.get_run(1,first['id'])
        self.assertEqual(json.dumps(result['report'],sort_keys=True),before)
        self.assertEqual(result['current_replacements'],{'A':'B'})

    def test_lineage_excludes_other_chains_and_other_accounts(self):
        self.save([self.claim(),self.claim('UNRELATED')]);self.save([self.claim('A',amount_inr='999.99')],user=2)
        result=service.claim_lineage(1,'A')
        self.assertEqual(len(result['nodes']),1);self.assertEqual(result['nodes'][0]['amount_inr'],'100.00')
        self.assertNotIn('model_context',result['nodes'][0])
        with self.assertRaises(service.PreventionError) as caught:service.claim_lineage(2,'UNRELATED')
        self.assertEqual(caught.exception.status,404)

    def test_lineage_uses_latest_case_without_resurrecting_old_versions(self):
        old=self.save([self.claim()]);latest=self.save([self.claim()])
        row=service.claim_lineage(1,'A')['nodes'][0]
        self.assertEqual(row['latest_case']['run_id'],latest['id']);self.assertNotEqual(row['latest_case']['run_id'],old['id'])
        self.assertTrue(row['current'])

    def test_corrupted_forks_fail_closed_instead_of_choosing_a_successor(self):
        run=self.save([self.claim()]);self.save([self.claim('B',replaces_claim_ref='A')])
        with closing(self.connection()) as conn,conn:
            conn.execute('INSERT INTO prevention_claims VALUES(?,?,?,?)',(1,'C',self.claim('C',replaces_claim_ref='A').model_dump_json(),'2026-12-04'))
        with self.assertRaises(service.PreventionError):service.claim_lineage(1,'A')
        self.assertEqual(service.get_run(1,run['id'])['amendment_state'],'UNAVAILABLE')
        with self.assertRaises(service.PreventionError):service.agent_context(1,run['id'],'A')

    def test_guard_is_rechecked_after_model_work_before_handoff(self):
        profile=dict(age=45,gender='F',annual_income_inr='830000',marital_status='Married',employment_status='Employed',provider_specialty='Cardiology',submission_method='Online')
        run=self.save([self.claim(model_context=profile)]);calls=[]
        def context(*args):calls.append('context');return service.agent_context(1,run['id'],'A')
        def model(value,timeout):
            self.save([self.claim('B',replaces_claim_ref='A')]);return assessment(value)
        with self.assertRaises(EvidenceError):PreventionInvestigator(context,model).run(run['id'],'A')
        self.assertEqual(calls,['context','context'])

    def test_changed_rechecked_evidence_cannot_be_silently_substituted(self):
        run=self.save([self.claim()]);first=service.agent_context(1,run['id'],'A');second=deepcopy(first)
        second['history_sha256']='0'*64;second['content_sha256']=digest({k:v for k,v in second.items() if k!='content_sha256'})
        with self.assertRaises(EvidenceError):PreventionInvestigator(patch_context([first,second]),lambda *args:None).run(run['id'],'A')

    def test_final_guard_stays_inside_elapsed_admission_budget(self):
        run=self.save([self.claim()]);context=service.agent_context(1,run['id'],'A');clock=[0.];calls=[]
        def delayed(*args):
            calls.append(args);clock[0]+=7;return context
        with self.assertRaises(EvidenceError):PreventionInvestigator(delayed,lambda *args:None,lambda:clock[0]).run(run['id'],'A')
        self.assertEqual(len(calls),2)

    def test_authentication_or_amendment_conflict_at_handoff_returns_no_score(self):
        run=self.save([self.claim()]);context=service.agent_context(1,run['id'],'A')
        for error,status in [(AuthenticationRequired('Revoked'),401),(agent_api.ReplacedContext('Changed'),409)]:
            with self.subTest(status=status),TestClient(agent_app) as client,patch.object(agent_api,'portal_request',side_effect=[context,error]):
                response=client.post('/agentic/prevention/investigate',json={'run_id':run['id'],'claim_ref':'A'},headers={'cookie':'hf_session=disposable-control'})
                self.assertEqual(response.status_code,status);self.assertIsNone(response.json()['score'])
                self.assertNotIn('recommendation',response.json())

    def test_concurrent_replacements_commit_only_one_successor(self):
        a=self.claim();self.save([a])
        def amend(ref):
            try:
                return service.save_run(1,SaveRequest(records=[a,self.claim(ref,replaces_claim_ref='A')],include_history=False,request_key='concurrent-lineage-'+ref))['id']
            except service.PreventionError:return None
        with ThreadPoolExecutor(max_workers=2) as pool:result=list(pool.map(amend,['B','C']))
        self.assertEqual(sum(value is not None for value in result),1)
        self.assertEqual(len(service.claim_lineage(1,'A')['nodes']),2)


def patch_context(values):
    values=iter(values)
    return lambda *args:next(values)

if __name__=='__main__':unittest.main()
