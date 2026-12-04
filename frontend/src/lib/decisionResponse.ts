import {intakeFields,verifyDecisionTrace} from './reviewExplanation'
const models=['LogisticRegression','RandomForest','XGBoost','SVM','GradientBoosting','DenseMLP']
const defaults={decision_provider:'openrouter',decision_model_id:null,decision_focus:'screening',decision_evidence_scope:'quick',
  decision_allow_backup:false,agent_reasoning:'local',claim_id:null}
const stable=(value:any):string=>value===null||typeof value!=='object'?JSON.stringify(value):Array.isArray(value)?'['+value.map(stable).join(',')+']':'{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+stable(value[key])).join(',')+'}'
const probability=(value:any)=>typeof value==='number'&&Number.isFinite(value)&&value>=0&&value<=1
/** Content consistency and exact request binding; this is not signed source identity. */
export async function verifyDecisionResponse(data:any,input:Record<string,unknown>,rate:number):Promise<boolean>{
  try{
    if(data?.success!==true||data.amount_currency!=='INR'||data.inr_per_model_unit!==rate||!Number.isFinite(rate)||rate<=0)return false
    const binding=data.request_binding
    if(binding?.schema_version!=='decision-request-v1'||typeof binding.canonical_request!=='string'||binding.canonical_request.length>10000)return false
    const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(binding.canonical_request))
    if([...new Uint8Array(bytes)].map(byte=>byte.toString(16).padStart(2,'0')).join('')!==binding.sha256)return false
    const claim:Record<string,unknown>=Object.fromEntries([...intakeFields,'Cluster'].map(key=>[key,input[key]]))
    if(Object.values(claim).some(value=>value===undefined||value===null))return false
    claim.ClaimAmount=Number(claim.ClaimAmount)/rate;claim.PatientIncome=Number(claim.PatientIncome)/rate
    const options=Object.fromEntries(Object.entries(defaults).map(([key,value])=>[key,input[key]??value]))
    if(options.decision_model_id==='')options.decision_model_id=null
    if(stable(JSON.parse(binding.canonical_request))!==stable({claim,options})||data.evidence_scope!==options.decision_evidence_scope)return false
    const audit=data.decision_audit,trace=audit?.decision_trace,rows=data.ml_evaluations
    if(!verifyDecisionTrace(audit)||!rows||Object.keys(rows).length!==models.length||trace.policy.model_scores.length!==models.length)return false
    const names=new Set<string>()
    for(const row of trace.policy.model_scores){
      const measured=rows[row.model]
      if(!models.includes(row.model)||names.has(row.model)||!probability(measured?.probability)||measured.probability!==row.score
        ||![0,1].includes(measured.prediction)||measured.verdict!==(measured.prediction===1?'Fraud':'Legitimate')
        ||(measured.probability!==.5&&measured.prediction!==(measured.probability>.5?1:0)))return false
      names.add(row.model)
    }
    const expected={amount_model_units:claim.ClaimAmount,income_model_units:claim.PatientIncome,age:claim.PatientAge,type:claim.ClaimType,historical_cluster:claim.Cluster}
    if(stable(trace.policy.input)!==stable(expected)||!probability(audit.confidence_score))return false
    if(!probability(data.xai_explanation?.score)||Math.abs(data.xai_explanation.score-rows.RandomForest.probability)>.00005001)return false
    if(options.decision_evidence_scope==='investigation'){
      const suite=data.method_evidence?.dl_evaluations,measured=suite?.models
      if(!measured||typeof measured!=='object'||Array.isArray(measured))return false
      const dlNames=['MLP','ResidualMLP','CNN1D','TabTransformer','Autoencoder']
      if(Object.entries(measured).some(([name,row]:[string,any])=>!dlNames.includes(name)||!probability(row?.probability)))return false
      const supervised=Object.entries(measured).filter(([name])=>name!=='Autoencoder').map(([,row]:[string,any])=>row.probability)
      if(supervised.length){
        const mean=supervised.reduce((sum,value)=>sum+value,0)/supervised.length*100
        if(typeof suite.mean_dl_risk_pct!=='number'||!Number.isFinite(suite.mean_dl_risk_pct)||Math.abs(mean-suite.mean_dl_risk_pct)>.0550001)return false
      }else if(suite.mean_dl_risk_pct!==null)return false
      if(data.additional_evidence?.supervised_dl_risk_pct!==suite.mean_dl_risk_pct)return false
    }
    if(!['local_policy','live_decisions','cached_decisions'].includes(trace.source)||Boolean(trace.typed_signal)!==(trace.source!=='local_policy'))return false
    if(trace.typed_signal){
      if(options.decision_provider==='heuristic'||trace.typed_signal.focus!==options.decision_focus)return false
      const attempt=audit.provider_attempts?.at(-1)
      if(!attempt||!['valid','cached'].includes(attempt.status)||attempt.actual_model!==audit.model_used||!attempt.requested_model?.endsWith(':free')
        ||(attempt.reported_cost!==undefined&&attempt.reported_cost!==null&&attempt.reported_cost!==0))return false
      if(options.decision_model_id&&options.decision_allow_backup!==true&&attempt.requested_model!==options.decision_model_id)return false
      if(audit.confidence_score!==trace.typed_signal.value)return false
    }else if(audit.confidence_kind!=='policy_support_not_calibrated'||Math.abs(audit.confidence_score-Math.round(Math.min(trace.policy.flag_count,6)/6*1000)/1000)>1e-12)return false
    return true
  }catch{return false}
}
