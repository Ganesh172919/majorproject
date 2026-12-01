"""Live core-function smoke checks. Failures produce a nonzero exit status.

Requires the combined research portal on8001. --legacy also checks the React
proxy chain and every learned model through Node3000 -> FastAPI8000.
"""
from __future__ import annotations
import argparse
import json
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT=Path(__file__).resolve().parents[1]

BASE_CLAIM={'PatientAge':45,'PatientGender':'F','PatientIncome':60000,'PatientMaritalStatus':'Married','PatientEmploymentStatus':'Employed','ProviderSpecialty':'Cardiology','ClaimType':'Routine','ClaimSubmissionMethod':'Online','ClaimAmount':5000,'ClaimDate':'2024-06-15','Cluster':1}

# Real-world style scenarios: routine care, known dataset rows, billing
# anomalies and edge values. Labels are expectations for discussion, not
# ground truth; the report records what every paradigm actually returned.
SCENARIOS=[
    ('routine_pediatric_visit','legitimate',{'PatientAge':8,'PatientGender':'M','PatientIncome':62000,'PatientMaritalStatus':'Single','PatientEmploymentStatus':'Student','ProviderSpecialty':'Pediatrics','ClaimType':'Routine','ClaimSubmissionMethod':'Online','ClaimAmount':380,'ClaimDate':'2024-04-10','Cluster':0}),
    ('dataset_fraud_row_neurology','fraud',{'PatientAge':40,'PatientGender':'M','PatientIncome':21300,'PatientMaritalStatus':'Single','PatientEmploymentStatus':'Unemployed','ProviderSpecialty':'Neurology','ClaimType':'Outpatient','ClaimSubmissionMethod':'Online','ClaimAmount':9494.91,'ClaimDate':'2024-05-02','Cluster':1}),
    ('dataset_legit_row_orthopedics','legitimate',{'PatientAge':55,'PatientGender':'F','PatientIncome':57600,'PatientMaritalStatus':'Married','PatientEmploymentStatus':'Employed','ProviderSpecialty':'Orthopedics','ClaimType':'Inpatient','ClaimSubmissionMethod':'Online','ClaimAmount':7820.52,'ClaimDate':'2024-03-11','Cluster':3}),
    ('inpatient_cardiology_low_income','fraud',{'PatientAge':68,'PatientGender':'M','PatientIncome':28000,'PatientMaritalStatus':'Widowed','PatientEmploymentStatus':'Retired','ProviderSpecialty':'Cardiology','ClaimType':'Inpatient','ClaimSubmissionMethod':'Paper','ClaimAmount':24500,'ClaimDate':'2024-02-18','Cluster':1}),
    ('adult_billed_as_pediatrics','fraud',{'PatientAge':34,'PatientGender':'F','PatientIncome':45000,'PatientMaritalStatus':'Married','PatientEmploymentStatus':'Employed','ProviderSpecialty':'Pediatrics','ClaimType':'Outpatient','ClaimSubmissionMethod':'Phone','ClaimAmount':6200,'ClaimDate':'2024-07-06','Cluster':2}),
    ('routine_upcoding_spike','fraud',{'PatientAge':47,'PatientGender':'M','PatientIncome':51000,'PatientMaritalStatus':'Divorced','PatientEmploymentStatus':'Employed','ProviderSpecialty':'General Practice','ClaimType':'Routine','ClaimSubmissionMethod':'Paper','ClaimAmount':8900,'ClaimDate':'2024-09-14','Cluster':0}),
    ('emergency_split_billing','review',{'PatientAge':29,'PatientGender':'F','PatientIncome':39000,'PatientMaritalStatus':'Single','PatientEmploymentStatus':'Employed','ProviderSpecialty':'General Practice','ClaimType':'Emergency','ClaimSubmissionMethod':'Online','ClaimAmount':150,'ClaimDate':'2024-08-03','Cluster':2}),
    ('legit_emergency_neurology','legitimate',{'PatientAge':61,'PatientGender':'M','PatientIncome':88000,'PatientMaritalStatus':'Married','PatientEmploymentStatus':'Employed','ProviderSpecialty':'Neurology','ClaimType':'Emergency','ClaimSubmissionMethod':'Online','ClaimAmount':3200,'ClaimDate':'2024-01-22','Cluster':2}),
    ('high_income_large_surgery','legitimate',{'PatientAge':52,'PatientGender':'F','PatientIncome':240000,'PatientMaritalStatus':'Married','PatientEmploymentStatus':'Employed','ProviderSpecialty':'Orthopedics','ClaimType':'Inpatient','ClaimSubmissionMethod':'Online','ClaimAmount':18500,'ClaimDate':'2024-06-28','Cluster':3}),
    ('zero_amount_zero_income_edge','review',{'PatientAge':45,'PatientGender':'F','PatientIncome':0,'PatientMaritalStatus':'Married','PatientEmploymentStatus':'Unemployed','ProviderSpecialty':'Cardiology','ClaimType':'Outpatient','ClaimSubmissionMethod':'Online','ClaimAmount':0,'ClaimDate':'2024-03-15','Cluster':3}),
    ('extreme_amount_age_120','fraud',{'PatientAge':120,'PatientGender':'M','PatientIncome':10000,'PatientMaritalStatus':'Widowed','PatientEmploymentStatus':'Retired','ProviderSpecialty':'Cardiology','ClaimType':'Inpatient','ClaimSubmissionMethod':'Phone','ClaimAmount':1000000,'ClaimDate':'2024-12-31','Cluster':2}),
    ('cluster_free_intake_track','review',{'PatientAge':40,'PatientGender':'M','PatientIncome':21300,'PatientMaritalStatus':'Single','PatientEmploymentStatus':'Unemployed','ProviderSpecialty':'Neurology','ClaimType':'Outpatient','ClaimSubmissionMethod':'Online','ClaimAmount':9494.91,'ClaimDate':'2024-05-02','Cluster':0,'feature_track':'intake'}),
]


