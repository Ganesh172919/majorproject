"""Verify the supplementary full-workbook diagnostic and CV aggregate arithmetic.

The full training rerun is `research_audit.py` (425 in-memory fits). This check
independently refits the post-hoc depth-2 diagnostic, recomputes CV summaries
from fold records, and checks the preserved original/modern checkpoint hashes.
It does not claim a prospective cohort, fairness certification, guaranteed
conformal coverage, or measured monetary savings.
"""
from datetime import datetime, timezone
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t
from sklearn.tree import DecisionTreeClassifier

ROOT=Path(__file__).resolve().parents[2]
RESULTS=ROOT/'submission/results'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    audit=json.loads((RESULTS/'research_audit.json').read_text(encoding='utf-8'))
    source=ROOT/'Health Insurance Fraud Claims.xlsx'
    if sha(source)!=audit['source_sha256']:raise ValueError('Source workbook mismatch')
    raw=pd.read_excel(source)
    y=raw.ClaimLegitimacy.map({'Fraud':1,'Legitimate':0}).to_numpy(int)
    model=DecisionTreeClassifier(max_depth=2,random_state=2026).fit(raw[['ClaimAmount','PatientIncome']],y)
    thresholds=audit['shortcut_audit']['thresholds']
    rule=((raw.PatientIncome<=thresholds['PatientIncome'])&(raw.ClaimAmount>thresholds['ClaimAmount'])).to_numpy(int)
    if np.any(rule!=y) or np.any(model.predict(raw[['ClaimAmount','PatientIncome']])!=y):
        raise ValueError('Independent shortcut check differs')
    if audit['quick_mode'] or audit['cross_validation']['design']['folds']!=25:
        raise ValueError('A full 25-fold supplementary experiment is required')
    folds=pd.read_csv(RESULTS/'research_cv_folds.csv')
    if len(folds)!=425 or folds.duplicated(['fold','feature_set','model']).any():
        raise ValueError('Missing or duplicate supplementary fold records')
    for summary in audit['cross_validation']['summary']:
        rows=folds[(folds.feature_set==summary['feature_set'])&(folds.model==summary['model'])]
        if sorted(rows.fold.tolist())!=list(range(25)):raise ValueError('Incomplete outer folds')
        for key in ['ap','roc_auc','f1','precision','recall','brier_raw','brier_calibrated','ece_raw','ece_calibrated']:
            values=rows[key].to_numpy(float)
            mean=float(values.mean());sd=float(values.std(ddof=1))
            half=float(t.ppf(.975,24)*np.sqrt((1/25+.2/.8)*sd**2))
            expected=[mean,sd,max(0,mean-half),min(1,mean+half)]
            actual=[summary[key]['mean'],summary[key]['std'],*summary[key]['ci95']]
            if not np.allclose(expected,actual,atol=.000011,rtol=0):
                raise ValueError('CV summary arithmetic mismatch: '+summary['feature_set']+' '+key)
    # All original shared, legacy and new modern binaries must remain unchanged.
    checked=0
    original=json.loads((RESULTS/'research_verification.json').read_text())
    for r in original['checkpoints']:
        suffix='.pt' if r['model'] in ['MLP','ResidualMLP','CNN1D'] else '.joblib'
        p=ROOT/'submission/models'/r['scenario']/(r['model']+suffix)
        if sha(p)!=r['sha256']:raise ValueError('Shared checkpoint changed')
        checked+=1
    legacy=json.loads((RESULTS/'workbook_replay_current.json').read_text())
    neural={'MLP':'mlp','ResidualMLP':'residualmlp','CNN1D':'cnn1d','TabTransformer':'tabtransformer','Autoencoder':'autoencoder'}
    for name,r in legacy['checkpoints'].items():
        p=ROOT/'Approch-2-DL/models'/neural[name]/r['file'] if name in neural else ROOT/'Approch-1/models'/r['file']
        if sha(p)!=r['sha256']:raise ValueError('Original checkpoint changed')
        checked+=1
    modern=json.loads((RESULTS/'modern_baseline.json').read_text())
    for r in modern['checkpoints']:
        if sha(ROOT/r['path'])!=r['sha256']:raise ValueError('Modern checkpoint changed')
        checked+=1
    receipt=dict(status='passed',verified_at_utc=datetime.now(timezone.utc).isoformat(),source_sha256=sha(source),
      posthoc_full_workbook_rows=len(raw),fraud_labels=int(y.sum()),independent_rule_errors=int(np.sum(rule!=y)),
      thresholds=thresholds,cv_fold_records=425,cv_summary_configurations=17,checkpoints_unchanged=checked,
      shortcut_scope='Tree and rule evaluated on all source rows; not a held-out estimate or proof of label construction.',
      supplement_scope='Repeated CV, calibration, conformal-style sets, subgroup diagnostics and assumed-cost simulations remain retrospective; the experimental operations router is not mounted.',
      evidence={n:sha(RESULTS/n) for n in ['research_audit.json','research_cv_folds.csv']},
      code_sha256=sha(ROOT/'submission/scripts/research_audit.py'))
    (RESULTS/'research_supplement_verification.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in receipt.items() if k not in ['evidence','thresholds']},indent=2))


if __name__=='__main__':main()
