"""Recompute aggregate research metrics from private saved scores, without fitting."""
from datetime import datetime,timezone
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
from sklearn.metrics import average_precision_score, f1_score

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def main():
    result=HERE/'results/research.json'
    report=json.loads(result.read_text())
    assert report['code_sha256']==hashlib.sha256((HERE/'run_research.py').read_bytes()).hexdigest()
    for name,digest in report['paired_training']['source_sha256'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
    metrics_checked=0
    with np.load(HERE/'private/paired_probabilities.npz') as saved:
        y=saved['y_test'];assert len(y)==675 and int(y.sum())==40
        for row in report['paired_training']['rows']:
            name=row['model']
            for key in ['baseline','scaled','india_v1']:
                scores=saved[name+'_'+key]
                assert np.isfinite(scores).all() and ((scores>=0)&(scores<=1)).all()
                for metric,actual in [('ap',average_precision_score(y,scores)),('f1',f1_score(y,scores>=.5))]:
                    assert abs(float(actual)-row[key+'_'+metric])<1e-12;metrics_checked+=1
            delta=float(np.max(np.abs(saved[name+'_baseline']-saved[name+'_scaled'])))
            assert abs(delta-row['maximum_probability_delta'])<1e-12
            assert abs(row['india_v1_ap']-row['baseline_ap']-row['india_v1_ap_delta'])<1e-12
    cohort_checks=0
    for rate,row in report['synthetic_cohort']['rates'].items():
        private=json.loads((HERE/'private'/('cohort-'+rate+'.json')).read_text())
        matrix=np.asarray(private['verdicts']);assert matrix.shape==(50,12)
        pairs=list(itertools.combinations(range(12),2))
        observed=float(np.mean([np.mean(matrix[:,a]==matrix[:,b]) for a,b in pairs]))
        prevalence=float(np.mean(matrix));expected=prevalence**2+(1-prevalence)**2
        kappa=(observed-expected)/(1-expected)
        assert abs(observed-row['mean_pairwise_agreement'])<1e-12
        assert abs(kappa-row['fleiss_kappa'])<1e-12
        assert np.allclose(np.mean(matrix,axis=0),list(row['flag_rate'].values()),atol=1e-12)
        cohort_checks+=1
    receipt=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),status='passed',
        research_sha256=hashlib.sha256(result.read_bytes()).hexdigest(),metric_values_recomputed=metrics_checked,
        paired_models=6,synthetic_cohort_rates_recomputed=cohort_checks,
        scope='Saved scores, private labels and agreement replay. No external validation or production artifact modification.')
    (HERE/'results/verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))


if __name__=='__main__':main()
