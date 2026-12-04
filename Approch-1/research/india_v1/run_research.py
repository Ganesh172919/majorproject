"""Offline paired experiments. Writes only aggregate results and private research files.

Uses existing local saved partitions and an explicitly disposable ledger.
No dataset downloads, network providers, or production artifact writes.
"""
from __future__ import annotations
import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'Approch-1'))
for variable in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
    os.environ[variable] = '2'
import numpy as np
import pandas as pd
import httpx
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.metrics import average_precision_score, f1_score
from threadpoolctl import threadpool_limits
from src import config
config.LOGS_DIR = HERE / 'private/logs'
config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
from src import logger as research_logger
research_logger.DEFAULT_LOG_FILE = config.LOGS_DIR / 'research.log'
from src.preprocessor import create_preprocessor
from src.pipeline import instantiate_model

MODELS = ['LogisticRegression', 'RandomForest', 'XGBoost', 'SVM', 'GradientBoosting', 'DenseMLP']
BASE = config.NUMERIC_FEATURES + config.CATEGORICAL_FEATURES
EXTRA = ['claim_mode', 'policy_type', 'hospital_network_status', 'state_zone']
ZONES = {
    'north': 'JK LA HP PB CH HR DL UK UP', 'central': 'MP CG',
    'east': 'BR JH OD WB', 'west': 'RJ GA MH GJ DH',
    'south': 'AP TS KA KL TN PY AN LD', 'northeast': 'AS AR ML MN MZ NL SK TR',
}
STATE_ZONE = {'IN-' + state: zone for zone, states in ZONES.items() for state in states.split()}


def contract(frame, extended=False):
    """Positive allowlist: raw state/PIN/identifiers/status/target cannot enter."""
    return frame.loc[:, BASE + (EXTRA if extended else [])].copy()


def augment(frame, rng):
    result = frame.copy()
    result['claim_mode'] = rng.choice(['Cashless', 'Reimbursement'], len(frame))
    result['policy_type'] = rng.choice(['Individual', 'Family floater', 'Group', 'Government scheme'], len(frame))
    result['hospital_network_status'] = rng.choice(['Network', 'Non-network'], len(frame))
    states = rng.choice(sorted(STATE_ZONE), len(frame))
    result['state_zone'] = [STATE_ZONE[state] for state in states]
    return result


def transformer(extended=False):
    if not extended:
        return create_preprocessor()
    return ColumnTransformer([
        ('num', StandardScaler(), config.NUMERIC_FEATURES),
        ('cat', OneHotEncoder(categories=[config.CATEGORICAL_CATEGORIES[c] for c in config.CATEGORICAL_FEATURES],
                             handle_unknown='ignore', sparse_output=False), config.CATEGORICAL_FEATURES),
        ('india', OneHotEncoder(categories=[['Cashless', 'Reimbursement'],
             ['Family floater', 'Government scheme', 'Group', 'Individual'],
             ['Network', 'Non-network'], sorted(ZONES)], handle_unknown='ignore', sparse_output=False), EXTRA)])


def paired_training():
    directory = config.PROCESSED_DATA_DIR
    train = contract(pd.read_csv(directory / 'X_train.csv'))
    test = contract(pd.read_csv(directory / 'X_test.csv'))
    y_train = np.load(directory / 'y_train.npy')
    y_test = np.load(directory / 'y_test.npy')
    scaled_train, scaled_test = train.copy(), test.copy()
    for column in ('ClaimAmount', 'PatientIncome'):
        scaled_train[column] *= 83
        scaled_test[column] *= 83
    ordinary, scaled = transformer(), transformer()
    a = ordinary.fit_transform(train); b = scaled.fit_transform(scaled_train)
    at = ordinary.transform(test); bt = scaled.transform(scaled_test)
    rng = np.random.default_rng(20261202)
    # Generate metadata for all saved rows, independently of the outcome.
    ext_train = augment(train, rng)
    ext_validation = augment(contract(pd.read_csv(directory / 'X_val.csv')), rng)
    ext_test = augment(test, rng)
    extended = transformer(True)
    c = extended.fit_transform(contract(ext_train, True)).astype(np.float32)
    ct = extended.transform(contract(ext_test, True)).astype(np.float32)
    delta = max(float(np.max(np.abs(a-b))), float(np.max(np.abs(at-bt))))
    a, b, at, bt = (x.astype(np.float32) for x in (a,b,at,bt))
    rows = []
    saved_probabilities={'y_test':y_test}
    for name in MODELS:
        print('Paired fits: ' + name, flush=True)
        predictions = []
        for features, testing in ((a,at), (b,bt), (c,ct)):
            estimator = instantiate_model(name).estimator
            estimator.fit(features, y_train)
            predictions.append(estimator.predict_proba(testing)[:, 1])
        p, q, r = predictions
        for key, values in zip(('baseline','scaled','india_v1'),predictions):
            saved_probabilities[name+'_'+key]=values
        rows.append(dict(model=name, baseline_ap=float(average_precision_score(y_test,p)),
            scaled_ap=float(average_precision_score(y_test,q)), maximum_probability_delta=float(np.max(np.abs(p-q))),
            baseline_f1=float(f1_score(y_test,p>=.5)), scaled_f1=float(f1_score(y_test,q>=.5)),
            india_v1_ap=float(average_precision_score(y_test,r)), india_v1_f1=float(f1_score(y_test,r>=.5)),
            india_v1_ap_delta=float(average_precision_score(y_test,r)-average_precision_score(y_test,p))))
    np.savez_compressed(HERE/'private/paired_probabilities.npz',**saved_probabilities)
    sources={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest()
             for path in [directory/name for name in ['X_train.csv','X_val.csv','X_test.csv','y_train.npy','y_test.npy']]}
    return dict(status='completed', rows=rows, source_sha256=sources, baseline_dimensions=a.shape[1], india_v1_dimensions=c.shape[1],
        maximum_transformed_feature_delta_float64=delta,
        scaled_float32_features_identical=bool(np.array_equal(a,b) and np.array_equal(at,bt)),
        train_rows=len(train), validation_rows=len(ext_validation), test_rows=len(test),
        metadata_rows_generated=len(train)+len(ext_validation)+len(test), split='existing stratified 70/15/15, historical test reused',
        training_seed=config.RANDOM_STATE, metadata_seed=20261202, threshold=.5,
        caveats=['Average precision is reported as AP, not trapezoidal PR area.',
                 'No new independent observations. No threshold tuning on test.',
                 'Synthetic metadata is independent of labels; any metric movement reflects this generator and finite-sample fitting.',
                 'These fresh paired fits do not replace or claim to reproduce every serialized baseline metric.'])


