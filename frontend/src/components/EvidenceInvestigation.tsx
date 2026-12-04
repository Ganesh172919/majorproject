import { formatFixed,formatMoney } from '../lib/format'

export function EvidenceInvestigation({data}:{data:any}) {
  const assessment=data.evidence.assessment
  const rechecks=data.evidence.counterfactual_rechecks
  const rate=data.presentation.inr_per_model_unit
  const exportEvidence=()=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
    const link=document.createElement('a');link.href=url;link.download=`major-investigation-${data.proof.sha256.slice(0,12)}.json`;link.click();URL.revokeObjectURL(url)
  }
  return <section className="result-panel evidence-investigation" data-testid="major-evidence-result" aria-label="Evidence-verified investigation">
    <div className="result-verdict"><div><div className="verdict-label">Human-review recommendation</div>
      <div className="verdict-value">{data.recommendation.route.replaceAll('_',' ')}</div></div></div>
    <p><strong>{data.status === 'verified' ? 'Evidence checks passed' : 'Some rechecks are unavailable — review required'}</strong></p>
    <p>Model score {formatFixed(data.recommendation.score,6)} · threshold {formatFixed(data.recommendation.threshold,6)}. No automatic approval or denial.</p>
    <div className="notice">Content digest verified in this browser. Checks establish arithmetic consistency and available references. Coordinated source errors can still pass. Confirm original evidence before acting; no clinical truth, policy entailment or calibrated fraud probability is established.</div>
    <h3>Decision rationale</h3>
    <ol className="stage-list">{data.reasoning.map((r:any)=><li className="stage-item" key={r.id}>
      <strong>{r.kind}</strong><p>{r.summary}</p><small>Evidence: {r.evidence_refs.join(' · ')}</small>
    </li>)}</ol>
    <h3>TreeSHAP: model log-odds contributions</h3>
    <p>Base {formatFixed(assessment.treeshap.base_log_odds,4)} + contributions = margin {formatFixed(assessment.treeshap.margin_log_odds,4)}. All {assessment.treeshap.fields.length} grouped contributions are shown; no causal interpretation.</p>
    <div className="evidence-table"><table><thead><tr><th>Field</th><th>Log-odds contribution</th><th>Direction</th></tr></thead>
      <tbody>{assessment.treeshap.fields.map((r:any)=><tr key={r.field}><td>{r.label}</td><td>{r.log_odds>0?'+':''}{formatFixed(r.log_odds,4)}</td><td>{r.direction}</td></tr>)}</tbody></table></div>
    <h3>Empirical uncertainty</h3>
    <p>Prediction set: {assessment.conformal.available ? `{${assessment.conformal.labels.join(', ')}}` : 'unavailable'}.
      {assessment.conformal.empty ? ' Empty set: manual review required.' : ''} Reused validation supplies no independent coverage guarantee.</p>
    <h3>Independently rechecked changes</h3>
    {rechecks.length ? <ul>{rechecks.map((r:any)=><li key={r.field}>{r.field}: {formatMoney(r.candidate_value*rate)} — {r.verified ? `threshold crossing reproduced at score ${formatFixed(r.decision_score,6)}` : 'not verified; do not rely on this change'}.</li>)}</ul>
      : <p>No extra candidate recheck was needed or no crossing was found among the tested grid values.</p>}
    <p>Each search tests 401 two-decimal values. No global continuous minimum or valid clinical intervention is established.</p>
    <h3>Study-policy evidence</h3>
    {assessment.policy_evidence.clauses.map((c:any)=><details key={c.chunk_id}><summary>{c.chunk_id} · {c.heading}</summary><p>{c.text}</p><small>{c.doc_title} · local study document</small></details>)}
    <h3>Executed agent plan</h3>
    <ol className="stage-list">{data.trace.map((t:any)=><li className="stage-item" key={t.step}><strong>{t.role} · {t.tool}</strong><p>{t.status}{t.decision ? ` · ${t.decision}` : ''}{t.elapsed_ms!==undefined ? ` · ${formatFixed(t.elapsed_ms,2)} ms` : ''}</p><small>{t.purpose ?? t.reason}</small></li>)}</ol>
    <p>{data.engine}. {data.budget.tool_calls}/{data.budget.maximum_tool_calls} model-tool calls; {formatFixed(data.budget.elapsed_ms,2)} ms elapsed.</p>
    <details><summary>Artifact and evidence provenance</summary><pre style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{JSON.stringify({model:assessment.model,evidence_sha256:data.proof.sha256},null,2)}</pre></details>
    <button type="button" className="btn-secondary" onClick={exportEvidence}>Download investigation evidence</button>
    <p className="form-help">The export contains submitted model context. Use synthetic examples here and keep sensitive exports private.</p>
  </section>
}
