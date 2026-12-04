"""Hand-calculated operational controls and isolated ledger/workflow tests."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from contextlib import closing
from pathlib import Path
import json,sqlite3,sys,tempfile,unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Approch-1'))
from src.prevention_schemas import OperationalClaim,ScreenRequest,SaveRequest,ReviewChange,ReviewNote
from src import fraud_prevention as service
from tests.major.test_evidence_agent import assessment
from app.services.prevention_agent import PreventionInvestigator,verify_context,MODEL_FIELDS
from app.services.evidence_agent import EvidenceError,AuthenticationRequired,digest
from app.api import prevention as agent_api
from app.main import app as agent_app
from fastapi import FastAPI,HTTPException
from fastapi.testclient import TestClient
from webapp import prevention_routes as api


def claim(ref='C1',**changes):
    return OperationalClaim.model_validate({'claim_ref':ref,'member_ref':'M1','provider_ref':'P1','claim_type':'Outpatient',
        'service_start':'2024-03-15','service_end':'2024-03-15','amount_inr':'100.00',**changes})


def codes(report,index=0):return {row['code'] for row in report['records'][index]['findings']}


class DetectionTests(unittest.TestCase):
    def test_missing_evidence_is_unassessed_not_a_fraud_clearance(self):
        report=service.analyze([claim()]);row=report['records'][0]
        self.assertEqual(codes(report),set());self.assertEqual(row['checks']['invoice_reuse'],'NOT_ASSESSED')
        self.assertEqual(row['checks']['peer_amount'],'INSUFFICIENT_PEERS');self.assertTrue(row['requires_human_review'])

    def test_invoice_reuse_uses_provider_scope_and_normalized_opaque_references(self):
        rows=[claim('c1',invoice_ref='inv-A'),claim('c2',invoice_ref='INV-A'),claim('c3',provider_ref='P2',invoice_ref='INV-A')]
        result=service.analyze(rows);self.assertIn('INVOICE_REUSE',codes(result));self.assertNotIn('INVOICE_REUSE',codes(result,2))
        evidence=result['records'][0]['findings'][0]['evidence'];self.assertEqual(evidence['related_claim_refs'],['C2'])

    def test_same_person_service_near_amounts_are_distinct_from_different_services(self):
        result=service.analyze([claim('C1',service_code='S1'),claim('C2',service_code='S1',amount_inr='102.00'),claim('C3',service_code='S2')])
        self.assertIn('REPEATED_SERVICE',codes(result));self.assertNotIn('REPEATED_SERVICE',codes(result,2))

    def test_repeated_service_excludes_self_and_unrelated_people(self):
        result=service.analyze([claim('C1',service_code='S1'),claim('C2',service_code='S1',member_ref='M2')])
        self.assertNotIn('REPEATED_SERVICE',codes(result))

    def test_admissions_overlap_inclusively_but_only_across_providers(self):
        rows=[claim('C1',claim_type='Inpatient',service_start='2024-03-10',service_end='2024-03-15'),
              claim('C2',provider_ref='P2',claim_type='Inpatient'),claim('C3',provider_ref='P3',service_start='2024-03-16',service_end='2024-03-16',claim_type='Inpatient')]
        result=service.analyze(rows);self.assertIn('OVERLAPPING_ADMISSION',codes(result));self.assertNotIn('OVERLAPPING_ADMISSION',codes(result,2))
        e=next(f['evidence'] for f in result['records'][0]['findings'] if f['code']=='OVERLAPPING_ADMISSION')
        self.assertEqual(e['overlaps'][0]['overlap_start'],'2024-03-15')

    def test_outpatient_services_do_not_imply_overlapping_hospital_admissions(self):
        self.assertNotIn('OVERLAPPING_ADMISSION',codes(service.analyze([claim('C1'),claim('C2',provider_ref='P2')])))

    def test_paise_arithmetic_handles_decimal_tenths_and_each_tax_discount_once(self):
        exact=claim(amount_inr='0.30',claimed_items=[dict(service_code='S',quantity=3,unit_price_inr='0.10')])
        self.assertNotIn('LINE_TOTAL_MISMATCH',codes(service.analyze([exact])))
        exact=claim(amount_inr='195.25',claimed_items=[dict(service_code='S',quantity=2,unit_price_inr='100.00',discount_inr='10.00',tax_inr='5.25')])
        self.assertNotIn('LINE_TOTAL_MISMATCH',codes(service.analyze([exact])))
        wrong=exact.model_copy(update={'amount_inr':exact.amount_inr+1})
        e=service.analyze([wrong])['records'][0]['findings'][0]['evidence']
        self.assertEqual(e['difference_inr'],'1.00');self.assertEqual(e['calculated_inr'],'195.25')

    def test_partial_reimbursement_below_invoice_is_not_an_over_invoice_alert(self):
        self.assertNotIn('OVER_INVOICE',codes(service.analyze([claim(invoice_total_inr='1000.00')])))
        self.assertIn('OVER_INVOICE',codes(service.analyze([claim(invoice_total_inr='99.99')])))

    def test_coverage_boundaries_are_inclusive(self):
        self.assertNotIn('OUTSIDE_COVERAGE_DATES',codes(service.analyze([claim(coverage_start='2024-03-15',coverage_end='2024-03-15')])))
        self.assertIn('OUTSIDE_COVERAGE_DATES',codes(service.analyze([claim(coverage_start='2024-03-16',coverage_end='2024-03-20')])))

    def test_peer_baseline_excludes_target_provider_member_and_future_services(self):
        peers=[claim('B'+str(i),member_ref='BM'+str(i),provider_ref='BP'+str(i%2),service_code='S',amount_inr='100.00',service_start='2024-03-01',service_end='2024-03-01') for i in range(5)]
        target=claim('TARGET',service_code='S',amount_inr='201.00')
        report=service.analyze([target],peers)
        self.assertIn('PEER_AMOUNT_OUTLIER',codes(report));e=report['records'][0]['findings'][0]['evidence']
        self.assertEqual(e['median_inr'],'100.00');self.assertEqual(e['threshold_inr'],'200.00');self.assertEqual(e['peer_count'],5)
        self.assertNotIn('PEER_AMOUNT_OUTLIER',codes(service.analyze([target],peers[:-1])))
        future=[r.model_copy(update={'service_start':target.service_start.replace(year=2025)}) for r in peers]
        self.assertNotIn('PEER_AMOUNT_OUTLIER',codes(service.analyze([target],future)))

    def test_outlier_threshold_equality_does_not_fire_and_zero_baseline_is_insufficient(self):
        peers=[claim('B'+str(i),member_ref='BM'+str(i),provider_ref='BP'+str(i%2),service_code='S') for i in range(5)]
        self.assertNotIn('PEER_AMOUNT_OUTLIER',codes(service.analyze([claim('T',service_code='S',amount_inr='200.00')],peers)))
        self.assertNotIn('PEER_AMOUNT_OUTLIER',codes(service.analyze([claim('T',service_code='S')],[r.model_copy(update={'amount_inr':0}) for r in peers])))

    def test_replacement_chain_excludes_superseded_claims_from_duplicate_checks(self):
        old=claim('OLD',invoice_ref='INV');new=claim('NEW',invoice_ref='INV',replaces_claim_ref='OLD')
        result=service.analyze([new],[old]);self.assertEqual(codes(result),set());self.assertEqual(result['history']['excluded_amendments'],1)

    def test_bad_amendments_cycles_and_competing_replacements_are_rejected(self):
        for rows in [[claim('A',replaces_claim_ref='missing')],
                     [claim('A',replaces_claim_ref='B'),claim('B',replaces_claim_ref='A')],
                     [claim('A'),claim('B',replaces_claim_ref='A'),claim('C',replaces_claim_ref='A')],
                     [claim('A'),claim('B',replaces_claim_ref='A',member_ref='OTHER')]]:
            with self.subTest(rows=[r.claim_ref for r in rows]),self.assertRaises(service.PreventionError):service.analyze(rows)

    def test_review_amount_counts_claims_once_across_multiple_findings(self):
        r=claim(invoice_total_inr='90.00',coverage_start='2024-03-16',coverage_end='2024-03-20')
        report=service.analyze([r]);self.assertEqual(report['summary']['findings'],2);self.assertEqual(report['summary']['review_amount_inr'],'100.00')

    def test_contract_rejects_nonfinite_subpaise_boolean_negative_and_post_outcome_fields(self):
        base=claim().model_dump(mode='json')
        for key,value in [('amount_inr',True),('amount_inr','NaN'),('amount_inr','0.001'),('amount_inr','-1'),('ClaimStatus','Denied'),('PatientID','PERSON'),('service_start','2024-1-1'),('service_end','2024-03-01')]:
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):OperationalClaim.model_validate({**base,key:value})
        with self.assertRaises(ValueError):claim(coverage_start='2024-01-01')
        with self.assertRaises(ValueError):ScreenRequest(records=[claim('same'),claim('SAME')])


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'ledger.db'
        def connect():
            conn=sqlite3.connect(self.path,timeout=10);conn.row_factory=sqlite3.Row;conn.execute('PRAGMA foreign_keys=ON');return conn
        self.connect=connect;self.patch=patch.object(service,'get_connection',connect);self.patch.start()
        with closing(connect()) as conn,conn:conn.execute('CREATE TABLE users(id INTEGER PRIMARY KEY)');conn.executemany('INSERT INTO users VALUES (?)',[(1,),(2,)])
        self.addCleanup(self.patch.stop);self.addCleanup(self.tmp.cleanup)

    def save(self,owner=1,rows=None,key='test-request-key-001',**kwargs):
        return service.save_run(owner,SaveRequest(records=rows or [claim()],request_key=key,**kwargs))

    def test_retries_are_idempotent_and_changed_body_conflicts(self):
        first=self.save();second=self.save();self.assertEqual(first['id'],second['id'])
        with closing(self.connect()) as conn:self.assertEqual(conn.execute('SELECT count(*) FROM prevention_events').fetchone()[0],1)
        with self.assertRaises(service.PreventionError):self.save(rows=[claim(amount_inr='101')])

    def test_identical_concurrent_submissions_create_one_run_and_timeline(self):
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:self.save(),range(2)))
        self.assertEqual(results[0]['id'],results[1]['id'])

    def test_history_finds_prior_invoice_and_excludes_same_reference_self_match(self):
        self.save(rows=[claim(invoice_ref='I')])
        self.assertNotIn('INVOICE_REUSE',codes(service.screen(1,ScreenRequest(records=[claim(invoice_ref='I')]))))
        next_run=self.save(rows=[claim('C2',invoice_ref='I')],key='test-request-key-002')
        self.assertIn('INVOICE_REUSE',codes(next_run['report']))

    def test_another_account_cannot_read_runs_cases_or_link_its_history(self):
        first=self.save(rows=[claim(invoice_ref='I')])
        for function,args in [(service.get_run,(2,first['id'])),(service.review_detail,(2,first['reviews'][0]['id'])),(service.agent_context,(2,first['id'],'C1'))]:
            with self.assertRaises(service.PreventionError) as caught:function(*args)
            self.assertEqual(caught.exception.status,404)
        other=self.save(owner=2,rows=[claim('C2',invoice_ref='I')]);self.assertNotIn('INVOICE_REUSE',codes(other['report']))

    def test_existing_claim_cannot_be_silently_overwritten_even_without_history_checks(self):
        self.save()
        with self.assertRaises(service.PreventionError):self.save(rows=[claim(amount_inr='99')],key='test-request-key-002',include_history=False)

    def test_rescreening_uses_new_history_without_rewriting_old_evidence(self):
        first=self.save(rows=[claim(invoice_ref='I')])
        self.save(rows=[claim('C2',invoice_ref='I')],key='new-history-record')
        latest=self.save(rows=[claim(invoice_ref='I')],key='rescreen-new-snapshot')
        self.assertIn('INVOICE_REUSE',codes(latest['report']))
        self.assertNotIn('INVOICE_REUSE',codes(service.get_run(1,first['id'])['report']))

    def test_workflow_requires_reason_legal_transition_and_optimistic_version(self):
        run=self.save();review=run['reviews'][0]
        with self.assertRaises(ValueError):ReviewChange(expected_version=1,status='RESOLVED',note='Checked evidence')
        with self.assertRaises(service.PreventionError):service.change_review(1,review['id'],ReviewChange(expected_version=1,status='RESOLVED',resolution='NO_ISSUE_FOUND',note='Checked evidence'))
        result=service.change_review(1,review['id'],ReviewChange(expected_version=1,status='IN_REVIEW',note='Started checking the original invoice'))
        self.assertEqual(result['version'],2);self.assertEqual(len(result['events']),2)
        with self.assertRaises(service.PreventionError) as caught:service.change_review(1,review['id'],ReviewChange(expected_version=1,status='AWAITING_DOCUMENTS',note='Request the original invoice'))
        self.assertEqual(caught.exception.status,409)
        result=service.change_review(1,review['id'],ReviewChange(expected_version=2,status='RESOLVED',resolution='INSUFFICIENT_EVIDENCE',note='The original source invoice remains unavailable'))
        self.assertEqual(result['resolution'],'INSUFFICIENT_EVIDENCE');self.assertEqual(result['events'][-1]['from_status'],'IN_REVIEW')

    def test_owner_erasure_cascades_all_claims_runs_cases_and_events(self):
        self.save()
        with closing(self.connect()) as conn,conn:
            conn.execute('DELETE FROM users WHERE id=1')
            for name in ['claims','runs','reviews','events']:self.assertEqual(conn.execute('SELECT count(*) FROM prevention_'+name).fetchone()[0],0)

    def test_standalone_note_preserves_state_and_requires_current_version_and_owner(self):
        review=self.save()['reviews'][0];note=ReviewNote(expected_version=1,note='Original invoice requested from the reviewer')
        result=service.add_review_note(1,review['id'],note)
        self.assertEqual(result['status'],'OPEN');self.assertEqual(result['version'],2);self.assertEqual(result['events'][-1]['type'],'NOTE')
        with self.assertRaises(service.PreventionError):service.add_review_note(1,review['id'],note)
        with self.assertRaises(service.PreventionError) as caught:service.add_review_note(2,review['id'],ReviewNote(expected_version=2,note='Forbidden other account note'))
        self.assertEqual(caught.exception.status,404)
        with self.assertRaises(ValueError):ReviewNote(expected_version=2,note='        ')

    def test_model_context_is_optional_and_entity_refs_never_enter_its_input(self):
        simple=self.save();self.assertIsNone(service.agent_context(1,simple['id'],'C1')['model_claim'])
        profile=dict(age=45,gender='F',annual_income_inr='830000',marital_status='Married',employment_status='Employed',provider_specialty='Cardiology',submission_method='Online')
        run=self.save(rows=[claim('MODEL',model_context=profile,amount_inr='83000')],key='test-model-context')
        context=service.agent_context(1,run['id'],'MODEL');self.assertEqual(set(context['model_claim']),MODEL_FIELDS)
        self.assertEqual(context['model_claim']['ClaimAmount'],1000.);self.assertEqual(context['model_claim']['PatientIncome'],10000.)
        self.assertEqual(context['content_sha256'],digest({k:v for k,v in context.items() if k!='content_sha256'}))

    def test_agent_operational_only_does_not_invent_model_scores(self):
        run=self.save();context=service.agent_context(1,run['id'],'C1');calls=[]
        result=PreventionInvestigator(lambda *args:context,lambda *args:calls.append(args)).run(run['id'],'C1')
        self.assertEqual(result['status'],'operational_only');self.assertIsNone(result['model_investigation']);self.assertEqual(calls,[])
        self.assertTrue(result['recommendation']['requires_human_review'])

    def test_agent_executes_actual_model_tool_and_checks_claim_money_binding(self):
        profile=dict(age=45,gender='F',annual_income_inr='830000',marital_status='Married',employment_status='Employed',provider_specialty='Cardiology',submission_method='Online')
        run=self.save(rows=[claim(model_context=profile)]);context=service.agent_context(1,run['id'],'C1');seen=[]
        def model(value,timeout):seen.append(value);return assessment(value)
        result=PreventionInvestigator(lambda *args:context,model).run(run['id'],'C1')
        self.assertEqual(result['status'],'verified');self.assertEqual(len(seen),1);self.assertEqual(set(seen[0]),MODEL_FIELDS)
        self.assertEqual(result['budget']['tool_calls'],3)  # Two owner-context reads and one actual model request.
        self.assertEqual(result['budget']['maximum_model_calls'],3)
        for field,value in [('ClaimAmount',999.),('PatientAge',46),('ClaimID','BAD')]:
            broken=deepcopy(context);broken['model_claim'][field]=value;broken['content_sha256']=digest({k:v for k,v in broken.items() if k!='content_sha256'})
            with self.assertRaises(EvidenceError):verify_context(broken,run['id'],'C1')

    def test_agent_rejects_coherent_but_wrong_line_arithmetic_and_wrong_context(self):
        run=self.save(rows=[claim(claimed_items=[dict(service_code='S',quantity=2,unit_price_inr='40')])]);context=service.agent_context(1,run['id'],'C1')
        with self.assertRaises(EvidenceError):verify_context(context,run['id'],'OTHER')
        broken=deepcopy(context);broken['screening']['findings'][0]['evidence']['calculated_inr']='81.00'
        broken['content_sha256']=digest({k:v for k,v in broken.items() if k!='content_sha256'})
        with self.assertRaises(EvidenceError):verify_context(broken,run['id'],'C1')

    def test_agent_deadline_stops_before_model_and_auth_revocation_returns_no_score(self):
        run=self.save();context=service.agent_context(1,run['id'],'C1');clock=[0.]
        def late(*args):clock[0]=13.;return context
        with self.assertRaises(EvidenceError):PreventionInvestigator(late,lambda *args:self.fail('Model must not run'),lambda:clock[0]).run(run['id'],'C1')
        with TestClient(agent_app) as client:
            self.assertEqual(client.post('/agentic/prevention/investigate',json={'run_id':1,'claim_ref':'C1'}).status_code,401)
            with patch.object(agent_api,'portal_request',side_effect=AuthenticationRequired('Revoked')):
                response=client.post('/agentic/prevention/investigate',json={'run_id':1,'claim_ref':'C1'},headers={'cookie':'hf_session=fixture'})
                self.assertEqual(response.status_code,401);self.assertIsNone(response.json()['score'])

    def test_portal_api_validates_before_saving_and_checks_authentication(self):
        app=FastAPI();app.include_router(api.router)
        with TestClient(app) as client,patch.object(api,'require_user',return_value={'id':1}):
            response=client.post('/api/prevention/runs',json={'request_key':'http-test-key-001','records':[claim().model_dump(mode='json')]})
            self.assertEqual(response.status_code,200);self.assertEqual(response.headers['cache-control'],'private, no-store')
            invalid=claim().model_dump(mode='json');invalid['ClaimStatus']='Approved'
            self.assertEqual(client.post('/api/prevention/screen',json={'records':[invalid]}).status_code,422)
        with TestClient(app) as client,patch.object(api,'require_user',side_effect=HTTPException(401,'Sign in')):
            self.assertEqual(client.get('/api/prevention/runs').status_code,401)


if __name__=='__main__':unittest.main()