def agreement(predictions):
    matrix = np.asarray(predictions, dtype=int)
    n, k = matrix.shape
    counts = np.column_stack(((matrix==0).sum(axis=1), (matrix==1).sum(axis=1)))
    observed = float(((counts**2).sum(axis=1)-k).sum()/(n*k*(k-1)))
    prevalence = counts.sum(axis=0)/(n*k)
    expected = float((prevalence**2).sum())
    return dict(fleiss_kappa=None if expected==1 else (observed-expected)/(1-expected),
                mean_pairwise_agreement=observed,
                pairwise_agreement=(matrix[:,:,None]==matrix[:,None,:]).mean(axis=0).tolist())


def count_rules(trail):
    return Counter(finding['rule'] for entry in trail
        for finding in entry.get('details',{}).get('rules_triggered',[]))


def cohort(fixture_path, ppp_rate=None):
    fixture = json.loads(fixture_path.read_text())
    database = Path(fixture['db']).resolve()
    if not fixture.get('disposable') or database==config.DATABASE_PATH.resolve():
        raise ValueError('Research HTTP cohort requires a disposable database')
    mapping = dict(PatientAge='patient_age',PatientGender='patient_gender',PatientIncome='patient_income',
        PatientMaritalStatus='patient_marital_status',PatientEmploymentStatus='patient_employment_status',
        ProviderSpecialty='provider_specialty',ClaimType='claim_type',ClaimSubmissionMethod='claim_submission_method',
        ClaimAmount='claim_amount',ClaimDate='claim_date',Cluster='cluster')
    with closing(sqlite3.connect(database)) as conn:
        conn.row_factory=sqlite3.Row
        rows=conn.execute('SELECT '+','.join(mapping.values())+' FROM claims WHERE is_mock_sample=2 ORDER BY id').fetchall()
    assert len(rows)==50
    outputs = {}
    with httpx.Client(timeout=30) as client:
        for rate in ([83.] if ppp_rate is None else [83., ppp_rate]):
            predictions=[]; probabilities=[]; names=None; rules=Counter()
            for row in rows:
                claim={key:row[column] for key,column in mapping.items()}
                for column in ('ClaimAmount','PatientIncome'):
                    claim[column]=float(claim[column])*83/rate
                responses=[]
                for family in ('ml','dl'):
                    response=client.post('http://127.0.0.1:18010/predict/'+family+'/compare',json=claim)
                    response.raise_for_status(); responses.extend(response.json()['results'])
                response=client.post('http://127.0.0.1:18020/agentic/predict',json=claim)
                response.raise_for_status(); chain=response.json()
                responses.append(chain)
                current=[r['model_name'] for r in responses]
                if names is not None:assert names==current
                names=current
                predictions.append([int(r['prediction'].lower()=='fraud') for r in responses])
                probabilities.append([r['fraud_score'] for r in responses])
                rules.update(count_rules(chain.get('audit_trail',[])))
            matrix=np.asarray(probabilities)
            (HERE/'private'/('cohort-'+str(rate)+'.json')).write_text(json.dumps(dict(scores=probabilities,verdicts=predictions)))
            outputs[str(rate)]={**agreement(predictions),'models':names,'cases':50,
                'flag_rate':dict(zip(names,np.mean(predictions,axis=0).tolist())),
                'score_quantiles':dict(zip(names,np.quantile(matrix,[0,.25,.5,.75,1],axis=0).T.tolist())),
                'rule_trigger_counts':dict(rules)}
    return dict(status='completed_at_83_only' if ppp_rate is None else 'completed',rates=outputs,
        source='50 pre-existing synthetic India benchmark cases; no accuracy/real-population inference',
        interpretation='Stored dataset-unit amounts mapped to synthetic INR at 83, then divided by the sensitivity factor. This is not a validated FX/PPP mapping.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture',type=Path,required=True)
    parser.add_argument('--ppp-rate',type=float)
    args=parser.parse_args()
    (HERE/'results').mkdir(exist_ok=True)
    with threadpool_limits(limits=2):
        report=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),scope='Offline research; frozen services unchanged',
            paired_training=paired_training(),synthetic_cohort=cohort(args.fixture,args.ppp_rate),
            distribution_shift={'status':'proposed_pending_aggregate_ingestion_approval'},
            code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (HERE/'results/research.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print('Research aggregates written; no production model or processed file changed.',flush=True)


if __name__=='__main__':main()
