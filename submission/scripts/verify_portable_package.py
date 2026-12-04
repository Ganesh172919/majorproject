"""Check a clean ZIP extraction without private data, then optional reproduction.

The extracted copy stays under ignored .build/ for local review. Nothing is
installed, and no cloud provider is contacted.
"""
from datetime import datetime, timezone
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile

from submission_policy import private_reason

ROOT=Path(__file__).resolve().parents[2]


def compare_cv(expected_path,actual_path):
    """Compare every fixed fold/configuration, rejecting missing or duplicate rows."""
    with expected_path.open(newline='') as stream:expected_rows=list(csv.DictReader(stream))
    with actual_path.open(newline='') as stream:actual_rows=list(csv.DictReader(stream))
    key=lambda row:(row['fold'],row['feature_set'],row['model'])
    expected_by_key={key(row):row for row in expected_rows};actual_by_key={key(row):row for row in actual_rows}
    if len(expected_rows)!=425 or len(actual_rows)!=425 or len(expected_by_key)!=425 or len(actual_by_key)!=425 or set(expected_by_key)!=set(actual_by_key):
        raise ValueError('Repeated-CV experiment coverage differs')
    maximum=0.0
    for identity,expected in expected_by_key.items():
        actual=actual_by_key[identity]
        if set(actual)!=set(expected):raise ValueError('Repeated-CV metric fields differ')
        for field in expected.keys()-{'fold','feature_set','model'}:
            original=float(expected[field]);value=float(actual[field]);maximum=max(maximum,abs(original-value))
            if not math.isfinite(original) or not math.isfinite(value) or not math.isclose(original,value,rel_tol=1e-9,abs_tol=.000011):
                raise ValueError('Repeated-CV numeric result differs: '+str(identity)+'/'+field)
    return maximum


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reproduce',action='store_true',help='Copy the authorized local workbook only into the private test extraction')
    parser.add_argument('--modern',action='store_true',help='Also replay modern checkpoints; requires --reproduce and the optional TabM dependencies')
    parser.add_argument('--supplement',action='store_true',help='Rerun all 425 supplementary CV fits and diagnostics; requires --reproduce')
    args=parser.parse_args()
    if args.modern and not args.reproduce:parser.error('--modern requires --reproduce')
    if args.supplement and not args.reproduce:parser.error('--supplement requires --reproduce')
    archive=ROOT/'submission/deliverables/Submission_Package.zip'
    archive_hash=hashlib.sha256(archive.read_bytes()).hexdigest()
    checksum=json.loads((ROOT/'submission/results/release_checksum.json').read_text(encoding='utf-8'))
    if checksum['sha256']!=archive_hash:raise ValueError('External release checksum differs from ZIP')
    destination=(ROOT/'.build/submission-audit'/('portable-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f'))).resolve()
    if not destination.is_relative_to((ROOT/'.build').resolve()):
        raise ValueError('Extraction destination escaped local build directory')
    destination.mkdir(parents=True)
    with ZipFile(archive) as bundle:
        names=bundle.namelist()
        if len(names)!=len(set(names)):raise ValueError('Duplicate ZIP entries')
        for name in names:
            if private_reason(name):raise ValueError('Private or unsafe ZIP entry: '+name)
        manifest=json.loads(bundle.read('submission/results/package_manifest.json'))
        expected={r['path'] for r in manifest['files']}|{'submission/results/package_manifest.json'}
        if expected!=set(names):raise ValueError('Manifest entry-set mismatch')
        for record in manifest['files']:
            if hashlib.sha256(bundle.read(record['path'])).hexdigest()!=record['sha256']:
                raise ValueError('Archive hash mismatch: '+record['path'])
        # Every protected document is required in the distributable, including
        # Markdown describing runtime directories named logs/.build/dossiers.
        baseline=[p for p in (ROOT/'documentation').rglob('*') if p.is_file()]+[ROOT/'SUBMISSION_VERIFICATION_REPORT.md']
        for path in baseline:
            if bundle.read(path.relative_to(ROOT).as_posix())!=path.read_bytes():
                raise ValueError('Protected document missing or changed in archive')
        bundle.extractall(destination)
    require_no_data=[destination/'Health Insurance Fraud Claims.xlsx',destination/'submission/data',
                     destination/'submission/results/predictions.csv',destination/'Approch-1/database/claims_decision.db']
    if any(p.exists() for p in require_no_data):raise ValueError('Private files leaked into extraction')
    env=os.environ.copy()
    env.update(OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2')
    for provider in ('OPENROUTER','GROQ','GEMINI','FIREWORKS','GOOGLE','OPENAI','XAI','TOGETHER'):
        for suffix in ('API_KEY','FALLBACK_KEY','KEY_POOL','API_KEYS'):
            env[provider+'_'+suffix]=''
    env['DATABASE_PATH']=str(destination/'private-reproduction.db')
    if args.modern and (ROOT/'.build/modern-deps').is_dir():
        env['TABM_PACKAGE_DIR']=str(ROOT/'.build/modern-deps')
    smoke="""import sys,json
from pathlib import Path
sys.path.insert(0,str(Path('submission/scripts').resolve()))
from fastapi.testclient import TestClient
from serve import app
from demo_inputs import EXAMPLES
from common import CLASSICAL,NEURAL
client=TestClient(app)
assert client.get('/').status_code==200
assert client.get('/api/health').status_code==200
count=0
for scenario in ['intake','baseline']:
 for name in CLASSICAL+NEURAL:
  for value in EXAMPLES.values():
   claim=value.copy()
   if scenario=='intake':claim.pop('Cluster')
   response=client.post('/api/predict',json=dict(scenario=scenario,model=name,claim=claim))
   assert response.status_code==200,(scenario,name,response.text)
   assert 0<=response.json()['score']<=1
   count+=1
print(json.dumps(dict(data_free_api_predictions=count,static_routes=2)))
"""
    result=subprocess.run([sys.executable,'-I','-c',smoke],cwd=destination,env=env,capture_output=True,text=True,check=True)
    smoke_result=json.loads(result.stdout.strip().splitlines()[-1])
    with (destination/'data-free-research-tests.log').open('w') as log:
        units=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests/research','-p','test_publication_study.py'],cwd=destination,env=env,stdout=log,stderr=subprocess.STDOUT)
    if units.returncode:raise RuntimeError('Data-free publication controls failed in clean extraction')
    unit_log=(destination/'data-free-research-tests.log').read_text()
    if 'Ran 9 tests' not in unit_log or '\nOK\n' not in unit_log:raise ValueError('Data-free research test coverage differs')
    reproduced=False
    reproduction={}
    if args.reproduce:
        source=ROOT/'Health Insurance Fraud Claims.xlsx'
        source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
        if source_hash!=json.loads((destination/'submission/results/run_manifest.json').read_text())['source_sha256']:
            raise ValueError('Local source differs from submitted training workbook')
        binaries={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in destination.rglob('*') if p.suffix in {'.joblib','.pt'}}
        shutil.copyfile(source,destination/source.name)
        commands=[['submission/scripts/restore_private_inputs.py','--legacy'],['submission/scripts/audit_research_results.py']]
        commands.append(['Approch-1/scripts/cross_paradigm_validation.py','--heldout-report','private-reproduction/legacy-holdout.json'])
        commands.append(['scripts/verify/verify_claim_intelligence.py','--offline'])
        commands.append(['scripts/verify/verify_major_agent.py','--offline'])
        commands.append(['scripts/verify/publication_study.py','--verify-only'])
        if args.modern:commands.append(['Approch-2-DL/scripts/train_modern_baseline.py','--verify-only'])
        if args.supplement:
            commands.extend([['submission/scripts/research_audit.py'],['submission/scripts/verify_research_supplement.py']])
        for command in commands:
            log_dir=destination/'private-reproduction';log_dir.mkdir(exist_ok=True)
            log_path=log_dir/(Path(command[0]).stem+'.log')
            print('Reproducing '+Path(command[0]).name,flush=True)
            with log_path.open('w',encoding='utf-8') as log:
                completed=subprocess.run([sys.executable,*command],cwd=destination,env=env,stdout=log,stderr=subprocess.STDOUT)
            if completed.returncode:
                raise RuntimeError('Portable reproduction failed: '+command[0]+'; inspect private log '+str(log_path))
        shared=json.loads((destination/'submission/results/research_verification.json').read_text())
        legacy=json.loads((destination/'private-reproduction/legacy-holdout.json').read_text())
        reference=json.loads((ROOT/'submission/results/workbook_replay_current.json').read_text())
        if legacy['workbook']['sha256']!=source_hash or legacy['split']['holdout']!=675 or len(legacy['metrics'])!=13:
            raise ValueError('Legacy replay source/cohort/output coverage differs')
        metric_fields=['precision','recall','f1','roc_auc','pr_auc']
        maximum_delta=0.0
        for expected in reference['metrics']:
            actual=next(row for row in legacy['metrics'] if row['model']==expected['model'])
            if actual['confusion_matrix']!=expected['confusion_matrix']:
                raise ValueError('Legacy confusion matrix differs: '+expected['model'])
            for key in metric_fields:
                if expected.get(key) is None:
                    if actual.get(key) is not None:raise ValueError('Legacy metric definition differs')
                    continue
                difference=abs(actual[key]-expected[key]);maximum_delta=max(maximum_delta,difference)
                if difference>1e-10:raise ValueError('Legacy holdout metric differs: '+expected['model']+'/'+key)
        if legacy['review_handoff']['referral_matrix']!=reference['review_handoff']['referral_matrix']:
            raise ValueError('Combined human-review referral matrix differs')
        reproduction.update(shared_checkpoints=shared['checkpoints_verified'],shared_metric_rows=shared['metric_rows_verified'],
            legacy_holdout_cases=legacy['split']['holdout'],legacy_model_and_policy_outputs=len(legacy['metrics']),
            legacy_maximum_metric_delta=maximum_delta,combined_review_matrix_matches=True)
        uncertainty=json.loads((destination/'private-reproduction/verify_claim_intelligence.log').read_text().strip().splitlines()[-1])
        reproduction.update(prediction_set_cases=uncertainty['prediction_set_cases'],
            prediction_set_empty_sets=uncertainty['empty_sets'],prediction_set_true_label_inclusions=uncertainty['true_label_inclusions'])
        major=json.loads((destination/'private-reproduction/verify_major_agent.log').read_text().strip().splitlines()[-1])
        if not major['cohort_matches']:raise ValueError('Major-agent cohort differs')
        reproduction.update(major_agent_cases=major['major_agent_cases'],major_agent_counterfactuals_verified=major['counterfactuals_verified'])
        publication=json.loads((destination/'private-reproduction/publication_study.log').read_text().strip().splitlines()[-1])
        if publication!={'status':'passed','publication_cases':1350,'fault_families':15,'aggregate_matches':True,'cloud_calls':0,'weights_modified':False}:
            raise ValueError('Matched publication study reproduction differs')
        reproduction.update(publication_cases=1350,publication_fault_families=15,publication_aggregate_matches=True)
        if args.modern:
            modern=json.loads((destination/'submission/results/modern_verification.json').read_text())
            reproduction.update(modern_checkpoints=modern['checkpoints_verified'],modern_result_rows=modern['result_rows_reproduced'])
        if args.supplement:
            maximum_cv_delta=compare_cv(ROOT/'submission/results/research_cv_folds.csv',destination/'submission/results/research_cv_folds.csv')
            reproduction.update(cv_fits=425,cv_configurations=17,cv_outer_folds=25,cv_maximum_absolute_delta=maximum_cv_delta,
                cv_comparison_tolerance={'absolute':.000011,'relative':1e-9})
        if any(hashlib.sha256(p.read_bytes()).hexdigest()!=h for p,h in binaries.items()):
            raise ValueError('Reproduction modified a binary model/preprocessor')
        reproduced=True
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=archive_hash:raise ValueError('ZIP changed during extraction verification')
    report=dict(verified_at_utc=datetime.now(timezone.utc).isoformat(),status='passed',
                archive_sha256=archive_hash,
                manifest_payload_files=len(manifest['files']),protected_documents_identical=len(baseline),
                private_inputs_absent_before_smoke=True,**smoke_result,
                data_free_research_tests=9,
                authorized_workbook_reproduction=reproduced,modern_checkpoints_reproduced=args.modern,
                supplementary_cv_reproduced=args.supplement,checkpoints_modified=False)
    report['research_reproduction']=reproduction
    report['scope']='Local reconstruction from the separately authorized workbook; reported metrics and fixed checkpoints checked. No external clinical validation or new cloud call.' if args.reproduce else 'Data-free clean extraction and model-backed smoke checks.'
    (ROOT/'submission/results/portable_package_check.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    checksum.update(status='verified',verified_at_utc=report['verified_at_utc'],receipt='submission/results/portable_package_check.json')
    (ROOT/'submission/results/release_checksum.json').write_text(json.dumps(checksum,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
