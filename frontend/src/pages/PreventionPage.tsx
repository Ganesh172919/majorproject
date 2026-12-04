import { useEffect,useRef,useState } from 'react'
import { apiFetch,apiErrorMessage } from '../lib/api'
import { useAuth } from '../lib/auth'
import { formatMoney } from '../lib/format'
import { parsePreventionImport,preventionDemo,preventionCsvTemplate,verifyPreventionProof } from '../lib/prevention'
import { EvidenceInvestigation } from '../components/EvidenceInvestigation'
import { InputWarnings } from '../components/InputWarnings'
import '../styles/prevention.css'

const labels:Record<string,string>={INVOICE_REUSE:'Invoice reuse',REPEATED_SERVICE:'Repeated service',OVERLAPPING_ADMISSION:'Overlapping admissions',LINE_TOTAL_MISMATCH:'Line total mismatch',OVER_INVOICE:'Claim exceeds invoice',OUTSIDE_COVERAGE_DATES:'Coverage-date mismatch',PEER_AMOUNT_OUTLIER:'Peer amount outlier'}
const statusLabel=(value:string)=>value.replaceAll('_',' ').toLowerCase()
function download(name:string,value:string,type='application/json'){
  const url=URL.createObjectURL(new Blob([value],{type}));const link=document.createElement('a');link.href=url;link.download=name;link.click();URL.revokeObjectURL(url)
}

