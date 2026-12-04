import { useEffect, useRef, useState } from 'react'
import { apiFetch, apiErrorMessage } from '../lib/api'
import { useAuth } from '../lib/auth'
import { usePlatformConfig } from '../lib/platform'
import { explanationClaim, intakeFields } from '../lib/reviewExplanation'
import { ReviewExplanation } from '../components/ReviewExplanation'
import {verifyDecisionResponse} from '../lib/decisionResponse'
import '../styles/explanations.css'

function sample(rate:number,high=true) {
  return {ClaimAmount:(high?10000:380)*rate,PatientIncome:(high?10000:75000)*rate,PatientAge:45,
    PatientGender:'F',PatientMaritalStatus:'Married',PatientEmploymentStatus:'Employed',ProviderSpecialty:'Orthopedics',
    ClaimType:high?'Inpatient':'Routine',ClaimSubmissionMethod:'Online',ClaimDate:'2024-03-15',Cluster:0}
}

export function EvidenceExplorerPage() {
  const {user}=useAuth(),{inr_per_model_unit:rate}=usePlatformConfig()
  const [draft,setDraft]=useState(()=>JSON.stringify(sample(rate),null,2)),[provider,setProvider]=useState('heuristic')
  const [model,setModel]=useState('respan/span-01-lite:free'),[result,setResult]=useState<any>(null)
  const [error,setError]=useState(''),[busy,setBusy]=useState(false)
  const epoch=useRef(0),controller=useRef<AbortController|null>(null)
  const invalidate=()=>{++epoch.current;controller.current?.abort();setBusy(false);setResult(null);setError('')}
  useEffect(()=>{
    invalidate();setDraft(JSON.stringify(sample(rate),null,2));setProvider('heuristic')
    return ()=>{++epoch.current;controller.current?.abort()}
  },[user?.username])
  const run=async()=>{
    invalidate();const ticket=++epoch.current,abort=new AbortController();controller.current=abort;setBusy(true)
    try {
      const claim=JSON.parse(draft)
      if(!claim||Array.isArray(claim)||typeof claim!=='object'||Object.keys(claim).some(key=>![...intakeFields,'Cluster'].includes(key as any)))
        throw new Error('Use only the ten intake fields and optional historical Cluster; identifiers and outcomes are rejected.')
      explanationClaim(claim)
      if(!Object.hasOwn(claim,'Cluster'))throw new Error('Supply an explicit historical Cluster; no cohort is inferred. Cluster-free intake XAI has a separate ten-field contract.')
      const submitted={...claim,Cluster:claim.Cluster,decision_provider:provider,
        ...(provider==='openrouter'?{decision_model_id:model}:{}),decision_focus:'screening',decision_evidence_scope:'quick'}
      const response=await apiFetch('/api/decision/custom',{method:'POST',headers:{'Content-Type':'application/json'},signal:abort.signal,body:JSON.stringify(submitted)})
      const data=await response.json()
      if(!response.ok)throw new Error(apiErrorMessage(data))
      if(!await verifyDecisionResponse(data,submitted,rate))throw new Error('Decision response failed request binding or model/policy consistency checks. No recommendation is displayed.')
      if(ticket===epoch.current&&!abort.signal.aborted)setResult({claim,data})
    } catch(cause){if(ticket===epoch.current&&!abort.signal.aborted)setError(cause instanceof Error?cause.message:'Invalid claim')}
    finally{if(ticket===epoch.current&&!abort.signal.aborted)setBusy(false)}
  }
  const download=()=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}))
    const link=document.createElement('a');link.href=url;link.download='private-decision-evidence.json';link.click();URL.revokeObjectURL(url)
  }
  return <section className="evidence-explorer" aria-labelledby="explorer-title">
    <h2 id="explorer-title">Evidence Explorer</h2>
    <p>Compare a decision policy with an independently checked, cluster-free model investigation on the same submitted claim. Inspect every study condition, model attribution, uncertainty set, citation and actual candidate recheck.</p>
    <p className="notice">Examples are fabricated workflow controls. Use opaque research examples here. None of these outputs establishes clinical fraud, eligibility or payment entitlement.</p>
    <p>The historical policy comparison requires an explicit Cluster. The fictional examples show their chosen cohort in the JSON; omitted cohorts are never inferred.</p>
    {!user&&<p role="status">Sign in through Auth / History to run private evidence tools.</p>}
    <div className="evidence-actions"><button onClick={()=>{invalidate();setDraft(JSON.stringify(sample(rate,true),null,2))}}>Load flagged research example</button>
      <button onClick={()=>{invalidate();setDraft(JSON.stringify(sample(rate,false),null,2))}}>Load routine research example</button></div>
    <label htmlFor="explorer-json">Claim JSON (INR)</label><textarea id="explorer-json" spellCheck={false} value={draft} onChange={event=>{invalidate();setDraft(event.target.value)}}/>
    <label htmlFor="explorer-provider">Decision source</label><select id="explorer-provider" value={provider} onChange={event=>{invalidate();setProvider(event.target.value)}}>
      <option value="heuristic">Local review rules</option><option value="openrouter">Free OpenRouter Decisions</option></select>
    {provider==='openrouter'&&<><label htmlFor="explorer-model">Free decision model</label><select id="explorer-model" value={model} onChange={event=>{invalidate();setModel(event.target.value)}}>
      <option value="respan/span-01-lite:free">Respan Span-01 Lite (free)</option><option value="parallel/decisions-fast:free">Parallel Decisions Fast (free; catalogue listing unverified)</option></select>
      <p>Requires optional cloud consent and configured credentials. The request permits zero prompt, completion, request and image prices. Paid model substitutions are not allowed. See Model Status for dated catalogue evidence.</p></>}
    <div className="evidence-actions"><button disabled={!user||busy||!draft.trim()} onClick={()=>void run()}>Compare decision and model evidence</button>
      {result&&<button onClick={download}>Export private decision evidence</button>}</div>
    {busy&&<p role="status">Running measured decision tools…</p>}{error&&<p role="alert">{error}</p>}
    {result&&<><p>Decision source: <strong>{result.data.decision_audit.decision_source}</strong>. The decision policy and supporting classifier have different contracts; disagreement must be reviewed rather than averaged away.</p>
      <ReviewExplanation claim={result.claim} decision={result.data.decision_audit}/></>}
  </section>
}
