import { useEffect,useRef,useState } from 'react'
import { apiFetch,apiErrorMessage } from '../lib/api'
import { useAuth } from '../lib/auth'
import { fileDigest,verifyDocumentReport } from '../lib/documents'
import '../styles/prevention.css'

export function DocumentChecksPage(){
  const {user}=useAuth(),[file,setFile]=useState<File|null>(null),[reference,setReference]=useState(''),[remember,setRemember]=useState(false)
  const [expected,setExpected]=useState(''),[currency,setCurrency]=useState(false),[snapshot,setSnapshot]=useState<any>(null)
  const [error,setError]=useState(''),[busy,setBusy]=useState(false),epoch=useRef(0),controller=useRef<AbortController|null>(null),input=useRef<HTMLInputElement>(null)
  const report=snapshot&&user&&snapshot.owner===user.username?snapshot.data:null
  const invalidate=()=>{++epoch.current;controller.current?.abort();setSnapshot(null);setError('');setBusy(false)}
  useEffect(()=>{invalidate();setFile(null);setReference('');setRemember(false);setExpected('');setCurrency(false);if(input.current)input.current.value=''
    return()=>{++epoch.current;controller.current?.abort()}},[user?.username])
  const inspect=async()=>{
    invalidate();if(!file||!user)return
    if(file.size>10*1024*1024){setError('Choose a document of at most 10 MB');return}
    const ticket=++epoch.current,abort=new AbortController();controller.current=abort;setBusy(true)
    try{
      const body=new FormData();body.set('file',file);body.set('remember_fingerprint',String(remember));body.set('document_currency',currency?'INR':'unknown')
      if(reference.trim())body.set('claim_reference',reference.trim());if(expected.trim())body.set('expected_amount_inr',expected.trim())
      const sha=await fileDigest(file)
      if(ticket!==epoch.current||abort.signal.aborted)return
      const response=await apiFetch('/api/documents/inspect',{method:'POST',body,signal:abort.signal,timeoutMs:50000})
      const data=await response.json();if(!response.ok)throw new Error(apiErrorMessage(data))
      if(!await verifyDocumentReport(data,sha,{claim_reference:reference.trim().toUpperCase()||null,remember_fingerprint:remember,
          document_currency:currency?'INR':'unknown',expected_amount_inr:expected.trim()||null}))throw new Error('Document evidence failed content, file or request binding checks. No verified report is displayed.')
      if(ticket===epoch.current&&!abort.signal.aborted)setSnapshot({owner:user.username,data})
    }catch(cause){if(ticket===epoch.current&&!abort.signal.aborted)setError(cause instanceof Error?cause.message:'Document analysis unavailable')}
    finally{if(ticket===epoch.current&&!abort.signal.aborted)setBusy(false)}
  }
  const exportReport=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=`private-document-check-${report.sha256.slice(0,12)}.json`;a.click();URL.revokeObjectURL(url)}
  return <section className="prevention-page" aria-labelledby="document-check-title"><h2 id="document-check-title">Document Checks</h2>
    <p>Inspect an invoice locally for a text layer, extracted totals, line consistency, metadata signals and same-account duplicate fingerprints. No document image is sent to a cloud model, and no fraud probability is generated.</p>
    <p className="notice">These are evidence checks for a human reviewer. A repeated invoice may be a legitimate resubmission, and editing metadata does not establish tampering. Use fabricated research documents in this demonstration.</p>
    {!user&&<p role="status">Sign in through Auth / History to inspect private documents.</p>}
    <label>PDF, PNG or JPEG document<input ref={input} aria-label="Document file" type="file" accept="application/pdf,image/png,image/jpeg" onChange={e=>{invalidate();const selected=e.target.files?.[0]??null;setFile(selected);if(selected&&selected.size>10*1024*1024)setError('Choose a document of at most 10 MB')}}/></label>
    <label>Opaque claim reference (optional)<input aria-label="Document claim reference" maxLength={60} value={reference} onChange={e=>{invalidate();setReference(e.target.value)}}/></label>
    <label><input type="checkbox" checked={remember} onChange={e=>{invalidate();setRemember(e.target.checked)}}/> Remember account fingerprint metadata for later duplicate checks</label>
    <p>If enabled, this retains hashes, document type, extracted total, your optional reference and timestamp. The original upload is discarded after analysis. Other accounts' matches are not disclosed.</p>
    <label>Expected claim amount in INR (optional)<input aria-label="Expected document amount" inputMode="decimal" value={expected} onChange={e=>{invalidate();setExpected(e.target.value)}} placeholder="1000.00"/></label>
    <label><input type="checkbox" checked={currency} onChange={e=>{invalidate();setCurrency(e.target.checked)}}/> I confirm this document prints amounts in INR</label>
    <p>Currency is your declaration, not an independent validation. An unknown currency or missing total stays unassessed; no exchange rate is guessed.</p>
    <div className="prevention-controls"><button disabled={!user||!file||busy||file.size>10*1024*1024} onClick={()=>void inspect()}>Inspect document locally</button>{report&&<button onClick={exportReport}>Export private document report</button>}</div>
    {busy&&<p role="status">Checking the local document…</p>}{error&&<p role="alert">{error}</p>}
    {report&&<article aria-label="Local document evidence"><h3>Document evidence</h3>
      <p>Content digest, uploaded file and request options verified. Forensics-only triage: {report.verdict} · heuristic integrity index {report.integrity_score}/100. This index is not fraud probability or a calibrated trust score; amount and exact-line checks below are separate.</p>
      <p>{report.kind.toUpperCase()} · {report.pages} page(s) · text layer {report.text_layer?'available':'unavailable'}. Retention: {report.stored}.</p>
      <p>Cloud calls: {report.cloud_calls}. Trained-model score: not produced.</p>
      <h4>Document review plan: {report.review_plan.route.replaceAll('_',' ')}</h4>
      <ol>{report.review_plan.actions.map((action:any)=><li key={action.code}><strong>{action.reason}</strong><p>{action.next_step}</p><small>Evidence: {action.evidence_refs.join(' · ')}</small></li>)}</ol>
      <h4>Expected amount comparison: {report.amount_comparison.status}</h4><p>{report.amount_comparison.reason}</p>
      {report.amount_comparison.expected_inr&&<p>Expected ₹{report.amount_comparison.expected_inr} · extracted ₹{report.amount_comparison.extracted_inr} · difference ₹{report.amount_comparison.difference_inr}. {report.amount_comparison.currency_basis}.</p>}
      {report.vlm&&<p>{report.vlm.reason}</p>}
      <h4>Exact line arithmetic: {report.exact_line_arithmetic.status}</h4><p>{report.exact_line_arithmetic.reason}</p>
      {report.exact_line_arithmetic.printed_line_sum&&<p>Extracted line sum: {report.exact_line_arithmetic.printed_line_sum} · printed total: {report.exact_line_arithmetic.printed_document_total} · difference: {report.exact_line_arithmetic.difference} · inconsistent lines: {report.exact_line_arithmetic.line_mismatch_count}.</p>}
      <h4>Document signals</h4>{report.signals.length?<ul>{report.signals.map((s:any,i:number)=><li key={i}><strong>{s.signal}: {s.severity}</strong><p>{s.detail}</p></li>)}</ul>:<p>No signal from the implemented checks. Missing or unassessed evidence does not prove authenticity.</p>}
      <h4>Consistency checks</h4>{report.checks.length?<ul>{report.checks.map((c:any,i:number)=><li key={i}>{c.check??c.name??c.rule}: {c.status} — {c.detail??c.reason} {c.tolerance??''}</li>)}</ul>:<p>No consistency check could be assessed from the extracted evidence.</p>}
      <h4>Same-account duplicate matches</h4>{report.duplicates.length?<ul>{report.duplicates.map((d:any,i:number)=><li key={i}>{d.match} · {d.claim_reference??'no saved reference'} · {new Date(/[Zz]|[+-]\d\d:\d\d$/.test(d.seen_at)?d.seen_at:d.seen_at.replace(' ','T')+'Z').toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})} IST</li>)}</ul>:<p>No matching account fingerprint found within the bounded history.</p>}
      <details><summary>Extracted fields and evidence sources</summary><pre style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{JSON.stringify({fields:report.extracted,sources:report.field_sources},null,2)}</pre></details>
      <details><summary>Metadata and content fingerprints</summary><pre style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>{JSON.stringify({sha256:report.sha256,dhash:report.dhash,metadata:report.metadata},null,2)}</pre></details>
    </article>}
  </section>
}