export function PreventionPage(){
  const {user}=useAuth();const [draft,setDraft]=useState('');const [history,setHistory]=useState(true)
  const [run,setRun]=useState<any>(null);const [recent,setRecent]=useState<any[]>([]);const [selected,setSelected]=useState('')
  const [review,setReview]=useState<any>(null);const [agent,setAgent]=useState<any>(null);const [busy,setBusy]=useState('');const [error,setError]=useState('')
  const [note,setNote]=useState('');const [nextStatus,setNextStatus]=useState('');const [resolution,setResolution]=useState('NO_ISSUE_FOUND')
  const epoch=useRef(0);const controller=useRef<AbortController|null>(null);const requestKey=useRef(crypto.randomUUID())
  const resetPending=()=>{epoch.current++;controller.current?.abort();setBusy('');setError('');setAgent(null)}
  useEffect(()=>{epoch.current++;controller.current?.abort();setRun(null);setRecent([]);setReview(null);setAgent(null);setDraft('');setSelected('');setBusy('');setError('');return()=>{epoch.current++;controller.current?.abort()}},[user?.id])
  const task=async(label:string,action:(signal:AbortSignal)=>Promise<any>,accept:(value:any)=>void)=>{
    resetPending();const version=epoch.current;const abort=new AbortController();controller.current=abort;setBusy(label)
    const timer=window.setTimeout(()=>abort.abort(),25_000)
    try{const value=await action(abort.signal);if(version===epoch.current)accept(value)}
    catch(e){if(version===epoch.current)setError(abort.signal.aborted?'The request timed out. You can retry safely.':e instanceof Error?e.message:'The request failed')}
    finally{window.clearTimeout(timer);if(version===epoch.current)setBusy('')}
  }
  const request=async(path:string,signal:AbortSignal,body?:any)=>{
    const response=await apiFetch('/api/prevention'+path,{signal,...(body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})})
    let value:any;try{value=await response.json()}catch{throw Error('The service did not return valid review data')}
    if(!response.ok)throw Error(apiErrorMessage(value,'Review service unavailable'))
    return value
  }
  const changeDraft=(value:string)=>{resetPending();requestKey.current=crypto.randomUUID();setDraft(value);setRun(null);setReview(null);setSelected('')}
  const openRun=(value:any)=>{setRun(value);setSelected('');setReview(null);setNote('');setAgent(null)}
  const save=()=>void task('Screening and saving review',signal=>request('/runs',signal,{records:parsePreventionImport(draft),include_history:history,request_key:requestKey.current}),openRun)
  const rescreen=()=>void task('Rescreening saved claims',signal=>request('/runs',signal,{records:run.records,include_history:true,request_key:crypto.randomUUID()}),openRun)
  const choose=(claimRef:string)=>{
    const ticket=run.reviews.find((item:any)=>item.claim_ref===claimRef);setSelected(claimRef);setReview(null);setNote('');setNextStatus('')
    void task('Loading review case',signal=>request(`/reviews/${ticket.id}`,signal),value=>{setReview(value);setNextStatus(value.allowed_transitions[0]??'')})
  }
  const investigate=()=>void task('Running evidence tools',async signal=>{
    const value=await request(`/runs/${run.id}/claims/${selected}/investigate`,signal,{})
    if(!await verifyPreventionProof(value,run.id,selected))throw Error('Evidence failed content or claim-binding checks; no agent result displayed')
    return value
  },setAgent)
  const acceptReview=(value:any)=>{
      setReview(value);setNote('');setNextStatus(value.allowed_transitions[0]??'');setRun((previous:any)=>({...previous,reviews:previous.reviews.map((r:any)=>r.id===value.id?{...r,status:value.status,version:value.version,resolution:value.resolution}:r)}))
  }
  const updateReview=()=>void task('Saving reviewer action',signal=>request(`/reviews/${review.id}`,signal,{expected_version:review.version,status:nextStatus,note,
    ...(nextStatus==='RESOLVED'?{resolution}:{} )}),acceptReview)
  const addNote=()=>void task('Adding case note',signal=>request(`/reviews/${review.id}/notes`,signal,{expected_version:review.version,note}),acceptReview)
  useEffect(()=>{
    if(!user)return
    const params=new URLSearchParams(window.location.search),runId=params.get('run'),claimRef=params.get('claim')
    if(!runId)return
    if(!/^[1-9][0-9]{0,9}$/.test(runId)||!claimRef||!/^[A-Z0-9][A-Z0-9_.:-]{0,63}$/.test(claimRef)){setError('Invalid linked review reference');return}
    void task('Opening saved queue case',async signal=>{
      const saved=await request('/runs/'+runId,signal),ticket=saved.reviews.find((r:any)=>r.claim_ref===claimRef)
      if(!ticket)throw new Error('The linked claim is not present in this saved run')
      const detail=await request('/reviews/'+ticket.id,signal);return{saved,detail}
    },({saved,detail})=>{openRun(saved);setSelected(claimRef);setReview(detail);setNextStatus(detail.allowed_transitions[0]??'')})
  },[user?.username])
  const record=run?.records.find((r:any)=>r.claim_ref===selected);const report=run?.report.records.find((r:any)=>r.claim_ref===selected)
  return <section className="prevention-page" aria-labelledby="prevention-title">
    <h2 id="prevention-title">Fraud review workbench</h2>
    <p>Screen submitted claims against your saved history, inspect why each alert fired, and track the evidence a reviewer needs before payment review.</p>
    <p className="notice">Alerts identify inconsistencies to verify. They do not prove fraud or approve or deny a claim. Use opaque member/provider references; avoid names, government IDs and real patient data in this research demonstration.</p>
    {!user&&<p role="status">Sign in through Auth / History to screen claims and access your private review queue.</p>}
    <div className="prevention-controls">
      <button onClick={()=>changeDraft(JSON.stringify(preventionDemo(),null,2))}>Load fabricated workflow example</button>
      <button onClick={()=>download('claim-review-template.csv',preventionCsvTemplate,'text/csv')}>Download CSV template</button>
      <label>Import claim CSV or JSON<input type="file" accept=".csv,.json" onChange={async event=>{
        const file=event.target.files?.[0];if(!file)return
        if(file.size>512_000){setError('Upload at most 500 KB');return}
        const version=epoch.current;const input=event.target
        try{const contents=await file.text();if(version===epoch.current)changeDraft(contents)}catch{if(version===epoch.current)setError('The selected file could not be read')}
        input.value=''
      }}/></label>
    </div>
    <details><summary>Import fields and model availability</summary>
      <p>Required CSV: claim_ref, member_ref, provider_ref, service_start, claim_type, amount_inr. Inpatient claims require service_end. Other omitted service_end dates mean a single-day service. Money uses INR digits with up to two decimals, without grouping commas.</p>
      <p>Optional fields include invoice_ref, service_code, invoice_total_inr, coverage_start, coverage_end, replaces_claim_ref, quantity and unit_price_inr. Supply both coverage dates. Quantity/unit price describe a single claimed line. JSON supports up to 50 claimed_items per record and optional model_context, as illustrated in the fabricated example.</p>
      <p>At most 100 claims per upload and 1,000 saved claim records per account. Only your account history is used. No model inputs are guessed: the trained-model tool runs only when JSON supplies the required model context. Entity references stay outside its ten-field feature input. Missing evidence remains visibly unassessed.</p>
    </details>
    <label>Claim upload contents<textarea aria-label="Claim upload contents" value={draft} onChange={event=>changeDraft(event.target.value)} rows={7} spellCheck={false}/></label>
    <label><input type="checkbox" checked={history} onChange={event=>{resetPending();requestKey.current=crypto.randomUUID();setHistory(event.target.checked);setRun(null);setReview(null);setSelected('')}}/> Compare with my saved account history</label>
    <div className="prevention-controls">
      <button disabled={!user||!!busy||!draft.trim()} onClick={save}>Screen and save review</button>
      <button disabled={!user||!!busy} onClick={()=>void task('Loading saved reviews',signal=>request('/runs',signal),value=>setRecent(value.runs))}>Load saved reviews</button>
      {run&&<button onClick={()=>download(`review-run-${run.id}.json`,JSON.stringify(run,null,2))}>Export private screening evidence</button>}
      {run&&<button disabled={!!busy} onClick={rescreen}>Rescreen saved claims with latest history</button>}
    </div>
    {busy&&<p role="status">{busy}…</p>}{error&&<p role="alert">{error}</p>}
    {recent.length>0&&<label>Saved review run<select aria-label="Saved review run" value={run?.id??''} onChange={event=>{if(event.target.value)void task('Loading saved run',signal=>request('/runs/'+event.target.value,signal),openRun)}}>
      <option value="">Choose a run</option>{recent.map(r=><option key={r.id} value={r.id}>Run {r.id}: {r.summary.claims} claims, {r.summary.claims_with_alerts} with alerts</option>)}
    </select></label>}
    {run&&<div aria-label="Saved screening results">
      <h3>Saved review run {run.id}</h3><p>{run.report.summary.claims} claims · {run.report.summary.claims_with_alerts} with alerts · {run.report.summary.findings} findings.</p>
      <p>Evidence snapshot: {new Date(run.created_at).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})} IST. The agent uses this saved snapshot; rescreen to include later account history. Previous runs remain unchanged.</p>
      <p>Amount on alerted claims: {formatMoney(Number(run.report.summary.review_amount_inr))}. This counts each claim once and represents neither prevented loss nor proven fraud.</p>
      <p>History considered: {run.report.history.records_considered} records. Superseded versions excluded: {run.report.history.excluded_amendments}.</p>
      <div className="prevention-table-scroll"><table aria-label="Screened claims"><thead><tr><th>Claim</th><th>Amount</th><th>Priority</th><th>Evidence alerts</th><th>Review state</th></tr></thead>
        <tbody>{run.report.records.map((r:any)=><tr key={r.claim_ref} aria-selected={r.claim_ref===selected}>
          <td><button onClick={()=>choose(r.claim_ref)}>{r.claim_ref}</button></td><td>{formatMoney(Number(r.amount_inr))}</td><td>{r.priority}</td>
          <td>{r.superseded?'Superseded by an explicit amendment':r.findings.length?r.findings.map((f:any)=>labels[f.code]).join('; '):'No alerts from available checks; human review remains required'}</td>
          <td>{statusLabel(run.reviews.find((ticket:any)=>ticket.claim_ref===r.claim_ref)?.status??'OPEN')}</td></tr>)}</tbody></table></div>
    </div>}
    {record&&report&&<article className="prevention-case" aria-label="Selected review case">
      <h3>Review {selected}</h3><p>Provider {record.provider_ref} · Member {record.member_ref} · {record.service_start} to {record.service_end}</p>
      <p><a href={`?tab=lineage&claim=${encodeURIComponent(selected)}`}>Inspect claim lineage and current version</a></p>
      {run.current_replacements?.[selected]&&<p role="status">Historical evidence: this claim was replaced by {run.current_replacements[selected]}. Open Claim Lineage to review its current version. A new investigation of this older claim is disabled.</p>}
      {run.amendment_state==='UNAVAILABLE'&&<p role="status">Current amendment state needs reconciliation. Saved evidence remains available; a new investigation is disabled.</p>}
      <h4>Evidence and verification steps</h4>
      {report.findings.length===0&&<p>No alert fired from the available evidence. This is not a claim approval or proof that every fraud method was assessed.</p>}
      {report.findings.map((finding:any)=><section key={finding.id} className="prevention-finding"><h4>{labels[finding.code]} — {statusLabel(finding.severity)} review signal</h4>
        <p>{finding.observation}</p><dl>{Object.entries(finding.evidence).map(([key,value])=><div key={key}><dt>{key.replaceAll('_',' ')}</dt><dd>{typeof value==='object'?JSON.stringify(value):String(value)}</dd></div>)}</dl>
        <p><strong>Verify:</strong> {finding.verification_step}</p><p>Possible legitimate explanations: {finding.alternative_explanations.join('; ')}.</p></section>)}
      <details><summary>Check coverage and missing evidence</summary><ul>{Object.entries(report.checks).map(([key,value])=><li key={key}>{key.replaceAll('_',' ')}: {statusLabel(String(value))}</li>)}</ul></details>
      <button disabled={!!busy||report.superseded||!!run.current_replacements?.[selected]||run.amendment_state==='UNAVAILABLE'} onClick={investigate}>Run evidence agent</button>
      {agent&&<section aria-label="Operational agent result"><h4>Evidence agent: {statusLabel(agent.recommendation.route)}</h4><p>Content digest verified. {agent.engine}. {agent.budget.tool_calls}/{agent.budget.maximum_tool_calls} tool calls.</p>
        <ol>{agent.trace.map((step:any)=><li key={step.tool}><strong>{step.tool.replaceAll('_',' ')}:</strong> {step.status} — {step.purpose}</li>)}</ol>
        <InputWarnings warnings={agent.presentation?.input_warnings}/>
        {agent.model_investigation?<EvidenceInvestigation data={{...agent.model_investigation,presentation:agent.presentation}}/>:<p>No trained-model score was produced: full model context was not supplied. Operational findings remain available for review.</p>}
      </section>}
      {review&&<section aria-label="Reviewer workflow"><h4>Reviewer action and audit timeline</h4><p>State: {statusLabel(review.status)} · Version {review.version}</p>
        <button onClick={()=>download(`review-case-${review.id}.json`,JSON.stringify({run_id:run.id,record,screening:report,review,agent},null,2))}>Export case and audit timeline</button>
        <label>Next review state<select aria-label="Next review state" value={nextStatus} onChange={event=>setNextStatus(event.target.value)}>{review.allowed_transitions.map((s:string)=><option key={s} value={s}>{statusLabel(s)}</option>)}</select></label>
        {nextStatus==='RESOLVED'&&<label>Resolution<select aria-label="Resolution" value={resolution} onChange={event=>setResolution(event.target.value)}>{['NO_ISSUE_FOUND','CORRECTION_REQUESTED','REFERRED_FOR_INVESTIGATION','INSUFFICIENT_EVIDENCE'].map(s=><option key={s} value={s}>{statusLabel(s)}</option>)}</select></label>}
        <label>Reviewer note<textarea aria-label="Reviewer note" rows={3} value={note} onChange={event=>setNote(event.target.value)} maxLength={2000}/></label>
        <div className="prevention-controls"><button disabled={!!busy||note.trim().length<8||!nextStatus} onClick={updateReview}>Save reviewer action</button>
        <button disabled={!!busy||note.trim().length<8} onClick={addNote}>Add note without changing state</button></div>
        <p>Resolve only after checking source records. A case resolution records a review outcome; it does not execute an insurance payment or denial.</p>
        <ol>{review.events.map((event:any,index:number)=><li key={index}>{event.type==='NOTE'?'Case note':statusLabel(event.to_status)} — {event.note} <time>{new Date(event.created_at).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})} IST</time></li>)}</ol>
      </section>}
    </article>}
  </section>
}
