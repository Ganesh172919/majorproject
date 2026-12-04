import { useEffect, useRef, useState } from 'react'
import { apiFetch, apiErrorMessage } from '../lib/api'
import { useAuth } from '../lib/auth'
import { usePlatformConfig } from '../lib/platform'
import { explanationClaim, verifyBoundExplanation, verifyDecisionTrace } from '../lib/reviewExplanation'
import { EvidenceInvestigation } from './EvidenceInvestigation'
import { InputWarnings } from './InputWarnings'
import '../styles/explanations.css'

export function ReviewExplanation({claim,decision,agentAudit,source='submitted_form'}:
  {claim:Record<string,unknown>;decision?:any;agentAudit?:any;source?:string}) {
  const {user}=useAuth(), {inr_per_model_unit:rate}=usePlatformConfig()
  const [result,setResult]=useState<any>(null),[error,setError]=useState(''),[loading,setLoading]=useState(false),[retry,setRetry]=useState(0)
  const revision=useRef(0), signature=JSON.stringify(claim)
  useEffect(()=>{
    const ticket=++revision.current, controller=new AbortController()
    setResult(null);setError('');setLoading(false)
    if (!user) return ()=>controller.abort()
    setLoading(true)
    void (async()=>{
      try {
        const submitted=explanationClaim(JSON.parse(signature))
        const response=await apiFetch('/api/agentic/evidence',{method:'POST',headers:{'Content-Type':'application/json'},
          body:JSON.stringify(submitted),signal:controller.signal})
        const data=await response.json()
        if (!response.ok) throw new Error(apiErrorMessage(data,'The supporting model explanation is unavailable.'))
        if (!await verifyBoundExplanation(data,submitted,rate)) throw new Error('Explanation failed content or submitted-claim binding checks. No verified explanation is displayed.')
        if(ticket===revision.current&&!controller.signal.aborted)setResult(data)
      } catch (cause) {if(ticket===revision.current&&!controller.signal.aborted)setError(cause instanceof Error?cause.message:'Explanation unavailable')}
      finally {if(ticket===revision.current&&!controller.signal.aborted)setLoading(false)}
    })()
    return ()=>{++revision.current;controller.abort()}
  },[signature,user?.username,rate,retry])
  const trace=decision?.decision_trace,valid=decision&&verifyDecisionTrace(decision)
  return <section className="review-explanation" aria-label="Complete review explanation">
    <h3>Evidence, decision rules and model explanations</h3>
    <p>Context source: {source.replaceAll('_',' ')}. These results support a human reviewer; no claim action is executed.</p>
    {source==='inline_text_with_study_defaults'&&<p className="notice">This hypothetical context contains study defaults. They are not observed patient details. Use a complete submitted claim or a known saved benchmark for a reproducible review.</p>}
    {decision&&<section aria-label="Decision policy reasoning"><h4>Decision policy reasoning</h4>
      {!valid?<p role="alert">Decision trace is unavailable or its arithmetic does not reproduce. Inspect the source records; no verified policy explanation is claimed.</p>:<>
        <p><strong>Policy arithmetic reproduced.</strong> Local route: {trace.local_verdict}. Final route: {trace.final_verdict}. Actual source: {trace.source}.</p>
        <p>{trace.policy.valid_model_count} historical checkpoint scores; mean {trace.policy.mean_score.toFixed(6)}. {trace.policy.flag_count} flags. Specialist referral uses mean ≥ 0.80 or at least three flags; otherwise mean ≥ 0.45 or any flag requests review. Missing scores also require review.</p>
        <ol>{trace.policy.conditions.map((row:any)=><li key={row.id}><strong>{row.id}: {row.triggered?'FIRED':'not triggered'}</strong>
          <p>Observed: {JSON.stringify(row.observed)} · {row.operator} {row.threshold}. {row.explanation}</p></li>)}</ol>
        {trace.typed_signal?<p>Free Decisions model: {trace.typed_signal.actual_model}. Question: {trace.typed_signal.focus}. Typed answer {trace.typed_signal.value.toFixed(6)} against referral cutoff 0.80. {trace.typed_signal.changed_route?'It added a manual-review referral.':'The local route was retained.'} This is not a fraud probability or feature attribution.</p>
          :<p>No remote typed answer was used. {decision.provider_fallback_reason??'Local rules were selected.'}</p>}
        <p>{trace.policy.scope}</p>
      </>}
      <details><summary>Decision source and provider attempts</summary><pre>{JSON.stringify({model:decision.model_used,source:decision.decision_source,attempts:decision.provider_attempts},null,2)}</pre></details>
    </section>}
    {agentAudit&&<details><summary>Agent K measured evidence and tool trace</summary><pre>{JSON.stringify(agentAudit,null,2)}</pre></details>}
    <h4>Supporting intake classifier: verified XAI</h4>
    <p>TreeSHAP below explains the frozen cluster-free intake XGBoost model. It does not explain the internal computation of a remote Decisions model or a generated chat answer. Structured review rationale and measured tool outputs are provided instead of an invented internal chain of thought.</p>
    {!user&&<p>Sign in to load private model explanations.</p>}{loading&&<p role="status">Computing and independently checking model evidence…</p>}
    {error&&<><p role="alert">{error}</p><button type="button" onClick={()=>setRetry(value=>value+1)}>Retry explanation</button></>}
    {result&&<><InputWarnings warnings={result.input_warnings}/><EvidenceInvestigation data={result}/></>}
    <details><summary>Submitted explanation fields (INR)</summary><pre>{signature}</pre></details>
  </section>
}
