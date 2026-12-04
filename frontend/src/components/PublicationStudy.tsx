import {useEffect,useState} from 'react'
import {apiFetch} from '../lib/api'
import {formatFixed,formatNumber} from '../lib/format'
import {validatedPublicationStudy} from '../lib/publication'

export function PublicationStudy() {
  const [study,setStudy]=useState<any>(null)
  useEffect(()=>{let active=true;apiFetch('/data/publication-study.json').then(r=>{
    if(!r.ok)throw Error('Study unavailable');return r.json()
  }).then(data=>{if(active)setStudy(validatedPublicationStudy(data))}).catch(()=>{if(active)setStudy({status:'unavailable'})});return()=>{active=false}},[])
  const valid=study?.status==='completed_with_limitations'&&study.analysis?.cohorts?.test?.cases===675
  const policies=valid?study.analysis.cohorts.test.policies:null
  const names:Record<string,string>={model_only:'Model threshold only',full:'Full review policy',without_cost_proxy:'Without cost proxy',without_rules:'Without rules',without_uncertainty:'Without uncertainty deferral'}
  return <section className="card" data-testid="publication-study" style={{marginBottom:'1.25rem'}}>
    <h3>Conference research: matched policy and XAI stress tests</h3>
    <p>Eight fixed policies use the same model evidence on 675 validation and 675 reused test cases. The comparison measures review workload; no new model is trained or selected from these test results.</p>
    {valid?<>
      <div className="evidence-table"><table><thead><tr><th>Study policy</th><th>Referrals</th><th>Legitimate-labelled referrals</th><th>Referral F1</th></tr></thead>
        <tbody>{Object.entries(names).map(([key,label])=><tr key={key}><td>{label}</td><td>{formatNumber(policies[key].referrals)}</td><td>{formatNumber(policies[key].matrix[0][1])}</td><td>{formatFixed(policies[key].f1,4)}</td></tr>)}</tbody></table></div>
      <p>Same-case component removals isolate workload changes. The score-weighted cost gate adds no referrals on these partitions. These research ablations do not change the live review policy.</p>
      <h4>What the evidence critic can and cannot detect</h4>
      <p>Fifteen controlled fault families compare unchecked evidence, arithmetic checks and the full bounded agent on 24 existing balanced cases. Optional recheck faults apply to {study.analysis.fault_study.rows.find((r:any)=>r.fault==='optional_timeout'&&r.checker==='full_agent')?.eligible_cases} eligible cases; unexecuted stages are not counted as successful defences.</p>
      <p><strong>Retained failure:</strong> balanced attribution changes, substituted text under a valid clause ID and coordinated self-consistent score forgery pass the arithmetic critic. Matching sums and content hashes cannot authenticate the model source or explanation truth.</p>
    </>:<p>The measured publication study is unavailable; no ablation or robustness result is displayed.</p>}
    <p>Conditional bootstrap intervals and all eight policies are in the downloadable receipt. Source-label provenance, test reuse and absent external clinical review limit conclusions. These results do not establish state-of-the-art superiority.</p>
    <a href="/data/publication-study.json" download="publication-study.json">Download matched study evidence</a>
  </section>
}
