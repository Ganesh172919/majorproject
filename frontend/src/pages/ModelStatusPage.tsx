import { useEffect, useRef, useState } from 'react'
import { apiFetch, apiErrorMessage } from '../lib/api'
import { useAuth } from '../lib/auth'
import '../styles/explanations.css'

export function ModelStatusPage() {
  const {user}=useAuth(),[health,setHealth]=useState<any>(null),[catalog,setCatalog]=useState<any>(null)
  const [error,setError]=useState(''),[busy,setBusy]=useState(false),[observed,setObserved]=useState('')
  const epoch=useRef(0),controller=useRef<AbortController|null>(null)
  const load=async(refreshPrices=false)=>{
    controller.current?.abort();const abort=new AbortController(),ticket=++epoch.current;controller.current=abort
    setBusy(true);setError('')
    const outcomes=await Promise.allSettled([
      apiFetch('/api/health/ready',{signal:abort.signal}).then(response=>response.json()),
      apiFetch('/api/decision/models'+(refreshPrices?'/refresh':''),{method:refreshPrices?'POST':'GET',signal:abort.signal})
        .then(async response=>{const data=await response.json();if(!response.ok)throw new Error(apiErrorMessage(data));return data}),
    ])
    if(ticket!==epoch.current||abort.signal.aborted)return
    setHealth(outcomes[0].status==='fulfilled'?outcomes[0].value:null)
    setCatalog(outcomes[1].status==='fulfilled'?outcomes[1].value:null)
    if(outcomes.some(row=>row.status==='rejected'))setError('One or more status sources could not be read. Missing checks are not marked ready.')
    setObserved(new Date().toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})+' IST');setBusy(false)
  }
  useEffect(()=>{void load();return()=>{++epoch.current;controller.current?.abort()}},[user?.username])
  const prices=catalog?.catalogue
  return <section className="evidence-explorer" aria-labelledby="model-status-title"><h2 id="model-status-title">Model Status</h2>
    <p>Check local inference readiness, configured free Decisions providers and the age of public price evidence. A catalogue listing is separate from a successful authenticated inference request.</p>
    <div className="evidence-actions"><button disabled={busy} onClick={()=>void load()}>Refresh local status</button>
      <button disabled={!user||busy} onClick={()=>void load(true)}>Refresh public model prices</button></div>
    {!user&&<p>Sign in to request a bounded public price refresh. This fetches public catalogue metadata and sends no claim data or API key.</p>}
    {busy&&<p role="status">Checking model status…</p>}{error&&<p role="alert">{error}</p>}
    {observed&&<p>Local observation: {observed}.</p>}
    <h3>Local service readiness</h3><div className="model-status-grid">{['ml','portal','agentic'].map(name=><article key={name}><h3>{name}</h3><p>{health?.services?.[name]===true?'Ready':health?.services?.[name]===false?'Unavailable':'Not checked'}</p></article>)}</div>
    <h3>Free decision models</h3><p>OpenRouter key configured: {catalog?.providers?.openrouter?.configured?'yes':'no or unverified'}. Paid fallback: blocked.</p>
    {prices&&<><p>Price observation: {prices.checked_at_utc} · {prices.observation?.replaceAll('_',' ')}. Inference availability: unverified.</p>
      <p><a href={prices.source_url} target="_blank" rel="noreferrer">Official public Decisions catalogue</a></p>
      {prices.refresh_error&&<p role="alert">{prices.refresh_error}</p>}
      <div className="model-status-grid">{prices.models.map((row:any)=><article key={row.id}><h3>{row.name}</h3><code>{row.id}</code>
        <p>{row.status==='listed_zero_price'?'Listed with zero published prices':row.status==='not_listed'?'Not listed in this observation':'Nonzero or unknown pricing; do not assume free'}</p>
        <pre>{JSON.stringify(row.pricing,null,2)}</pre></article>)}</div></>}
    <p>Free providers can rate-limit, refuse or disappear. Requests use the fixed free-model allowlist and zero-price routing limits. Quota, missing consent, absent credentials and provider failure select an explicitly labelled local review result.</p>
    <p>Readiness and arithmetic tests do not establish fraud accuracy, production capacity or external clinical validity. The frozen research models retain their recorded provenance limits.</p>
  </section>
}
