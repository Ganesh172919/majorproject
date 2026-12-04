"""Independently recompute the public-source and saved sensitivity aggregates."""
from datetime import datetime, timezone
import hashlib
from itertools import combinations
import json
from pathlib import Path

import numpy as np

HERE=Path(__file__).resolve().parent


def main():
    output=HERE/'results/public_sensitivity.json'
    report=json.loads(output.read_text())
    public_path=HERE/'public_sources/public_evidence.json'
    public=json.loads(public_path.read_text())
    assert hashlib.sha256(public_path.read_bytes()).hexdigest()==report['public_snapshot_sha256']
    raw=json.loads((HERE/'public_sources/worldbank_india_ppp_2020_2025.json').read_text())
    single=json.loads((HERE/'public_sources/worldbank_india_ppp_2024.json').read_text())
    ppp=next(r['value'] for r in raw[1] if r['date']=='2024')
    assert ppp==single[1][0]['value']==report['ppp_reference']['value']
    assert len(public['observations'])==23 and len({r['id'] for r in public['observations']})==23
    assert all(r['fraud_label_available'] is False for r in public['observations'])
    source=next(s for s in public['sources'] if s['id']=='worldbank-ppp')
    assert source['raw_sha256']==hashlib.sha256((HERE/'public_sources/worldbank_india_ppp_2020_2025.json').read_bytes()).hexdigest()
    checked=0
    for rate,row in report['synthetic_cohort_sensitivity']['rates'].items():
        saved=json.loads((HERE/'public_sensitivity/private'/('cohort-'+rate+'.json')).read_text())
        verdicts=np.asarray(saved['verdicts']);scores=np.asarray(saved['scores'])
        assert verdicts.shape==scores.shape==(50,12) and np.isfinite(scores).all()
        pairs=list(combinations(range(12),2))
        agreement=float(np.mean([np.mean(verdicts[:,a]==verdicts[:,b]) for a,b in pairs]))
        prevalence=float(verdicts.mean());chance=prevalence**2+(1-prevalence)**2
        kappa=None if chance==1 else (agreement-chance)/(1-chance)
        assert abs(agreement-row['mean_pairwise_agreement'])<1e-12
        assert kappa==row['fleiss_kappa'] or abs(kappa-row['fleiss_kappa'])<1e-12
        for index,name in enumerate(row['models']):
            assert abs(float(verdicts[:,index].mean())-row['flag_rate'][name])<1e-12
            assert np.allclose(np.quantile(scores[:,index],[0,.25,.5,.75,1]),row['score_quantiles'][name],atol=1e-12)
        checked+=1
    assert checked==2 and report['new_patient_records_generated']==0 and report['training_runs']==0
    receipt={'recorded_utc':datetime.now(timezone.utc).isoformat(),'status':'passed',
             'result_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'published_observations_checked':23,
             'independent_wdi_responses_matched':2,'sensitivity_rates_recomputed':2,'model_case_scores_checked':1200,
             'scope':'Public national aggregates and agreement replay on existing synthetic cases; no external fraud accuracy.'}
    (HERE/'results/public_sensitivity_verification.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(receipt))


if __name__=='__main__':main()