def sign_in_smoke_reviewer(session: requests.Session, base: str, account_only: bool) -> None:
    """Use a synthetic account in an isolated service ledger or the demo reviewer."""
    if not account_only:
        session.post(base+'/api/auth/demo', timeout=15).raise_for_status()
        return
    demo = session.post(base+'/api/auth/demo', timeout=15)
    if demo.status_code != 403:
        raise RuntimeError('Demo sign-in should be disabled')
    username = 'smoke_' + secrets.token_hex(5)
    password = secrets.token_urlsafe(20)
    registered = session.post(base+'/api/auth/register', json={
        'username': username, 'full_name': 'Synthetic Smoke Reviewer',
        'email': username+'@example.invalid', 'password': password, 'sign_in': False,
    }, timeout=15)
    if registered.status_code != 200 or 'Set-Cookie' in registered.headers:
        raise RuntimeError('Create-account request started a session or failed')
    me = session.get(base+'/api/auth/me', timeout=15)
    me.raise_for_status()
    if me.json()['authenticated']:
        raise RuntimeError('Signed in during signup')
    session.post(base+'/api/auth/login', json={'identifier':username, 'password':password}, timeout=15).raise_for_status()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:8001', help='portal base URL')
    parser.add_argument('--gateway', default='http://127.0.0.1:3000', help='gateway linked to --base')
    parser.add_argument('--legacy',action='store_true')
    parser.add_argument('--account-only',action='store_true',help='test service mode with a synthetic signup in an isolated ledger')
    parser.add_argument('--live-llm',action='store_true',help='also probe the configured cloud decision providers with synthetic data')
    parser.add_argument('--workbook', action='store_true', help='replay eight held-out workbook cases on the local portal')
    args=parser.parse_args()
    results=[]
    scenario_rows=[]
    guest=requests.Session()
    session=requests.Session()
    base=args.base.rstrip('/')
    gateway_url=args.gateway.rstrip('/')
    claim=dict(BASE_CLAIM)
    def check(name, action):
        t=time.perf_counter()
        try:
            details=action()
            result={'name':name,'passed':True,'details':details}
            print('[PASS]',name)
        except Exception as exc:
            result={'name':name,'passed':False,'error':f'{type(exc).__name__}: {exc}'}
            print('[FAIL]',name,result['error'])
        result['latency_ms']=round((time.perf_counter()-t)*1000,3)
        results.append(result)
    def require(condition, message):
        if not condition: raise AssertionError(message)
    def get(path):
        response=session.get(base+path,timeout=30)
        require(response.status_code==200,f'{path}: {response.status_code}')
        return response.json()
    check('Research portal serves all four workspaces and logs',lambda:require(all(x in session.get(base,timeout=30).text for x in ['ws-panel-evaluator','ws-panel-dl','ws-panel-agentic','pipelineLogBoxes','customDecisionPanel']), 'Missing UI workspace'))
    check('Six ML checkpoints and 29 features loaded',lambda:require(len(get('/api/health')['models_loaded'])==6 and get('/api/health')['features_count']==29,'Checkpoint/contract issue'))
    def guest_blocked():
        for method,path,body in [('post','/api/evaluate',claim),('post','/api/agentic/investigate',claim),('post','/api/simulate',claim),
                                 ('post','/api/batch/evaluate',{'claims':[claim]}),('post','/api/decision/custom',claim),
                                 ('get','/api/claims/recent',None),('get','/api/diagnostics/requests',None)]:
            response=getattr(guest,method)(base+path,json=body,timeout=15) if body is not None else getattr(guest,method)(base+path,timeout=15)
            require(response.status_code==401,f'{path} allowed a guest ({response.status_code})')
        require(guest.get(base+'/api/benchmark/all',timeout=30).status_code==200,'Public benchmark list blocked')
        return {'protected_routes':7}
    check('Model-running and private routes require sign-in',guest_blocked)
    def sign_in():
        sign_in_smoke_reviewer(session, base, args.account_only)
        me=get('/api/auth/me')
        require(me['authenticated'],'Session not active')
        return {'mode':'account-only' if args.account_only else 'local demo'}
    check('Account creation then password sign-in' if args.account_only else 'Localhost demo reviewer sign-in',sign_in)
    last={}
    def evaluate():
        response=session.post(base+'/api/evaluate',json={**claim,'decision_provider':'heuristic'},timeout=45)
        require(response.status_code==200,response.text[:500])
        data=response.json();last.update(data)
        require(len(data['ml_evaluations'])==6,'ML output count')
        require(len(data['dl_evaluations']['models'])==5,'DL output count')
        require(len(data['telemetry']['stages'])==9 and any(
            stage['stage']=='Review handoff' for stage in data['telemetry']['stages']), 'Handoff timing log missing')
        require(data['decision_audit']['decision_source']=='local_policy','Wrong source')
        require(data['requires_human_review'],'Human review flag missing')
        return {'request_id':data['request_id'],'total_latency_ms':data['total_latency_ms'],'ml_count':6,'dl_count':5,'tool_count':len(data['agentic_evaluation']['agent_tools'])}
    check('Live claim: eleven checkpoints, Agent K, Decision, XAI and review handoff',evaluate)
    if last:
        check('Eleven model results persisted in SQLite',lambda:require(len(get(f'/api/claims/{last["claim_id"]}')['evaluations'])==11,'Missing stored evaluation'))
        def stored_log():
            log=get(f'/api/claims/{last["claim_id"]}/log')
            require(log['run_log'] and log['run_log']['review_handoff']==last['review_handoff'],
                    'Review handoff missing from the saved execution log')
            require(guest.get(f'{base}/api/claims/{last["claim_id"]}',timeout=15).status_code==401,'Private claim visible to guest')
            return {'stored_stages':len(log['run_log']['stages']),'decision_source':log['decision_source']}
        check('Execution log persisted per claim and hidden from guests',stored_log)
    def scenarios():
        for name,expected,fields in SCENARIOS:
            response=session.post(base+'/api/evaluate',json={**fields,'decision_provider':'heuristic'},timeout=60)
            require(response.status_code==200,f'{name}: {response.text[:200]}')
            data=response.json();fp=data['four_paradigms']
            scores=[m['probability'] for m in data['ml_evaluations'].values()]+[m['probability'] for m in data['dl_evaluations']['models'].values()]
            require(all(0<=s<=1 for s in scores),f'{name}: score out of range')
            require(bool(data['agentic_evaluation'].get('review_reason')), f'{name}: missing Agent K review reason')
            scenario_rows.append({'scenario':name,'expected':expected,'ml_mean_pct':fp['paradigm_1_classical_ml']['risk_pct'],
                'dl_mean_pct':fp['paradigm_2_deep_learning']['risk_pct'],'agent_k_pct':fp['paradigm_3_agentic_ai']['risk_pct'],
                'agent_route':data['agentic_evaluation']['review_route'],'agent_reason':data['agentic_evaluation']['review_reason'],
                'agent_tools':len(data['agentic_evaluation']['agent_tools']),
                'decision':data['decision_audit']['verdict'],'consensus':fp['concordant_consensus'],
                'agreement_pct':fp['inter_paradigm_agreement_pct'],'latency_ms':data['total_latency_ms']})
            print(f"   {name:<32} ML {fp['paradigm_1_classical_ml']['risk_pct']:>5}% | DL {fp['paradigm_2_deep_learning']['risk_pct']}% | "
                  f"Agent {fp['paradigm_3_agentic_ai']['risk_pct']}% {data['agentic_evaluation'].get('review_route')} | {data['decision_audit']['verdict']}")
        return {'scenarios':len(scenario_rows)}
    check(f'{len(SCENARIOS)} realistic scenarios through all four paradigms',scenarios)
    if args.workbook:
        def workbook_parity():
            from cross_paradigm_validation import MeasuredRuntime, RAW_DATA_PATH, intake_from_row, pd, verified_workbook_split
            raw = pd.read_excel(RAW_DATA_PATH)
            runtime = MeasuredRuntime()
            _, _, indices = verified_workbook_split(raw, runtime)
            heldout = raw.iloc[indices]
            records = []
            for (encounter, label), group in heldout.groupby(['ClaimType', 'ClaimLegitimacy']):
                fields = intake_from_row(group.iloc[0])
                baseline, neural = runtime.predict_models(fields)
                response = session.post(base+'/api/evaluate', json={**fields, 'agent_reasoning':'local',
                                        'decision_provider':'heuristic'}, timeout=25)
                response.raise_for_status()
                data = response.json()
                actual = {**data['ml_evaluations'], **data['dl_evaluations']['models']}
                expected = {**baseline, **neural}
                require(actual.keys() == expected.keys() and len(actual) == 11, 'Checkpoint count differs')
                require(all(row['model_version'] and row['feature_count'] == 29 for row in actual.values()),
                        'Checkpoint metadata missing')
                require(all(abs(actual[name]['probability'] - result['probability']) <= 0.000051
                            for name, result in expected.items()), 'Portal score disagrees with fitted checkpoint')
                agent = data['agentic_evaluation']
                decision = data['decision_audit']
                require(len(agent['agent_tools']) >= 7 and decision['decision_source'] == 'local_policy'
                        and not decision['provider_attempts'], 'Incomplete or remote workbook evaluation')
                records.append({'encounter':encounter, 'workbook_label':label, 'agent_route':agent['review_route'],
                                'local_decision':decision['verdict'], 'checkpoints_verified':len(actual)})
            require(len(records) == 8, 'Expected four encounter types and both labels')
            return records
        check('Eight held-out workbook cases match all eleven fitted checkpoints through the portal', workbook_parity)
    def decision_catalogue():
        data=get('/api/decision/models')
        require(isinstance(data['providers']['openrouter']['configured'], bool), 'OpenRouter availability missing')
        require({m['id'] for m in data['openrouter_free_models']} == {'respan/span-01-lite:free', 'parallel/decisions-fast:free'}, 'Unexpected Decision models')
        return {'free_models':len(data['openrouter_free_models']),'live_catalogue':data['openrouter_catalogue_live'],
                'configured':[k for k,v in data['providers'].items() if v['configured']]}
    check('Decision catalogue describes provider availability and free OpenRouter models',decision_catalogue)
    def paid_blocked():
        response=session.post(base+'/api/decision/custom',json={**claim,'decision_provider':'openrouter','decision_model_id':'openai/gpt-5'},timeout=20)
        require(response.status_code==422,f'Paid model accepted ({response.status_code})')
    check('Custom decision call refuses paid OpenRouter models',paid_blocked)
    def decision_scopes():
        for scope in ('quick', 'investigation'):
            response = session.post(base+'/api/decision/custom', json={**claim,
                'decision_provider':'heuristic', 'decision_evidence_scope':scope}, timeout=25)
            response.raise_for_status()
            data = response.json()
            require(data['evidence_scope']==scope and not data['decision_audit']['provider_attempts'], 'Incorrect evidence scope or remote call')
            if scope == 'investigation':
                require(data['additional_evidence']['agentic_risk_pct'] is not None, 'Agent K evidence missing')
                require(any(s['stage'].startswith('Agent tool') for s in data['telemetry']['stages']), 'Agent tools missing from decision log')
            else:
                require(data['additional_evidence'] is None, 'Quick mode unexpectedly ran investigation')
        return {'scopes':['quick','investigation'], 'source':'local_policy'}
    check('Custom decision uses the selected evidence scope', decision_scopes)
    def review_handoff():
        mismatch = SCENARIOS[4][2]
        results = {}
        for scope, expected in (('quick', 'ROUTINE_REVIEW'), ('investigation', 'MANUAL_REVIEW')):
            response = session.post(base+'/api/decision/custom', json={**mismatch,
                'decision_provider':'heuristic', 'decision_evidence_scope':scope}, timeout=25)
            response.raise_for_status()
            data = response.json()
            handoff = data['review_handoff']
            require(handoff['route']==expected and handoff['decision_route']=='ROUTINE_REVIEW', 'Handoff lost a referral')
            require(any(s['stage']=='Review handoff' for s in data['telemetry']['stages']), 'Handoff log missing')
            if scope == 'investigation':
                require(any('RULE_AGE_SPECIALTY_CONCORDANCE' in c['source'] for c in handoff['checks']),
                        'Age and specialty verification missing from the handoff')
            results[scope] = handoff
        return results
    check('Review handoff preserves Agent K referral and exposes source checks', review_handoff)
    if args.live_llm:
        for label, model, fields, scope in (
            ('Respan', 'respan/span-01-lite:free', SCENARIOS[0][2], 'quick'),
            ('Parallel', 'parallel/decisions-fast:free', SCENARIOS[3][2], 'investigation'),
            ('Automatic', None, SCENARIOS[4][2], 'investigation'),
        ):
            def live_call(model=model, fields=fields, scope=scope):
                body={**fields,'decision_provider':'openrouter','decision_evidence_scope':scope}
                if model:
                    body['decision_model_id']=model
                response=session.post(base+'/api/decision/custom',json=body,timeout=30)
                response.raise_for_status()
                data=response.json()
                audit=data['decision_audit']
                attempts = audit['provider_attempts']
                allowed = {'respan/span-01-lite:free', 'parallel/decisions-fast:free'}
                require(all(a['endpoint']=='alpha/decisions' and a['requested_model'] in allowed for a in attempts), 'Unexpected route')
                if model:
                    require(all(a['requested_model']==model for a in attempts), 'Exact selection was replaced')
                if audit['decision_source']=='live_decisions':
                    require(0 <= audit['decision_probability'] <= 1 and any(a['status']=='valid' for a in attempts),
                            'Typed answer or endpoint evidence missing')
                else:
                    require(audit['decision_source']=='local_policy' and audit.get('provider_fallback_reason'), 'Fallback missing')
                require(audit['requires_human_review'], 'Human review flag missing')
                return {'decision_source':audit['decision_source'],'model_used':audit.get('model_used'),'verdict':audit['verdict'],
                        'decision_probability':audit.get('decision_probability'),'actual_provider':audit.get('provider'),
                        'attempts':attempts,'latency_s':audit.get('latency_seconds'),'fallback_reason':audit.get('provider_fallback_reason')}
            check(f'Live custom decision call: {label}',live_call)
    def simulation():
        response=session.post(base+'/api/simulate',json=claim,timeout=20)
        data=response.json()
        require(response.status_code==200 and data['method']=='six_model_inference','Mock simulation')
        require(abs(sum(data['model_scores'].values())/6-data['consensus_risk'])<1e-10,'Mean mismatch')
        return {'risk':data['consensus_risk']}
    check('Read-only what-if uses actual checkpoint inference',simulation)
    for payload in ['{"ClaimAmount":Infinity}','{"ClaimAmount":NaN}','{"PatientAge":-1}','{"ClaimDate":"2024-02-30"}','{"ProviderSpecialty":"Unknown"}','{"ClaimStatus":"Approved"}','{"ClaimLegitimacy":"Fraud"}']:
        def invalid(payload=payload):
            response=session.post(base+'/api/evaluate',data=payload,headers={'Content-Type':'application/json'},timeout=15)
            require(response.status_code==422,f'Invalid input produced{response.status_code}')
            require(all('input' not in error for error in response.json()['detail']),'Raw input leaked in validation errors')
        check('Live malformed input '+payload,invalid)
    def batch():
        response=session.post(base+'/api/batch/evaluate',json={'claims':[claim,{**claim,'ClaimAmount':0,'PatientIncome':0}]},timeout=30)
        require(response.status_code==200,response.text[:200])
        require(response.json()['summary']['total_claims']==2,'Batch count')
        return response.json()['summary']
    check('Two-row live vectorized portfolio',batch)
    def benchmark_portfolio():
        claims = get('/api/batch/sample-portfolio')
        require(len(claims) == 20 and sum(row['ground_truth'] == 'Fraud' for row in claims) == 10,
                'Sample portfolio is not balanced')
        require(len({row['ClaimAmount'] for row in claims}) > 1, 'Sample portfolio used default amounts')
        response = session.post(base+'/api/batch/evaluate', json={'claims': claims}, timeout=30)
        require(response.status_code == 200, response.text[:300])
        data = response.json()
        require(len({row['consensus_risk_pct'] for row in data['adjudicated_claims']}) > 1,
                'All sample rows received the same risk score')
        return data['summary']
    check('Twenty-row benchmark portfolio preserves claim diversity', benchmark_portfolio)
    def chat():
        response=session.post(base+'/api/chat',json={'message':'Explain risk for this synthetic demonstration claim','target':'all','claim_data':claim},timeout=45)
        require(response.status_code==200,response.text[:300])
        require(len(response.json()['responses'])==4,'Four response cards missing')
        return {'response_cards':4}
    check('Grounded chat answers from all four approaches',chat)
    def agentic():
        data=session.post(base+'/api/agentic/investigate',json=claim,timeout=30).json()
        inv=data['investigation']
        require(len(inv['agent_tools'])>=7,'Incomplete investigation')
        require(all(t.get('started_at') for t in inv['agent_tools']),'Tool timestamps missing')
        require(len(inv['plan'])>=8,'Agent plan missing')
        require(inv['review_route'] in ('ESCALATE_TO_SIU','MANUAL_REVIEW','ROUTINE_REVIEW'),'Review route missing')
        require(len(data['telemetry']['stages'])>=len(inv['agent_tools']),'Agent log boxes missing')
        return {'tools':[t['tool'] for t in inv['agent_tools']],'route':inv['review_route'],'fused_pct':inv['agentic_risk_pct']}
    check('Agent K: seven core tools, reflection plan, timestamps and log boxes',agentic)
    if args.live_llm:
        def gemini_investigations():
            records = []
            for label, _, fields in (SCENARIOS[0], SCENARIOS[3], SCENARIOS[4]):
                response = session.post(base+'/api/agentic/investigate', json={**fields, 'agent_reasoning':'gemini'}, timeout=70)
                response.raise_for_status()
                data = response.json()
                inv = data['investigation']
                synthesis = inv['synthesis']
                require(synthesis['review_route']==inv['review_route'], 'Synthesis changed the measured review route')
                require(bool(synthesis['evidence_summary']) and bool(synthesis['review_actions']), 'Missing synthesis evidence')
                require(any(s['stage']=='Agent K synthesis' for s in data['telemetry']['stages']), 'Synthesis log missing')
                records.append({'scenario':label,'source':synthesis['decision_source'],'model':synthesis['model_used'],
                    'provider':synthesis.get('provider'),'route':inv['review_route'],'attempts':synthesis['provider_attempts'],
                    'latency_ms':data['telemetry']['total_latency_ms']})
            return records
        check('Agent K Gemini synthesis on three varied claims', gemini_investigations)
    if args.legacy:
        for origin,path in [('http://127.0.0.1:8000','/health'),(gateway_url,'/api/health'),('http://127.0.0.1:5173','/'),('http://127.0.0.1:8020','/health')]:
            check('Legacy service '+origin,lambda origin=origin,path=path:require(session.get(origin+path,timeout=15).status_code==200,'Service unavailable'))
        def legacy_agentic():
            response = session.post(gateway_url+'/agentic/predict', json=claim, timeout=20)
            require(response.status_code == 200, response.text[:200])
            data = response.json()
            require(data.get('served_by') == 'approach3-service-8020' and len(data.get('audit_trail', [])) == 6,
                    'Separate Agentic service did not execute all six stages')
            return {'served_by': data['served_by'], 'stages':len(data['audit_trail'])}
        check('Gateway reaches the separate six-stage Agentic service',legacy_agentic)
        for family,names in [('ml',['LogisticRegression','RandomForest','XGBoost','SVM','GradientBoosting','DenseMLP']),('dl',['MLP','ResidualMLP','CNN1D','TabTransformer','Autoencoder'])]:
            for name in names:
                def predict(family=family,name=name):
                    outputs = []
                    for label, _, fields in (SCENARIOS[0], SCENARIOS[3], SCENARIOS[9]):
                        direct=session.post(f'http://127.0.0.1:8000/predict/{family}',params={'model':name},json=fields,timeout=30)
                        gateway=session.post(f'{gateway_url}/api/{family}/predict',params={'model':name},json=fields,timeout=30)
                        require(direct.ok and gateway.ok,f'{label}: direct={direct.status_code} gateway={gateway.status_code}')
                        a,b=direct.json(),gateway.json()
                        require(a['model_name']==b['model_name']==name and a.get('model_version') and a['feature_count']==29, 'Checkpoint metadata missing')
                        require(0<=a['fraud_score']<=1 and abs(a['fraud_score']-b['fraud_score'])<1e-6, 'Gateway disagrees with checkpoint service')
                        outputs.append({'scenario':label,'score':a['fraud_score'],'prediction':a['prediction']})
                    require(len({o['score'] for o in outputs})>1, 'Model returned a constant score across samples')
                    return {'model_version':a['model_version'],'direct_and_gateway':outputs}
                check(f'Gateway real {family} inference: {name}',predict)
        for family in ['ml','dl']:
            def bad(family=family):
                response=session.post(f'{gateway_url}/api/{family}/predict',data=json.dumps({**claim,'ClaimAmount':float('inf')}),headers={'Content-Type':'application/json'},timeout=20)
                # Express correctly rejects invalid JSON Infinity before forwarding.
                require(response.status_code in [400,422],f'Nonfinite gateway status{response.status_code}')
            check(f'Gateway rejects nonfinite {family} amount',bad)
    report={'generated_at':datetime.now(timezone.utc).isoformat(),'scope':'core live website and model API functionality','passed':sum(x['passed'] for x in results),'failed':sum(not x['passed'] for x in results),'checks':results,'scenario_results':scenario_rows}
    out=ROOT/'evaluation'/'live_system_validation.json';out.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(f'RESULT: {report["passed"]} passed; {report["failed"]} failed. Evidence: {out}')
    return int(report['failed']>0)

if __name__=='__main__':raise SystemExit(main())
