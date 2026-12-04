import {useEffect,useRef,useState} from 'react'
import {useAuth} from '../lib/auth'
import {apiFetch} from '../lib/api'
import {publicCase,caseMethods,isMissingEvidenceResponse} from '../lib/publicCase'
import '../styles/prevention.css'

type Observation={method:string;status:number|null;outcome:string;verified:boolean}
export function PublicCasePage(){
  const {user}=useAuth(),[rows,setRows]=useState<Observation[]>([]),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const revision=useRef(0),controller=useRef<AbortController|null>(null)
  useEffect(()=>{++revision.current;controller.current?.abort();setRows([]);setError('');setBusy(false)
    return()=>{++revision.current;controller.current?.abort()}},[user?.username])
  const run=async()=>{
    controller.current?.abort();const abort=new AbortController();controller.current=abort
    const ticket=++revision.current;setRows([]);setError('');setBusy(true)
    try{
      for(const method of caseMethods){
        if(abort.signal.aborted||ticket!==revision.current)break
        const response=await apiFetch(method.path,{method:'POST',headers:{'Content-Type':'application/json'},
          body:JSON.stringify(method.path==='/api/decision/custom'?{decision_provider:'heuristic'}:{}),signal:abort.signal,timeoutMs:20000})
        const data=await response.json(),verified=isMissingEvidenceResponse(response.status,data)
        if(ticket!==revision.current||abort.signal.aborted)break
        const observation={method:method.label,status:response.status,verified,
          outcome:verified?'Rejected incomplete context; no claim score':response.ok?'Unexpected acceptance: do not use any score':'Not verified; inspect service or sign-in state'}
        setRows(previous=>[...previous,observation])
      }
    }catch(cause){if(ticket===revision.current&&!abort.signal.aborted)setError(cause instanceof Error?cause.message:'Service check unavailable')}
    finally{if(ticket===revision.current&&!abort.signal.aborted)setBusy(false)}
  }
  const download=()=>{
    const record={recorded_utc:new Date().toISOString(),public_case_id:publicCase.id,source:publicCase.source,source_publication:publicCase.publicationDate,
      observations:rows,scope:'Missing-context contract checks, not inference, fraud accuracy or source-authenticity verification.',patient_claim:null}
    const url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'})),link=document.createElement('a')
    link.href=url;link.download='public-case-contract-check.json';link.click();URL.revokeObjectURL(url)
  }
  return <section className="prevention-page" aria-labelledby="public-case-title"><h2 id="public-case-title">Public Case Audit</h2>
    <p>Test what this website can support from a real public source, and where it must abstain. A documented scheme does not supply an individual patient's model features.</p>
    <section className="card" aria-label="Public source"><h3>{publicCase.title}</h3><p><a href={publicCase.source} target="_blank" rel="noreferrer">Read the official source</a> · {publicCase.publisher}</p>
      <p>Source publication: {publicCase.publicationDate}. Reviewed: {publicCase.reviewedDate}. This is a dated source snapshot, not a statement of the latest court status.</p>
      <p>{publicCase.scope}.</p><dl>{publicCase.facts.map(row=><div key={row.fact}><dt><strong>{row.fact}</strong></dt><dd>{row.reason}</dd></div>)}</dl>
      <details><summary>Fetched source provenance</summary><p>SHA-256 of the fetched public HTML: <code style={{overflowWrap:'anywhere'}}>{publicCase.sourceHtmlSha256}</code>. A content hash does not authenticate a legal finding or an individual claim.</p></details>
    </section>
    <section className="card" aria-label="Model eligibility"><h3>Individual claim inputs are unavailable</h3>
      <p>No model score or patient-level accuracy result can be computed from this source without inventing inputs. The source outcome is kept separate from the feature vector.</p>
      <ul>{publicCase.missing.map(value=><li key={value}>{value}</li>)}</ul>
      <p>The website's demonstration INR mapping is not an exchange rate or validated U.S.-to-India transfer. Even complete foreign claim inputs would require independent domain validation.</p>
    </section>
    <section className="card" aria-label="Cross-method contract checks"><h3>Check all method families</h3>
      <p>This sends an empty patient context to six authenticated local routes. It checks that absent evidence is rejected before inference. It does not submit scheme totals, provider age, names or case outcomes, and makes no cloud request.</p>
      {!user&&<p role="status">Sign in through Auth / History to check the service contracts.</p>}
      <div className="prevention-controls"><button disabled={!user||busy} onClick={()=>void run()}>Check missing-evidence handling</button>
        {rows.length>0&&<button onClick={download}>Export observed contract results</button>}</div>
      {busy&&<p role="status">Checking local evidence requirements…</p>}{error&&<p role="alert">{error}</p>}
      <p>Scroll the table horizontally on narrow screens to read HTTP status and the observed result.</p>
      <div className="prevention-table-scroll" tabIndex={0} role="region" aria-label="Scrollable method results"><table aria-label="Observed method eligibility"><thead><tr><th>Method family</th><th>HTTP</th><th>Observed result</th></tr></thead>
        <tbody>{caseMethods.map(method=>{const row=rows.find(value=>value.method===method.label);return <tr key={method.path}><td>{method.label}</td><td>{row?.status??'—'}</td><td>{row?.outcome??'Not checked; source lacks required claim inputs'}</td></tr>})}</tbody></table></div>
      {rows.length===caseMethods.length&&!busy&&<p role="status">{rows.every(row=>row.verified)?'All six method families rejected missing claim evidence. No fraud score was produced.':'Some contracts were not verified. Do not treat this check as a pass.'}</p>}
    </section>
    <section className="card"><h3>Source verification plan for a human reviewer</h3><ol>{publicCase.actions.map(value=><li key={value}>{value}</li>)}</ol>
      <p>These review suggestions do not establish that this software would have prevented the historical scheme. Document authenticity, medical need and financial relationships require independent evidence.</p></section>
    <p>For actual model execution, use an explicitly fictional complete control in <a href="?tab=decision">Decision Model</a> or <a href="?tab=explorer">Evidence Explorer</a>. Those outputs must remain labelled as fictional controls, separate from this public case.</p>
  </section>
}
