"""Repeatable in-process integration checks against an isolated SQLite snapshot.

This suite checks actual checkpoints, validation, persistence, documents and XAI.
It deliberately forces local rules: cloud availability is a separate experiment.
Run from any directory with the repository's Python environment.
"""
from __future__ import annotations

import json
import hashlib
import os
import sqlite3
import sys
import tempfile
import time
from datetime import datetime, timezone
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Explicit fictional fixture. These values previously came from demo schema
# defaults; production intake must now reject missing patient evidence.
CONTROL = {'PatientAge':45,'PatientGender':'F','PatientIncome':55000.,'PatientMaritalStatus':'Married',
           'PatientEmploymentStatus':'Employed','ProviderSpecialty':'Cardiology','ClaimType':'Inpatient',
           'ClaimSubmissionMethod':'Online','ClaimAmount':12500.,'ClaimDate':'2024-03-15','Cluster':1}


def main() -> int:
    # Explicit shell values win over dotenv. This suite must never use live keys.
    for provider in ('OPENROUTER', 'GROQ', 'GEMINI', 'FIREWORKS', 'GOOGLE', 'OPENAI'):
        for suffix in ('API_KEY', 'FALLBACK_KEY', 'KEY_POOL', 'API_KEYS'):
            os.environ[f'{provider}_{suffix}'] = ''
    for variable in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'TORCH_NUM_THREADS'):
        os.environ[variable] = '1'
    results = []
    started = time.perf_counter()
    report_path = ROOT / 'evaluation' / 'webapp_validation.json'
    with tempfile.TemporaryDirectory(prefix='claim-fraud-tests-') as temporary:
        snapshot = Path(temporary) / 'test.db'
        source = ROOT / 'database' / 'claims_decision.db'
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(snapshot)) as dst:
            src.backup(dst)
        os.environ['DATABASE_PATH'] = str(snapshot)
        from fastapi.testclient import TestClient
        from webapp.app import SAVED_INTAKE_FIELDS, app, get_loaded_resources
        from src.database import get_all_benchmark_claims
        from src.xai import explain_single_claim
        import numpy as np

        def check(name, action):
            begin = time.perf_counter()
            try:
                action()
                result = {'name': name, 'passed': True}
                print(f'[PASS] {name}')
            except Exception as exc:
                result = {'name': name, 'passed': False, 'error': f'{type(exc).__name__}: {exc}'}
                print(f'[FAIL] {name}: {result["error"]}')
            result['latency_ms'] = round((time.perf_counter() - begin) * 1000, 2)
            results.append(result)

        def require(condition, message):
            if not condition:
                raise AssertionError(message)

        with TestClient(app, raise_server_exceptions=False) as client:
            def get_json(path, status=200):
                response = client.get(path)
                require(response.status_code == status, f'{path}: HTTP {response.status_code}, expected {status}')
                return response.json()

            def health():
                data = get_json('/api/health')
                require(len(data['models_loaded']) == 6 and data['features_count'] == 29, str(data))
                require(data['database_connected'], 'Database unavailable')
            check('Six checkpoint models, 29 features and SQLite health', health)
            check('Unified HTML with logs and submission evidence', lambda: require(all(s in client.get('/').text for s in ['pipelineLogBoxes', 'validationPanel', 'ws-panel-dl', 'ws-panel-agentic', 'ws-panel-gemini', 'ws-panel-library', 'ws-panel-decision', 'customDecisionPanel', 'aboutProjectPanel']), 'Workspace/log controls missing'))
            for path in ['/static/app.css', '/static/vendor/chart.umd.js', '/static/vendor/fontawesome.css', '/static/research.js', '/api/claims/samples', '/api/benchmarks', '/api/experiments/matrix', '/api/deep-learning/summary', '/api/dataset/summary', '/api/validation/latest']:
                check(f'GET {path}', lambda path=path: require(client.get(path).status_code == 200, path))

            def library_previews():
                receipt=json.loads((ROOT.parent/'submission/results/document_verification.json').read_text())
                paper=ROOT/'paper/IEEE_RESEARCH_PAPER.pdf'
                require(receipt['files']['Approch-1/paper/IEEE_RESEARCH_PAPER.pdf']['sha256']==hashlib.sha256(paper.read_bytes()).hexdigest(), 'Paper receipt hash is stale')
                for key, expected in [('paper', receipt['pdf_pages']), ('presentation', 18), ('report', None), ('technical', None), ('statement', None)]:
                    info = get_json(f'/api/library/{key}')
                    pages = info['pages']
                    require(pages == expected if expected else pages > 0, f'{key} page count: {pages}')
                    image = client.get(f'/api/library/{key}/page/{pages}')
                    require(image.status_code == 200 and image.content.startswith(b'\x89PNG\r\n\x1a\n'), f'{key} preview')
                    require(client.get(f'/api/library/{key}/page/{pages + 1}').status_code == 404, f'{key} page bounds')
                for key in ['report-word', 'paper-word']:
                    blocks = get_json(f'/api/library/{key}')['blocks']
                    require(any(block['kind'] == 'paragraph' for block in blocks), f'{key} preview content')
                for key in ['viva', 'logbook', 'improvements', 'latex']:
                    require(bool(get_json(f'/api/library/{key}')['text'].strip()), f'{key} preview content')
                require(client.get('/api/library/.env').status_code == 404, 'Library exposes arbitrary files')
                bill = get_json('/api/benchmark/bills/BENCH-1001/preview')
                require(bill['pages'] > 0, 'Benchmark bill metadata missing')
                require(client.get('/api/benchmark/bills/BENCH-1001/preview/page/1').content.startswith(b'\x89PNG'), 'Benchmark bill preview missing')
            check('In-site submission library renders all eleven documents and bounds page access', library_previews)

            # Guests may browse evidence but cannot run models or read private data.
            def guest_boundaries():
                for path in ['/api/evaluate', '/api/agentic/investigate', '/api/simulate', '/api/decision/custom']:
                    require(client.post(path, json={**CONTROL,'ClaimAmount':500}).status_code == 401, f'{path} open to guests')
                require(client.post('/api/batch/evaluate', json={'claims': [{'ClaimAmount': 1}]}).status_code == 401, 'Batch open to guests')
                for path in ['/api/claims/recent', '/api/users', '/api/diagnostics/requests', '/api/claims/my-history']:
                    require(client.get(path).status_code == 401, f'{path} open to guests')
                require(client.post('/api/chat', json={'message': 'Explain this', 'claim_data': {**CONTROL,'ClaimAmount':900}}).status_code == 401, 'Model chat open to guests')
                require(client.post('/api/chat', json={'message': 'Why PR-AUC?'}).status_code == 200, 'Public project guide blocked')
                require(client.get('/api/figures/..%2F..%2F.env').status_code == 404, 'Figure path traversal')
            check('Guest boundaries: model routes and private data need sign-in', guest_boundaries)
            check('Unauthenticated saved history protected', lambda: require(client.get('/api/claims/my-history').status_code==401,'History exposed'))

            def demo_sign_in():
                response = client.post('/api/auth/demo')
                require(response.status_code == 200, response.text)
                require('httponly' in response.headers.get('set-cookie', '').lower(), 'Demo cookie readable from JavaScript')
                require(get_json('/api/auth/me')['authenticated'], 'Demo session missing')
                require(all('email' not in u for u in get_json('/api/users')), 'Directory leaks e-mail addresses')
            check('Localhost demo reviewer sign-in and e-mail-free directory', demo_sign_in)

            def decision_catalogue():
                data = get_json('/api/decision/models')
                require(set(data['providers']) == {'openrouter'}, str(data['providers']))
                require({item['id'] for item in data['openrouter_free_models']} ==
                        {'respan/span-01-lite:free', 'parallel/decisions-fast:free'}, 'Unexpected decision models')
                require(all('key' not in k or isinstance(v, (int, bool)) for p in data['providers'].values() for k, v in p.items()), 'Key material exposed')
                require(client.post('/api/decision/custom', json={**CONTROL,'ClaimAmount':900,'decision_provider':'openrouter','decision_model_id':'openai/gpt-5'}).status_code == 422, 'Paid model accepted')
                require(client.post('/api/decision/custom', json={**CONTROL,'ClaimAmount':900,'decision_provider':'openrouter','decision_model_id':'bad model id'}).status_code == 422, 'Malformed model id accepted')
                require(client.post('/api/decision/custom', json={**CONTROL,'decision_provider':'gemini'}).status_code == 422, 'Legacy decision provider accepted')
                local = client.post('/api/decision/custom', json={**CONTROL,'ClaimAmount':900,'decision_provider':'heuristic'})
                require(local.status_code == 200 and local.json()['decision_audit']['decision_source'] == 'local_policy', local.text[:300])
                decision_stage = next(s for s in local.json()['telemetry']['stages'] if s['stage'] == 'Decision model')
                require(decision_stage['status'] == 'LOCAL', 'Local decision mislabelled as cloud PASS')
            check('Decision catalogue, custom-call validation and honest local status', decision_catalogue)

            core = []
            def core_cases():
                core.extend(c for c in get_json('/api/benchmark/all') if c['is_mock_sample'] == 1)
                require(len(core) == 100, f'Expected 100 core claims, got {len(core)}')
                require(sum(c['ground_truth_label'] == 1 for c in core) == 50, 'Expected 50 fraud and 50 legitimate')
                require(len({c['claim_reference'] for c in core}) == 100, 'Duplicate benchmark references')
            check('Exactly 100 core cases with balanced labels and unique references', core_cases)
            if core:
                def bill_integrity():
                    for claim in core:
                        response = client.get(f'/api/benchmark/bills/{claim["id"]}')
                        require(response.status_code == 200 and response.content.startswith(b'%PDF-'), f'Invalid bill for {claim["id"]}')
                    require(len(list((ROOT/'database'/'benchmark_bills').glob('BILL-BENCH-*.pdf'))) == 100, 'Expected exactly 100 core PDFs')
                check('All 100 benchmark billing download signatures', bill_integrity)
                bill = client.get(f'/api/benchmark/bills/{core[0]["id"]}').content
                check('Parse a generated billing PDF', lambda: require(client.post('/api/bills/parse-upload', files={'file': ('sample.pdf', bill, 'application/pdf')}).status_code == 200, 'PDF extraction failed'))
                check('Paired PDF field verification', lambda: get_json(f'/api/benchmark/bills/{core[0]["id"]}/verify'))
            check('Reject content disguised as a PDF', lambda: require(client.post('/api/bills/parse-upload', files={'file': ('bad.pdf', b'not a PDF', 'application/pdf')}).status_code == 400, 'Invalid PDF accepted'))

            cases = [
                {'PatientAge': 8, 'ProviderSpecialty': 'Pediatrics', 'ClaimType': 'Routine', 'ClaimAmount': 380, 'PatientIncome': 62000, 'Cluster': 0},
                {'PatientAge': 68, 'ProviderSpecialty': 'Cardiology', 'ClaimType': 'Inpatient', 'ClaimAmount': 24500, 'PatientIncome': 28000, 'Cluster': 1},
                {'PatientAge': 45, 'ClaimAmount': 0, 'PatientIncome': 0, 'Cluster': 3},
                {'PatientAge': 120, 'ClaimAmount': 1000000, 'PatientIncome': 10000, 'ClaimSubmissionMethod': 'Phone', 'Cluster': 2},
            ]
            cases = [{**CONTROL,**case} for case in cases]
            for index, fields in enumerate(cases):
                def evaluate(fields=fields):
                    response = client.post('/api/evaluate', json={**fields, 'decision_provider': 'heuristic'})
                    require(response.status_code == 200, response.text[:500])
                    data = response.json()
                    require(len(data['ml_evaluations']) == 6, 'Missing ML models')
                    require(len(data['dl_evaluations']['models']) == 5, str(data['dl_evaluations']))
                    require(len(data['agentic_evaluation']['agent_tools']) >= 4, 'Incomplete agent tools')
                    require(data['decision_audit']['decision_source'] == 'local_policy', 'Unexpected cloud route')
                    require(data['requires_human_review'], 'Missing research review disclaimer')
                    require(len(data['telemetry']['stages']) == 9 and any(
                        stage['stage'] == 'Review handoff' for stage in data['telemetry']['stages']),
                        'Incomplete stage timings')
                    require(all(s['latency_ms'] >= 0 for s in data['telemetry']['stages']), 'Invalid latency')
                    decision_stage = next(s for s in data['telemetry']['stages'] if s['stage'] == 'Decision support')
                    require(decision_stage['status'] == 'LOCAL', 'Local rules reported as a cloud PASS')
                    require(data['four_paradigms']['voting_paradigms'] == 4, 'Missing paradigm vote')
                    require(all(t.get('started_at') for t in data['agentic_evaluation']['agent_tools']), 'Agent tool timestamps missing')
                    require(data['agentic_evaluation']['review_route'] in ('ESCALATE_TO_SIU', 'MANUAL_REVIEW', 'ROUTINE_REVIEW'), 'Agent route missing')
                    stored = get_json(f'/api/claims/{data["claim_id"]}')
                    require(len(stored['evaluations']) == 11, f'Expected 11 persisted inferences, got {len(stored["evaluations"])}')
                    require(stored['adjudication_audit']['run_log']['stages'] == data['telemetry']['stages'], 'Run log not persisted')
                    require(stored['user_id'] == get_json('/api/auth/me')['user']['id'], 'Claim not attributed to the session user')
                    require(data['request_id'] == response.headers['X-Request-ID'], 'Correlation ID mismatch')
                check(f'Diverse claim {index+1}: ML, DL, Agent K, decision, XAI, persistence and timings', evaluate)

            for fields in [{'PatientAge':-1}, {'PatientAge':121}, {'ClaimAmount':-1}, {'PatientGender':'invalid'}, {'ProviderSpecialty':'Unknown'}, {'ClaimDate':'2024-02-30'}, {'ClaimDate':'yesterday'}, {'Cluster':4}, {'decision_provider':'typo'}, {'feature_track':'typo'}, {'ClaimStatus':'Denied'}, {'ClaimLegitimacy':'Fraud'}]:
                check(f'Reject malformed input {next(iter(fields))}={next(iter(fields.values()))}', lambda fields=fields: require(client.post('/api/evaluate', json={**CONTROL,**fields}).status_code == 422, 'Malformed input accepted'))
            check('Reject nonfinite amount', lambda: require(client.post('/api/evaluate', content=json.dumps({**CONTROL,'ClaimAmount':float('inf')}), headers={'Content-Type':'application/json'}).status_code == 422, 'Nonfinite input accepted'))

            def simulate():
                data = client.post('/api/simulate', json={**CONTROL,'ClaimAmount':5000}).json()
                require(data['method'] == 'six_model_inference', 'Not actual inference')
                require(abs(data['consensus_risk'] - np.mean(list(data['model_scores'].values()))) < 1e-10, 'Consensus mismatch')
            check('What-if slider runs real read-only model inference', simulate)
            check('Empty batch rejected', lambda: require(client.post('/api/batch/evaluate',json={'claims':[]}).status_code==400, 'Empty batch accepted'))
            check('Invalid batch row rejected', lambda: require(client.post('/api/batch/evaluate',json={'claims':[{**CONTROL,'PatientAge':-10}]}).status_code==422, 'Invalid batch accepted'))
            def batch():
                portfolio = get_json('/api/batch/sample-portfolio')
                saved = {row['id']: row for row in get_all_benchmark_claims(include_indian=False)}
                require(len(portfolio) == 20 and sum(row['ground_truth'] == 'Fraud' for row in portfolio) == 10,
                        'Sample portfolio must have 10 cases per class')
                require(len({row['ClaimAmount'] for row in portfolio}) > 1, 'Sample claim amounts were replaced')
                for row in portfolio:
                    require(all(row[field] == saved[row['claim_id']][column]
                                for field, column in SAVED_INTAKE_FIELDS.items()), 'Sample inputs differ from saved claim')
                response = client.post('/api/batch/evaluate',json={'claims':cases})
                require(response.status_code==200, response.text[:300])
                data=response.json()
                require(data['summary']['total_claims']==4, 'Batch count mismatch')
                require(data['requires_human_review'], 'Missing review requirement')
                for row, claim in zip(data['adjudicated_claims'], cases):
                    single=client.post('/api/simulate',json=claim).json()
                    require(abs(row['consensus_risk_pct']-single['consensus_risk']*100)<0.051, 'Batch/single model mismatch')
            check('Batch preserves sample fields and matches four individual model evaluations', batch)

            def attribution():
                res=get_loaded_resources()
                x=np.load(ROOT/'data/processed/X_test.npy')[:1]
                model=res['models']['RandomForest']
                exp=explain_single_claim(x,res['feature_names'],res['baseline_vector'],model)
                require(exp['method']=='grouped_training_mean_replacement' and not exp['is_causal'], 'Mislabelled XAI')
                baseline=np.asarray(res['baseline_vector']).reshape(-1)
                for item in exp['all_attributions']:
                    indices=[i for i,name in enumerate(res['feature_names']) if name.split('_',1)[0]==item['feature']]
                    replacement=x.copy(); replacement[0,indices]=baseline[indices]
                    expected=float(model.predict_proba(x)[0,1]-model.predict_proba(replacement)[0,1])
                    require(abs(expected-item['impact_score'])<1e-5, 'Attribution does not match measured perturbation')
            check('Every local XAI contribution matches actual model response', attribution)

            def agentic_workbench():
                response = client.post('/api/agentic/investigate', json=cases[1])
                require(response.status_code == 200, response.text[:300])
                inv = response.json()['investigation']
                require(len(inv['agent_tools']) >= 7 and len(inv['plan']) >= 8, 'Agent plan/tools incomplete')
                require(inv['model_comparison']['missing_signals'] == [], f"Unexpected missing signals {inv['model_comparison']['missing_signals']}")
                require(len(response.json()['telemetry']['stages']) >= 10, 'Agentic log boxes missing')
            check('Agent K tools, reflection plan and per-tool log boxes', agentic_workbench)

            def unavailable_training_retrieval():
                with patch('src.agentic_engine.find_similar_historical_claims', side_effect=OSError):
                    response = client.post('/api/agentic/investigate', json=cases[1])
                require(response.status_code == 200, 'Retrieval failure interrupted the investigation')
                inv = response.json()['investigation']
                tools = {tool['tool']: tool for tool in inv['agent_tools']}
                require(tools['find_similar_claims']['status'] == 'DEGRADED', 'Retrieval failure not logged')
                require(tools['run_ml_predictions']['status'] == 'SUCCESS', 'Healthy ML evidence lost')
                require('Historical_KNN_Rate' in inv['model_comparison']['missing_signals'], 'Unavailable signal used')
                require(any(c['source'] == 'Evidence coverage' and 'find similar claims' in c['action']
                            for c in inv['review_checks']), 'Reviewer was not told which evidence failed')
            check('Agent K keeps model evidence after an unavailable training retrieval', unavailable_training_retrieval)

            def fusion_unchanged_when_complete():
                from src.agentic_engine import fuse_agentic_signals
                signals = {'Intake_ML_28_NoCluster': 80.0, 'Baseline_ML_29': 60.0, 'PyTorch_DL_29': 40.0,
                           'Deterministic_Rules': 33.0, 'Historical_KNN_Rate': 20.0}
                expected = round(0.30*80 + 0.25*60 + 0.20*40 + 0.15*33 + 0.10*20, 1)
                require(fuse_agentic_signals(signals)['fused_pct'] == expected, 'Benchmark fusion changed')
                partial = fuse_agentic_signals({**signals, 'PyTorch_DL_29': None})
                require(partial['missing_signals'] == ['PyTorch_DL_29'] and abs(sum(partial['weights_used'].values()) - 1) < 1e-3, 'Missing DL not renormalised')
            check('Agent K fusion: published weights unchanged, missing signals renormalised', fusion_unchanged_when_complete)

            def decision_audit_binding():
                from unittest.mock import patch
                fields = {**cases[0], 'decision_provider': 'heuristic'}
                claim_id = client.post('/api/evaluate', json=fields).json()['claim_id']
                with patch('src.decision_model.requests.post') as post:
                    changed = client.post('/api/decision/custom', json={**fields, 'ClaimAmount': 9999, 'claim_id': claim_id})
                    require(changed.status_code == 409, 'Decision attached to different intake data')
                    response = client.post('/api/decision/custom', json={**fields, 'claim_id': claim_id})
                    post.assert_not_called()
                require(response.status_code == 200, response.text[:300])
                result = response.json()
                require(result['saved_to_claim_id'] == claim_id, 'Matching claim did not receive audit')
                require(result['decision_audit']['decision_source'] == 'local_policy', 'Wrong decision source')
                decision_stage = next(s for s in result['telemetry']['stages'] if s['stage'] == 'Decision model')
                require(decision_stage['status'] == 'LOCAL', 'Local decision mislabeled')
            check('Decision-only run stays local and audit attaches only to matching saved inputs', decision_audit_binding)

            def agentic_unavailable():
                from unittest.mock import patch
                from src.agentic_engine import run_agentic_investigation
                with patch('src.agentic_engine.find_similar_historical_claims', return_value={'ready': False, 'neighbors': []}):
                    result = run_agentic_investigation(cases[0], ml_results={}, dl_suite={}, intake_suite={'ready': False})
                require(result['review_route'] == 'MANUAL_REVIEW', 'Insufficient evidence routed to routine review')
                evidence = ' '.join(result['evidence_vs_narrative']['observed_quantitative_evidence'])
                require('K-NN evidence unavailable' in evidence, 'Missing neighbors presented as an observed rate')
            check('Agent K routes insufficient supervised evidence to manual review', agentic_unavailable)

            def partial_checkpoint():
                from app.services.dl_service import predict_dl

                def one_unavailable(claim, name):
                    if name == 'CNN1D':
                        raise FileNotFoundError('Unavailable checkpoint fixture')
                    return predict_dl(claim, name)

                with patch('app.services.dl_service.predict_dl', side_effect=one_unavailable):
                    response = client.post('/api/evaluate', json=cases[0])
                require(response.status_code == 200, response.text[:200])
                result = response.json()
                suite = result['dl_evaluations']
                require(len(suite['models']) == 4 and suite['unavailable_models'] == ['CNN1D'], 'Healthy checkpoints were lost')
                require(all(row['model_version'] and row['feature_count'] == 29
                            for row in [*result['ml_evaluations'].values(), *suite['models'].values()]),
                        'Checkpoint provenance missing from evaluator')
                tool = next(t for t in result['agentic_evaluation']['agent_tools'] if t['tool'] == 'run_dl_predictions')
                require(tool['status'] == 'DEGRADED' and 'CNN1D=unavailable' in tool['summary'],
                        'Agent K treated a missing score as measured evidence')
            check('Missing neural checkpoint preserves healthy scores and degrades Agent K evidence', partial_checkpoint)

            def private_claims():
                own = client.post('/api/evaluate', json={**cases[0], 'decision_provider': 'heuristic'}).json()['claim_id']
                require(client.get(f'/api/claims/{own}/log').status_code == 200, 'Owner cannot read run log')
                dossier = f'/api/claims/{own}/dossier/preview'
                require(get_json(dossier)['pages'] > 0, 'Owner cannot preview dossier')
                page = client.get(dossier + '/page/1')
                require(page.content.startswith(b'\x89PNG') and 'no-store' in page.headers.get('cache-control', ''),
                        'Private dossier page missing or cacheable')
                client.post('/api/auth/logout')
                require(client.get(f'/api/claims/{own}').status_code == 401, 'Guest can read a private claim')
                require(client.get(f'/api/claims/{own}/dossier').status_code == 401, 'Guest can download a private dossier')
                require(client.get(dossier + '/page/1').status_code == 401, 'Guest can preview a private dossier')
                require(client.get(f'/api/claims/{core[0]["id"]}').status_code == 200 if core else True, 'Benchmark claim not public')
                client.post('/api/auth/demo')
            check('Private claims and dossiers are owner-only; benchmark claims stay public', private_claims)
            def authentication():
                payload={'username':'integration_test','full_name':'Synthetic Test Student','email':'integration@example.invalid','password':'SyntheticDemoOnly123!'}
                from src.privacy import PRIVACY_NOTICE_VERSION
                payload.update(consent_account=True, adult_confirmed=True, notice_version=PRIVACY_NOTICE_VERSION)
                registered=client.post('/api/auth/register',json=payload)
                require(registered.status_code==200, registered.text)
                require('httponly' in registered.headers.get('set-cookie','').lower(),'Session cookie is readable from JavaScript')
                require(get_json('/api/auth/me')['authenticated'],'Registration session absent')
                require(client.post('/api/auth/register',json=payload).status_code==400,'Duplicate account accepted')
                require(client.post('/api/auth/logout').status_code==200,'Logout failed')
                require(not get_json('/api/auth/me')['authenticated'],'Session persists after logout')
                require(client.post('/api/auth/login',json={'identifier':payload['username'],'password':'wrong'}).status_code==401,'Wrong password accepted')
                require(client.post('/api/auth/login',json={'identifier':payload['username'],'password':payload['password']}).status_code==200,'Valid login failed')
                require(client.get('/api/claims/my-history').status_code==200,'Signed-in history unavailable')
                from src.database import get_connection
                with closing(get_connection()) as conn:
                    from src.database import hash_session_token
                    row = conn.execute("SELECT u.password_hash, u.session_token, s.token_hash FROM users u JOIN user_sessions s ON s.user_id=u.id WHERE u.username='integration_test' AND s.token_hash=?",
                                       (hash_session_token(client.cookies.get('hf_session')),)).fetchone()
                require(row['password_hash'].startswith('pbkdf2_sha256$600000$'), 'Password not hashed with 600k PBKDF2')
                require(row['session_token'] is None and len(row['token_hash']) == 64 and client.cookies.get('hf_session') != row['token_hash'], 'Session digest contract violated')
                for _ in range(5):
                    client.post('/api/auth/login', json={'identifier': 'throttle_probe', 'password': 'wrong-password'})
                require(client.post('/api/auth/login', json={'identifier': 'throttle_probe', 'password': 'wrong-password'}).status_code == 429, 'Brute-force throttle missing')
            check('Registration, duplicate guard, HTTPOnly cookie, login, logout, history, hashing and throttling', authentication)

            def account_entry():
                client.post('/api/auth/logout')
                with patch('src.auth_and_chat.ENABLE_DEMO_LOGIN', False):
                    page = client.get('/').text
                    require('id="portalWorkspace" class="min-h-screen flex flex-col" hidden' in page, 'Dashboard exposed on entry')
                    require('Create Account' in page, 'Guest cannot open registration')
                    require(client.post('/api/auth/demo').status_code == 403, 'Demo account accepted in service mode')
                    require(client.post('/api/auth/login', json={'identifier':'dev_auditor','password':'HealthFraud@2026'}).status_code == 401,
                            'Seeded credential accepted in service mode')
                    body = {'username':'integration_gate','full_name':'Synthetic Gate Student',
                            'email':'integration-gate@example.invalid','password':'SyntheticGateOnly123!', 'sign_in':False}
                    from src.privacy import PRIVACY_NOTICE_VERSION
                    body.update(consent_account=True, adult_confirmed=True, notice_version=PRIVACY_NOTICE_VERSION)
                    created = client.post('/api/auth/register', json=body)
                    require(created.status_code == 200 and 'set-cookie' not in created.headers, 'Registration started a session')
                    require(not get_json('/api/auth/me')['authenticated'], 'New account signed in before login')
                    require(client.post('/api/evaluate', json=CONTROL).status_code == 401, 'Account gate allowed a guest evaluation')
                    require(client.post('/api/auth/login', json={'identifier':body['username'], 'password':body['password']}).status_code == 200,
                            'New account could not sign in')
                    require('id="portalWorkspace" class="min-h-screen flex flex-col" hidden' not in client.get('/').text,
                            'Dashboard still hidden for an authenticated reviewer')
                    require(len(get_json('/api/users')) == 1, 'Directory included other accounts')
                    paths = [item['path'] for item in get_json('/api/diagnostics/requests')['items']]
                    require('/api/evaluate' not in paths, 'Request logs included another account')
            check('Account creation precedes login and service mode blocks seeded access', account_entry)
            def chat():
                response=client.post('/api/chat',json={'message':'Explain model risk for this synthetic claim','target':'all','claim_data':cases[0]})
                require(response.status_code==200, response.text[:500])
                require(len(response.json().get('responses',{}))==4,'Expected four grounded responses')
            check('All four model-chat answers from synthetic claim context', chat)
            def telemetry():
                data=get_json('/api/diagnostics/requests')
                require(bool(data['items']),'No request metadata')
                require(all(set(item)=={'request_id','timestamp','method','path','status','latency_ms'} for item in data['items']), 'Unexpected sensitive metadata field')
            check('Bounded request logs contain only approved metadata',telemetry)

    report={'generated_at':datetime.now(timezone.utc).isoformat(),'mode':'in_process_TestClient','database':'temporary SQLite backup; original records preserved','cloud_requests':0,'passed':sum(x['passed'] for x in results),'failed':sum(not x['passed'] for x in results),'duration_seconds':round(time.perf_counter()-started,3),'checks':results}
    report_path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(f'RESULT: {report["passed"]} passed; {report["failed"]} failed. Evidence: {report_path}')
    return 1 if report['failed'] else 0

if __name__=='__main__':
    raise SystemExit(main())
