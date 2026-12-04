import { useEffect,useRef,useState } from 'react'
import { apiFetch,apiErrorMessage } from '../lib/api'
import { useAuth } from '../lib/auth'
import { formatMoney } from '../lib/format'
import '../styles/prevention.css'

export function ReviewQueuePage(){
  const {user}=useAuth(),[status,setStatus]=useState('ACTIVE'),[priority,setPriority]=useState('ALL'),[query,setQuery]=useState('')
  const [page,setPage]=useState(1),[snapshot,setSnapshot]=useState<any>(null),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const [refresh,setRefresh]=useState(0),epoch=useRef(0)
  const queue=snapshot&&user&&snapshot.owner===user.username?snapshot.data:null
  useEffect(()=>{setSnapshot(null);setError('');setQuery('');setStatus('ACTIVE');setPriority('ALL');setPage(1)},[user?.username])
  useEffect(()=>{
    const ticket=++epoch.current,abort=new AbortController();setSnapshot(null);setError('');setBusy(false)
    if(!user)return()=>abort.abort()
    setBusy(true)
    const timer=window.setTimeout(()=>void(async()=>{
      try{
        const params=new URLSearchParams({status,priority,q:query,page:String(page),limit:'25'})
        const response=await apiFetch('/api/prevention/queue?'+params,{signal:abort.signal})
        const data=await response.json();if(!response.ok)throw new Error(apiErrorMessage(data))
        if(ticket===epoch.current&&!abort.signal.aborted)setSnapshot({owner:user.username,data})
      }catch(cause){if(ticket===epoch.current&&!abort.signal.aborted)setError(cause instanceof Error?cause.message:'Queue unavailable')}
      finally{if(ticket===epoch.current&&!abort.signal.aborted)setBusy(false)}
    })(),250)
    return()=>{++epoch.current;window.clearTimeout(timer);abort.abort()}
  },[user?.username,status,priority,query,page,refresh])
  const exportPage=()=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify({scope:'Current filtered page only',...queue},null,2)],{type:'application/json'}))
    const a=document.createElement('a');a.href=url;a.download=`private-review-queue-page-${page}.json`;a.click();URL.revokeObjectURL(url)
  }
  return <section className="prevention-page" aria-labelledby="review-queue-title"><h2 id="review-queue-title">Review Queue</h2>
    <p>Work through the latest saved case for each claim, ordered by screening priority and then oldest case first. Explicitly replaced claim versions are excluded. Earlier runs remain in your audit history.</p>
    {!user&&<p role="status">Sign in through Auth / History to see your account's review queue.</p>}
    <div className="prevention-controls"><label>Review status<select aria-label="Queue review status" value={status} onChange={e=>{setPage(1);setStatus(e.target.value)}}>
      {['ACTIVE','ALL','OPEN','IN_REVIEW','AWAITING_DOCUMENTS','ESCALATED','RESOLVED'].map(s=><option key={s} value={s}>{s.replaceAll('_',' ')}</option>)}</select></label>
      <label>Priority<select aria-label="Queue priority" value={priority} onChange={e=>{setPage(1);setPriority(e.target.value)}}>{['ALL','P2','P3','P4'].map(p=><option key={p}>{p}</option>)}</select></label>
      <label>Claim, member or provider reference<input aria-label="Search queue references" maxLength={64} value={query} onChange={e=>{setPage(1);setQuery(e.target.value)}}/></label>
      <button disabled={!user||busy} onClick={()=>setRefresh(n=>n+1)}>Refresh queue</button>
    </div>
    {busy&&<p role="status">Loading current review cases…</p>}{error&&<p role="alert">{error}</p>}
    {queue&&<><p>{queue.summary.unresolved} unresolved · {queue.summary.resolved} resolved latest cases. P2: {queue.summary.priority_counts.P2} · P3: {queue.summary.priority_counts.P3} · P4: {queue.summary.priority_counts.P4}.</p>
      <p>Amount on unresolved claims: {formatMoney(Number(queue.summary.review_amount_inr))}. This is review workload, not proven fraud or prevented loss. Summary counts cover the latest cases before filters.</p>
      <p>{queue.total_filtered} matching cases · page {queue.page} of {queue.page_count}. Snapshot: {new Date(queue.snapshot_utc).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})} IST.</p>
      {!queue.items.length?<p>No cases match these filters. Screen and save claims in Fraud Workbench to create review cases.</p>:<div className="prevention-table-scroll"><table aria-label="Latest claim review queue"><thead><tr><th>Priority</th><th>Claim</th><th>Member / provider</th><th>Amount</th><th>Status / version</th><th>Screening signals</th></tr></thead><tbody>
        {queue.items.map((row:any)=><tr key={row.id}><td>{row.priority}</td><td><a href={`?tab=prevention&run=${row.run_id}&claim=${encodeURIComponent(row.claim_ref)}`}>{row.claim_ref}</a></td>
          <td>{row.member_ref}<br/>{row.provider_ref}</td><td>{formatMoney(Number(row.amount_inr))}</td><td>{row.status.replaceAll('_',' ')} · v{row.version}</td><td>{row.finding_codes.length?row.finding_codes.map((s:string)=>s.replaceAll('_',' ')).join('; '):'No alert from available evidence; human review remains required'}</td></tr>)}
      </tbody></table></div>}
      <div className="prevention-controls"><button disabled={page<=1||busy} onClick={()=>setPage(n=>n-1)}>Previous queue page</button>
        <button disabled={page>=queue.page_count||busy} onClick={()=>setPage(n=>n+1)}>Next queue page</button><button onClick={exportPage}>Export this queue page privately</button></div>
    </>}
  </section>
}
