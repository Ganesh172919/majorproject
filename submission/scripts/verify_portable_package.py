"""Check a clean ZIP extraction without private data, then optional reproduction.

The extracted copy stays under ignored .build/ for local review. Nothing is
installed, and no cloud provider is contacted.
"""
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile

from submission_policy import private_reason

ROOT=Path(__file__).resolve().parents[2]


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
    reproduced=False
    if args.reproduce:
        source=ROOT/'Health Insurance Fraud Claims.xlsx'
        source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
        if source_hash!=json.loads((destination/'submission/results/run_manifest.json').read_text())['source_sha256']:
            raise ValueError('Local source differs from submitted training workbook')
        binaries={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in destination.rglob('*') if p.suffix in {'.joblib','.pt'}}
        shutil.copyfile(source,destination/source.name)
        commands=[['submission/scripts/restore_private_inputs.py','--legacy'],['submission/scripts/audit_research_results.py']]
        if args.modern:commands.append(['Approch-2-DL/scripts/train_modern_baseline.py','--verify-only'])
        if args.supplement:
            commands.extend([['submission/scripts/research_audit.py'],['submission/scripts/verify_research_supplement.py']])
        for command in commands:
            completed=subprocess.run([sys.executable,*command],cwd=destination,env=env,capture_output=True,text=True)
            if completed.returncode:
                print(completed.stdout[-2000:]);print(completed.stderr[-2000:])
                raise RuntimeError('Portable reproduction failed: '+command[0])
        if any(hashlib.sha256(p.read_bytes()).hexdigest()!=h for p,h in binaries.items()):
            raise ValueError('Reproduction modified a binary model/preprocessor')
        reproduced=True
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=archive_hash:raise ValueError('ZIP changed during extraction verification')
    report=dict(verified_at_utc=datetime.now(timezone.utc).isoformat(),status='passed',
                archive_sha256=archive_hash,
                manifest_payload_files=len(manifest['files']),protected_documents_identical=len(baseline),
                private_inputs_absent_before_smoke=True,**smoke_result,
                authorized_workbook_reproduction=reproduced,modern_checkpoints_reproduced=args.modern,
                supplementary_cv_reproduced=args.supplement,checkpoints_modified=False)
    (ROOT/'submission/results/portable_package_check.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    checksum.update(status='verified',verified_at_utc=report['verified_at_utc'],receipt='submission/results/portable_package_check.json')
    (ROOT/'submission/results/release_checksum.json').write_text(json.dumps(checksum,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
