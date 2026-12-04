import {useEffect,useState} from 'react'
import {apiFetch} from '../lib/api'
import {formatFixed,formatNumber} from '../lib/format'

export function MajorResearchStudy() {
  const [study,setStudy]=useState<any>(null)
  useEffect(()=>{let active=true;apiFetch('/data/major-agent-evaluation.json').then(r=>{
    if(!r.ok)throw Error('Study unavailable');return r.json()
  }).then(data=>{if(active)setStudy(data)}).catch(()=>{if(active)setStudy({status:'unavailable'})});return()=>{active=false}},[])
  return <section className="card" data-testid="major-research-study" style={{marginBottom:'1.25rem'}}>
    <h3>Major Project: evidence-verified agent and XAI study</h3>
    <p>A bounded planner requests trained-model evidence, checks TreeSHAP arithmetic and empirical uncertainty, re-scores displayed candidates, and hands source-linked reasoning to a human reviewer.</p>
    {study?.status==='passed' ? <>
      <div className="stats-grid">
        <div className="stat-card"><div className="stat-value">{formatNumber(study.cohort.cases)}</div><div className="stat-label">Reused holdout cases checked</div></div>
        <div className="stat-card"><div className="stat-value">{formatNumber(study.cohort.counterfactual_rechecks_verified)}</div><div className="stat-label">Displayed crossings independently reproduced</div></div>
        <div className="stat-card"><div className="stat-value">{formatFixed(study.maximum_score_difference,9)}</div><div className="stat-label">Maximum checkpoint score difference</div></div>
        <div className="stat-card"><div className="stat-value">{study.metadata_mutation_cases}</div><div className="stat-label">Excluded-metadata mutation checks</div></div>
      </div>
      <p>Human-review routing: {Object.entries(study.cohort.routes).map(([route,count])=>`${route.replaceAll('_',' ')} ${count}`).join(' · ')}.</p>
      <p>Source-workbook referral F1: {formatFixed(study.cohort.referral_f1,4)}. This measures a review policy, not a calibrated fraud classifier or external clinical accuracy.</p>
    </> : <p>Measured study results are not currently available; no performance claim is displayed.</p>}
    <p>Citation membership is not entailment. Content digests are not identity signatures. Numerical counterfactuals are not clinical interventions. Independent clinical validation and state-of-the-art superiority remain unestablished.</p>
    <a href="/data/major-agent-evaluation.json" download="major-agent-evaluation.json">Download aggregate study evidence</a>
    {' · '}<a href="/?tab=agentic">Open Agentic AI and choose Evidence-Verified Investigator</a>
  </section>
}
