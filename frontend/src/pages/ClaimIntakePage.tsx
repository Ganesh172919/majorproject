import {useEffect,useRef,useState} from 'react'
import {apiFetch,apiErrorMessage} from '../lib/api'
import {useAuth} from '../lib/auth'
import {buildIntake,emptyIntake,fictionalIntake,intakeLineTotal,verifyIntakeReceipt,type IntakeDraft,type IntakeLine} from '../lib/intake'
import '../styles/prevention.css'

export function ClaimIntakePage(){
  const {user}=useAuth(),[draft,setDraft]=useState<IntakeDraft>(emptyIntake),[error,setError]=useState(''),[busy,setBusy]=useState(false)
  const [preview,setPreview]=useState<{lineTotal:string|null;amount:string;model:boolean}|null>(null)
  const [saved,setSaved]=useState<{owner:string;data:any}|null>(null),epoch=useRef(0),controller=useRef<AbortController|null>(null),key=useRef(crypto.randomUUID())
  const receipt=saved&&user&&saved.owner===user.username?saved.data:null
  const invalidate=()=>{++epoch.current;controller.current?.abort();setSaved(null);setPreview(null);setError('');setBusy(false)}
  const update=<K extends keyof IntakeDraft>(field:K,value:IntakeDraft[K])=>{invalidate();key.current=crypto.randomUUID();setDraft(previous=>({...previous,[field]:value}))}
  useEffect(()=>{invalidate();setDraft(emptyIntake());key.current=crypto.randomUUID();return()=>{++epoch.current;controller.current?.abort()}},[user?.username])
  const validate=()=>{invalidate();try{const claim=buildIntake(draft);setPreview({lineTotal:intakeLineTotal(claim),amount:claim.amount_inr,model:!!claim.model_context})}
    catch(cause){setError(cause instanceof Error?cause.message:'Intake validation failed')}}
  const save=async()=>{
    invalidate();if(!user)return
    let claim:ReturnType<typeof buildIntake>;try{claim=buildIntake(draft)}catch(cause){setError(cause instanceof Error?cause.message:'Intake validation failed');return}
    const ticket=++epoch.current,abort=new AbortController();controller.current=abort;setBusy(true)
    try{
      const response=await apiFetch('/api/prevention/runs',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({records:[claim],include_history:true,request_key:key.current}),signal:abort.signal,timeoutMs:25000})
      const data=await response.json();if(!response.ok)throw new Error(apiErrorMessage(data))
      if(!verifyIntakeReceipt(data,claim))throw new Error('Saved evidence does not match this intake. No verified saved-case link is displayed.')
      if(ticket===epoch.current&&!abort.signal.aborted)setSaved({owner:user.username,data})
    }catch(cause){if(ticket===epoch.current&&!abort.signal.aborted)setError(cause instanceof Error?cause.message:'Saving failed. Retry unchanged fields safely with the same request key.')}
    finally{if(ticket===epoch.current&&!abort.signal.aborted)setBusy(false)}
  }
  const input=(name:keyof IntakeDraft,label:string,type='text',required=false)=>
    <label key={name}>{label}<input id={'intake-'+name} aria-label={label} type={type} value={String(draft[name])} required={required}
      maxLength={type==='text'?64:undefined} inputMode={name.includes('inr')?'decimal':undefined} onChange={event=>update(name,event.target.value as never)}/></label>
  const select=(name:keyof IntakeDraft,label:string,values:string[])=>
    <label key={name}>{label}<select aria-label={label} value={String(draft[name])} required onChange={event=>update(name,event.target.value as never)}>
      <option value="">Select a value</option>{values.map(value=><option key={value} value={value}>{value}</option>)}</select></label>
  const lineChange=(index:number,field:keyof IntakeLine,value:string)=>update('lines',draft.lines.map((line,i)=>i===index?{...line,[field]:value}:line))
  return <section className="prevention-page" aria-labelledby="claim-intake-title"><h2 id="claim-intake-title">Claim Intake</h2>
    <p>Create an account-scoped claim review using exact source INR amounts, dates and opaque references. Screening uses the existing seven operational checks and saved account history.</p>
    <p className="notice">Use fictional research controls here. Findings require source verification and human review; saving a case does not approve payment, establish fraud or produce a classifier score.</p>
    {!user&&<p role="status">Sign in through Auth / History to save a private intake review.</p>}
    <div className="prevention-controls"><button type="button" onClick={()=>{invalidate();key.current=crypto.randomUUID();setDraft(fictionalIntake())}}>Load fictional intake example</button>
      <button type="button" onClick={()=>{invalidate();key.current=crypto.randomUUID();setDraft(emptyIntake())}}>Clear intake</button></div>
    <form onSubmit={event=>{event.preventDefault();void save()}}>
      <fieldset><legend>Claim and service evidence</legend><div className="intake-grid">
        {input('claim_ref','Claim reference','text',true)}{input('member_ref','Member reference','text',true)}{input('provider_ref','Provider reference','text',true)}
        {input('service_start','Service start','date',true)}{input('service_end','Service end','date',true)}{select('claim_type','Claim type',['Emergency','Inpatient','Outpatient','Routine'])}
        {input('amount_inr','Claim amount in INR','text',true)}{input('invoice_ref','Invoice reference (optional)')}{input('invoice_total_inr','Invoice total in INR (optional)')}
        {input('service_code','Service code (optional)')}{input('coverage_start','Coverage start (optional)','date')}{input('coverage_end','Coverage end (optional)','date')}
        {input('replaces_claim_ref','Replaced claim reference (optional)')}</div>
        <p>Corrections need a new claim reference and the prior reference. Existing evidence is immutable. Dates and amounts are supplied evidence, not independently verified records.</p>
        <label><input type="checkbox" checked={draft.declared_inr} onChange={event=>update('declared_inr',event.target.checked)} required/> I confirm the source amounts are in INR</label>
      </fieldset>
      <fieldset><legend>Claimed lines (optional)</legend><p>Only enter lines actually being claimed. Blank discount and tax fields mean zero; the form does not change the claim amount to fit their sum.</p>
        {draft.lines.map((line,index)=><fieldset key={index}><legend>Line {index+1}</legend><div className="intake-grid">
          {(['service_code','quantity','unit_price_inr','discount_inr','tax_inr'] as const).map(field=><label key={field}>{field.replaceAll('_',' ')}
            <input aria-label={`Line ${index+1} ${field.replaceAll('_',' ')}`} value={line[field]} required={!['discount_inr','tax_inr'].includes(field)} maxLength={64}
              inputMode={field==='quantity'?'numeric':field.includes('inr')?'decimal':'text'} onChange={event=>lineChange(index,field,event.target.value)}/></label>)}</div>
          <button type="button" onClick={()=>update('lines',draft.lines.filter((_,i)=>i!==index))}>Remove line {index+1}</button></fieldset>)}
        <button type="button" disabled={draft.lines.length>=50} onClick={()=>update('lines',[...draft.lines,{service_code:'',quantity:'',unit_price_inr:'',discount_inr:'',tax_inr:''}])}>Add claimed line</button>
      </fieldset>
      <fieldset><legend>Optional intake model context</legend><label><input type="checkbox" checked={draft.model_enabled} onChange={event=>update('model_enabled',event.target.checked)}/> Supply all model context fields explicitly</label>
        <p>Leave this off when context is unavailable. Operational screening still works. A saved-case investigation can call the frozen intake model only when the complete context is supplied; no missing demographic or income value is guessed.</p>
        {draft.model_enabled&&<div className="intake-grid">{input('age','Member age','text',true)}{select('gender','Model gender',['F','M'])}
          {input('annual_income_inr','Annual income in INR','text',true)}{select('marital_status','Marital status',['Divorced','Married','Single','Widowed'])}
          {select('employment_status','Employment status',['Employed','Retired','Student','Unemployed'])}{select('provider_specialty','Provider specialty',['Cardiology','General Practice','Neurology','Orthopedics','Pediatrics'])}
          {select('submission_method','Submission method',['Online','Paper','Phone'])}</div>}
      </fieldset>
      <div className="prevention-controls"><button type="button" disabled={busy} onClick={validate}>Validate intake locally</button>
        <button type="submit" disabled={!user||busy}>Screen and save intake</button></div>
    </form>
    {busy&&<p role="status">Screening and saving supplied evidence…</p>}{error&&<p role="alert">{error}</p>}
    {preview&&<article aria-label="Local intake validation"><h3>Local intake validation</h3><p>Claim amount: ₹{preview.amount}. {preview.lineTotal===null?'No claimed lines supplied.':`Exact claimed-line total: ₹${preview.lineTotal}. ${preview.lineTotal===preview.amount?'Line sum matches the claim.':'Line sum differs; it remains source evidence for screening.'}`}</p>
      <p>Model context: {preview.model?'explicitly supplied':'unavailable; no model score will be guessed'}. No service or model was called by this validation.</p></article>}
    {receipt&&<article aria-label="Saved intake review"><h3>Intake saved: {receipt.records[0].claim_ref}</h3><p>Returned claim evidence matches this form. Saved run {receipt.id} contains {receipt.report.summary.findings} operational findings. A finding is a verification task, not a fraud determination.</p>
      <p><a style={{display:'inline-block',padding:'.5rem'}} href={`?tab=prevention&run=${receipt.id}&claim=${encodeURIComponent(receipt.records[0].claim_ref)}`}>Open saved intake review and AI evidence</a></p>
      <p>Retrying unchanged fields uses the same request key. Editing fields starts a new request; use an explicit amendment to correct an existing claim reference.</p></article>}
  </section>
}
