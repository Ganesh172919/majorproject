"""Analyze fetched public aggregates and existing synthetic benchmark cases.

Fetches/generation are deliberately absent. PowerShell retrieves real published
values; this script only scores the existing 50 cases with frozen HTTP services.
No fitting, generated patient records or production artifact writes.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

import run_research

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture', type=Path, required=True)
    args = parser.parse_args()
    snapshot = HERE/'public_sources/public_evidence.json'
    public = json.loads(snapshot.read_text())
    raw = json.loads((HERE/'public_sources/worldbank_india_ppp_2020_2025.json').read_text())
    ppp = next(row['value'] for row in raw[1] if row['date']=='2024')
    assert ppp == public['ppp_sensitivity']['inr_per_international_dollar'] and 0 < ppp < 83
    assert len(public['observations'])==23 and public['claim_level_records']==0
    destination = HERE/'public_sensitivity'
    (destination/'private').mkdir(parents=True, exist_ok=True)
    # Keep the original paired-training/cohort evidence byte-for-byte intact.
    run_research.HERE = destination
    cohort = run_research.cohort(args.fixture, ppp)
    fixture = json.loads(args.fixture.read_text())
    with closing(sqlite3.connect(Path(fixture['db']).resolve().as_uri()+'?mode=ro',uri=True)) as conn:
        rows = conn.execute('SELECT claim_amount,patient_income FROM claims WHERE is_mock_sample=2 ORDER BY id').fetchall()
    assert len(rows)==50
    for key,result in cohort['rates'].items():
        rate=float(key)
        # The existing cases are mapped to synthetic INR at 83 in this experiment.
        amounts=[amount*83/rate for amount,_ in rows]
        incomes=[income*83/rate for _,income in rows]
        result['out_of_training_range']={
            'claim_amount':{'count':sum(not 100.12 <= value <= 9997.20 for value in amounts),'total':50},
            'patient_income':{'count':sum(not 20006.87 <= value <= 149957.52 for value in incomes),'total':50}}
    report={
        'recorded_utc':datetime.now(timezone.utc).isoformat(),'status':'completed_with_data_limits',
        'approval':'User explicitly requested fetching public data on 2 December 2026; no Python-generated real-data substitute.',
        'public_snapshot_sha256':hashlib.sha256(snapshot.read_bytes()).hexdigest(),
        'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'ppp_reference':{'year':2024,'value':ppp,'source_last_updated':raw[0]['lastupdated'],'unit':'INR per international dollar'},
        'public_data_suitability':{
            'published_observations':23,'sources':4,'individual_claim_records':0,'independent_fraud_labels':0,
            'claim_model_scores_computed_on_public_aggregates':False,
            'reason':'National aggregates lack complete individual claim inputs and verified fraud outcomes. No patient fields or fraud labels were invented.',
            'rq2_status':'Public context and source suitability audited; individual-claim score distributions and external accuracy are not identifiable from these data.'},
        'synthetic_cohort_sensitivity':cohort,
        'training_runs':0,'new_patient_records_generated':0,'production_models_modified':False,
        'limitations':['The cohort consists of 50 pre-existing synthetic cases, not real patient observations.',
            'GDP PPP is not a validated medical-claim exchange rate. The source workbook currency remains unknown.',
            '83 remains the served demo mapping. Agreement and flag-rate changes do not measure fraud accuracy.',
            'Public repudiation or settlement outcomes are never treated as fraud labels or model features.',
            'No real-world fraud precision, recall, F1, calibration or state-of-the-art superiority is established.']}
    (HERE/'results/public_sensitivity.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'status':report['status'],'published_observations':23,'existing_synthetic_cases':50,'sensitivity_factors':list(cohort['rates']),'new_patient_records_generated':0}),flush=True)


if __name__=='__main__':main()
