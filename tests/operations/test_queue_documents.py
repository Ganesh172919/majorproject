"""Account isolation, latest-case semantics and independent document arithmetic controls."""
from contextlib import closing
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,sqlite3,sys,tempfile,unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'Approch-1'))
from src import fraud_prevention as queue,document_forensics as documents
from src.prevention_schemas import OperationalClaim,SaveRequest,ReviewChange
from webapp.document_review_routes import amount_comparison,line_arithmetic,review_plan


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'ledger.db';self.counter=0
        with closing(self.connection()) as conn,conn:
            conn.executescript('CREATE TABLE users(id INTEGER PRIMARY KEY);INSERT INTO users VALUES(1);INSERT INTO users VALUES(2);')
        self.patch=patch.object(queue,'get_connection',self.connection);self.patch.start()
    def tearDown(self):self.patch.stop();self.tmp.cleanup()
    def connection(self):
        conn=sqlite3.connect(self.path,timeout=10);conn.row_factory=sqlite3.Row;conn.execute('PRAGMA foreign_keys=ON');return conn
    def claim(self,ref='A',**changes):
        return OperationalClaim.model_validate({'claim_ref':ref,'member_ref':'MEM-1','provider_ref':'HOSP-1',
            'claim_type':'Outpatient','service_start':'2024-03-15','service_end':'2024-03-15','amount_inr':'100.00',**changes})
    def save(self,records,user=1):
        self.counter+=1;return queue.save_run(user,SaveRequest(records=records,request_key='queue-'+str(self.counter).zfill(20)))
    def test_latest_run_deduplicates_cases_and_preserves_workload_totals(self):
        a,b,c=self.claim('A',invoice_ref='INV'),self.claim('B',invoice_ref='INV'),self.claim('C',amount_inr='150.00')
        old=self.save([a,b,c]);latest=self.save([a])
        result=queue.review_queue(1)
        self.assertEqual(result['total_filtered'],3);self.assertEqual(result['summary']['review_amount_inr'],'350.00')
        self.assertEqual(next(row for row in result['items'] if row['claim_ref']=='A')['run_id'],latest['id'])
        self.assertEqual(len(queue.get_run(1,old['id'])['reviews']),3)
    def test_resolved_latest_case_does_not_resurrect_an_older_open_ticket(self):
        a=self.claim();self.save([a]);run=self.save([a]);case=run['reviews'][0]
        queue.change_review(1,case['id'],ReviewChange(expected_version=1,status='IN_REVIEW',note='Original invoice examined'))
        queue.change_review(1,case['id'],ReviewChange(expected_version=2,status='RESOLVED',resolution='NO_ISSUE_FOUND',note='Original source records reconcile'))
        self.assertEqual(queue.review_queue(1)['items'],[])
        all_rows=queue.review_queue(1,status='ALL');self.assertEqual(all_rows['total_filtered'],1)
        self.assertEqual(all_rows['items'][0]['status'],'RESOLVED');self.assertEqual(all_rows['summary']['review_amount_inr'],'0.00')
    def test_later_amendments_remove_original_claims_even_from_old_saved_runs(self):
        self.save([self.claim('A'),self.claim('B')])
        self.save([self.claim('A2',replaces_claim_ref='A',amount_inr='110.00')])
        rows=queue.review_queue(1,status='ALL')
        self.assertEqual({row['claim_ref'] for row in rows['items']},{'A2','B'})
        self.assertEqual(rows['summary']['review_amount_inr'],'210.00')
    def test_filters_pagination_and_priority_order_are_deterministic(self):
        self.save([self.claim('C'),self.claim('A',invoice_ref='INV'),self.claim('B',invoice_ref='INV')])
        first=queue.review_queue(1,limit=1);second=queue.review_queue(1,page=2,limit=1)
        self.assertEqual((first['items'][0]['claim_ref'],second['items'][0]['claim_ref']),('A','B'))
        self.assertEqual(queue.review_queue(1,priority='P2')['total_filtered'],2)
        self.assertEqual(queue.review_queue(1,query='hosp-1')['total_filtered'],3)
        self.assertEqual(queue.review_queue(1,query='B')['total_filtered'],1)
        self.assertEqual(queue.review_queue(1,query="' OR 1=1 --")['total_filtered'],0)
    def test_another_account_never_affects_items_totals_or_search(self):
        self.save([self.claim('OWN')]);self.save([self.claim('OTHER',amount_inr='999.99')],user=2)
        result=queue.review_queue(1,status='ALL');self.assertEqual(result['total_filtered'],1)
        self.assertEqual(result['items'][0]['claim_ref'],'OWN');self.assertEqual(result['summary']['review_amount_inr'],'100.00')
        self.assertEqual(queue.review_queue(1,query='OTHER')['items'],[])
    def test_invalid_filters_and_excessive_backlog_fail_instead_of_partial_totals(self):
        for options in [{'status':'BAD'},{'priority':'P1'},{'page':0},{'limit':51},{'query':'x'*65}]:
            with self.subTest(options=options),self.assertRaises(queue.PreventionError):queue.review_queue(1,**options)
        self.save([self.claim('A'),self.claim('B')])
        with patch.object(queue,'HISTORY_LIMIT',1),self.assertRaises(queue.PreventionError):queue.review_queue(1)


class DocumentPrivacyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'documents.db'
        self.patch=patch.object(documents,'get_connection',self.connection);self.patch.start()
    def tearDown(self):self.patch.stop();self.tmp.cleanup()
    def connection(self):
        conn=sqlite3.connect(self.path,timeout=10);conn.row_factory=sqlite3.Row;return conn
    def test_exact_and_visual_matches_do_not_reveal_another_accounts_existence(self):
        documents.remember('a'*64,'0000000000000000','pdf',100.,1,'PRIVATE-REFERENCE')
        self.assertEqual(documents.find_duplicates('a'*64,'0000000000000000',2),[])
        self.assertEqual(documents.find_duplicates('a'*64,'0000000000000000',None),[])
        own=documents.find_duplicates('a'*64,None,1)
        self.assertEqual(own[0]['claim_reference'],'PRIVATE-REFERENCE');self.assertTrue(own[0]['same_account'])
        self.assertTrue(documents.find_duplicates('b'*64,'0000000000000001',1))
    def test_concurrent_remember_keeps_one_account_fingerprint(self):
        documents._ensure_table()
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _:documents.remember('a'*64,None,'pdf',100.,1,'DOC-1'),range(8)))
        with closing(self.connection()) as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM document_fingerprints WHERE user_id=1').fetchone()[0],1)
    def test_owner_query_is_not_crowded_out_by_other_accounts_recent_uploads(self):
        documents.remember('a'*64,None,'pdf',100.,1,'OWN')
        with closing(self.connection()) as conn,conn:
            conn.executemany('INSERT INTO document_fingerprints(user_id,sha256,kind) VALUES(2,?,?)',[(str(i),'pdf') for i in range(5001)])
        self.assertEqual(len(documents.find_duplicates('a'*64,None,1)),1)


class DocumentArithmeticTests(unittest.TestCase):
    def test_review_plan_references_actual_signals_and_never_executes_a_claim_action(self):
        report={'text_layer':True,'duplicates':[{'match':'identical bytes'}],
                'signals':[{'signal':'Active or embedded content'},{'signal':'Duplicate document'}],'checks':[]}
        result=review_plan(report,{'status':'MISMATCH'},{'status':'MISMATCH'})
        self.assertEqual({row['code'] for row in result['actions']},{'AMOUNT_RECONCILIATION','LINE_RECONCILIATION','RESUBMISSION_CHECK','FORENSIC_SOURCE_0'})
        self.assertTrue(result['requires_human_review']);self.assertFalse(result['automatic_payment_or_denial'])
    def test_missing_text_and_clean_controls_produce_distinct_human_workflows(self):
        base={'text_layer':True,'duplicates':[],'signals':[],'checks':[]}
        self.assertEqual(review_plan(base,{'status':'MATCH'},{'status':'MATCH'})['route'],'STANDARD_DOCUMENT_REVIEW')
        self.assertEqual(review_plan({**base,'text_layer':False},{'status':'NOT_ASSESSED'},{'status':'NOT_ASSESSED'})['route'],'MANUAL_READING_REQUIRED')
    def test_exact_paise_comparison_and_declared_currency_basis(self):
        result=amount_comparison({'total_billed':1000.01},'1000.00','INR')
        self.assertEqual(result['status'],'MISMATCH');self.assertEqual(result['difference_inr'],'0.01')
        self.assertIn('Declared',result['currency_basis'])
        self.assertEqual(amount_comparison({'total_billed':0},'0','INR')['status'],'MATCH')
    def test_unknown_currency_and_missing_nonfinite_totals_are_unassessed(self):
        self.assertEqual(amount_comparison({'total_billed':1000},'1000','unknown')['status'],'NOT_ASSESSED')
        for value in [None,True,float('nan'),float('inf'),-.01,.001,1e300]:
            with self.subTest(value=value):self.assertEqual(amount_comparison({'total_billed':value},'1000','INR')['status'],'NOT_ASSESSED')
    def test_invalid_expected_amount_is_rejected_before_document_work(self):
        for value in ['-1','NaN','1e3','1000.001','1,000.00','1000000001','00.10',' 1.00']:
            with self.subTest(value=value),self.assertRaises(ValueError):amount_comparison({},value,'unknown')
    def test_line_arithmetic_does_not_hide_one_percent_or_binary_float_differences(self):
        data={'total_billed':.3,'line_items':[{'quantity':3,'unit_charge':.1,'total':.3}]}
        self.assertEqual(line_arithmetic(data)['status'],'MATCH')
        data={'total_billed':1000,'line_items':[{'quantity':1,'unit_charge':990,'total':990}]}
        result=line_arithmetic(data);self.assertEqual(result['status'],'MISMATCH');self.assertEqual(result['difference'],'-10')
    def test_inconsistent_products_and_missing_line_values_are_separate(self):
        data={'total_billed':10,'line_items':[{'quantity':3,'unit_charge':3,'total':10}]}
        result=line_arithmetic(data);self.assertEqual(result['line_mismatch_count'],1);self.assertEqual(result['status'],'MISMATCH')
        data['line_items'][0]['unit_charge']=None
        self.assertEqual(line_arithmetic(data)['status'],'NOT_ASSESSED')
        self.assertEqual(line_arithmetic({})['status'],'NOT_ASSESSED')


if __name__=='__main__':unittest.main()
