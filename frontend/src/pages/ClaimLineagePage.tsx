import {useEffect,useRef,useState} from 'react'
import {apiFetch,apiErrorMessage} from '../lib/api'
import {useAuth} from '../lib/auth'
import {formatMoney} from '../lib/format'
import {lineageReference,verifyLineage,type ClaimLineage} from '../lib/lineage'
import '../styles/prevention.css'

export function ClaimLineagePage(){
  const {user}=useAuth(),[reference,setReference]=useState(()=>new URLSearchParams(window.location.search).get('claim')??'')
  const [snapshot,setSnapshot]=useState<{owner:string;data:ClaimLineage}|null>(null),[error,setError]=useState(''),[busy,setBusy]=useState(false)
  const epoch=useRef(0),controller=useRef<AbortController|null>(null)
  const report=user&&snapshot?.owner===user.username?snapshot.data:null
  const invalidate=()=>{++epoch.current;controller.current?.abort();setSnapshot(null);setError('');setBusy(false)}
  const inspect=async(input:string)=>{
    invalidate();if(!user)return
    let claim:string;try{claim=lineageReference(input)}catch(cause){setError((cause as Error).message);return}
    const ticket=++epoch.current,abort=new AbortController();controller.current=abort;setBusy(true)
    try{
      const response=await apiFetch(`/api/prevention/claims/${encodeURIComponent(claim)}/lineage`,{signal:abort.signal})
      const data=await response.json();if(!response.ok)throw new Error(apiErrorMessage(data))
      if(!await verifyLineage(data,claim))throw new Error('Lineage failed content, reference or exact amount checks. No verified timeline is displayed.')
      if(ticket===epoch.current&&!abort.signal.aborted)setSnapshot({owner:user.username,data})
    }catch(cause){if(ticket===epoch.current&&!abort.signal.aborted)setError(cause instanceof Error?cause.message:'Lineage unavailable')}
    finally{if(ticket===epoch.current&&!abort.signal.aborted)setBusy(false)}
  }
  useEffect(()=>{
    invalidate();const linked=new URLSearchParams(window.location.search).get('claim')??'';setReference(linked)
    if(user&&linked)void inspect(linked)
    return()=>{++epoch.current;controller.current?.abort()}
  },[user?.username])
  const exportLineage=()=>{
    if(!report)return
    const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}))
    const link=document.createElement('a');link.href=url;link.download=`private-claim-lineage-${report.requested_claim_ref}.json`;link.click();URL.revokeObjectURL(url)
  }
  return <section className="prevention-page" aria-labelledby="claim-lineage-title"><h2 id="claim-lineage-title">Claim Lineage</h2>
    <p>Follow explicit amendments from the original account claim to its current version. Compare exact amount changes and open each version's latest saved review.</p>
    <p className="notice">Linkage comes from supplied account references. It does not establish identity, document authenticity or fraud. Historical screening snapshots stay unchanged; replaced claims cannot start fresh investigations.</p>
    {!user&&<p role="status">Sign in through Auth / History to inspect private claim lineage.</p>}
    <label>Opaque claim reference<input aria-label="Lineage claim reference" maxLength={64} value={reference} onChange={event=>{invalidate();setReference(event.target.value)}}/></label>
    <div className="prevention-controls"><button disabled={!user||busy||!reference.trim()} onClick={()=>void inspect(reference)}>Inspect claim lineage</button>
      {report&&<button onClick={exportLineage}>Export private lineage</button>}</div>
    {busy&&<p role="status">Checking account amendment history…</p>}{error&&<p role="alert">{error}</p>}
    {report&&<article aria-label="Verified claim lineage"><h3>Current version: {report.current_claim_ref}</h3>
      <p>Content, requested reference and exact amount deltas verified. Requested {report.requested_claim_ref} is {report.requested_is_current?'the current version':'a historical version'}.</p>
      <p>Snapshot: {new Date(report.snapshot_utc).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})} IST. Model calls: {report.model_calls}. No model score or automatic claim decision is produced.</p>
      <div className="prevention-table-scroll"><table aria-label="Claim amendment timeline"><thead><tr><th>Version reference</th><th>Service dates</th><th>Claim amount</th><th>Change from prior</th><th>Changed fields</th><th>Latest saved case</th></tr></thead><tbody>
        {report.nodes.map(node=><tr key={node.claim_ref}><td>{node.claim_ref}<br/>{node.current?'Current':'Historical'}{node.replaces_claim_ref&&<><br/>Replaces {node.replaces_claim_ref}</>}</td>
          <td>{node.service_start} to {node.service_end}</td><td>{formatMoney(Number(node.amount_inr))}</td>
          <td>{node.amount_change_inr===null?'Original version':formatMoney(Number(node.amount_change_inr))}</td>
          <td>{node.replaces_claim_ref?node.changed_fields.map(field=>field.replaceAll('_',' ')).join('; ')||'No evidence fields changed':'Original supplied evidence'}</td>
          <td>{node.latest_case?<><a href={`?tab=prevention&run=${node.latest_case.run_id}&claim=${encodeURIComponent(node.claim_ref)}`}>Open {node.claim_ref} saved case</a><br/>{node.latest_case.status.replaceAll('_',' ')} · v{node.latest_case.version}</>:'No retained saved case'}</td></tr>)}
      </tbody></table></div>
      <p>Changed-field names summarize submitted differences; they do not certify that a correction is true. Open the source evidence and verify it before any reviewer action. A concurrent amendment can make this snapshot historical; refresh before using it.</p>
    </article>}
  </section>
}
