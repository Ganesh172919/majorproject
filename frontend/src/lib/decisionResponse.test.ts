import {describe,it,expect} from 'vitest'
import {verifyDecisionResponse} from './decisionResponse'
const input={ClaimAmount:31540,PatientIncome:6225000,PatientAge:32,PatientGender:'F',PatientMaritalStatus:'Married',
  PatientEmploymentStatus:'Employed',ProviderSpecialty:'General Practice',ClaimType:'Routine',ClaimSubmissionMethod:'Online',ClaimDate:'2024-03-15',Cluster:0,decision_provider:'heuristic'}
const names=['LogisticRegression','RandomForest','XGBoost','SVM','GradientBoosting','DenseMLP']
async function fixture(){
  const expected={amount_model_units:380,income_model_units:75000,age:32,type:'Routine',historical_cluster:0}
  const observations:any={MEAN_SCORE:.09999999999999999,HISTORICAL_CLUSTER:0,AMOUNT_MODEL_UNITS:380,AMOUNT_INCOME_RATIO:380/75000,
    EMERGENCY_AMOUNT:{type:'Routine',amount_model_units:380},AGE_ROUTINE_AMOUNT:{age:32,type:'Routine',amount_model_units:380}}
  const thresholds:any={MEAN_SCORE:.7,HISTORICAL_CLUSTER:1,AMOUNT_MODEL_UNITS:15000,AMOUNT_INCOME_RATIO:.4,EMERGENCY_AMOUNT:200,AGE_ROUTINE_AMOUNT:8000}
  const operators:any={MEAN_SCORE:'>=',HISTORICAL_CLUSTER:'==',AMOUNT_MODEL_UNITS:'>',AMOUNT_INCOME_RATIO:'>',EMERGENCY_AMOUNT:'type == Emergency AND amount <',AGE_ROUTINE_AMOUNT:'age > 80 AND type == Routine AND amount >'}
  const policy={input:expected,conditions:Object.keys(observations).map(id=>({id,observed:observations[id],threshold:thresholds[id],operator:operators[id],triggered:false,explanation:id})),
    model_scores:names.map(model=>({model,score:.1})),valid_model_count:6,mean_score:.09999999999999999,flag_count:0,missing_model_evidence:false}
  const audit={verdict:'APPROVED',decision_source:'local_policy',policy_trace:policy,consensus_ml_risk:.1,flagged_indicators:[],confidence_score:0,confidence_kind:'policy_support_not_calibrated',
    decision_trace:{schema_version:'decision-trace-v1',requires_human_review:true,local_verdict:'APPROVED',final_verdict:'APPROVED',source:'local_policy',policy,typed_signal:null}}
  const {decision_provider,...claim}=input
  const canonical_request=JSON.stringify({claim:{...claim,ClaimAmount:380,PatientIncome:75000},options:{decision_provider,decision_model_id:null,decision_focus:'screening',decision_evidence_scope:'quick',decision_allow_backup:false,agent_reasoning:'local',claim_id:null}})
  const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical_request))
  return {success:true,amount_currency:'INR',inr_per_model_unit:83,evidence_scope:'quick',decision_audit:audit,
    ml_evaluations:Object.fromEntries(names.map(name=>[name,{probability:.1,prediction:0,verdict:'Legitimate'}])),xai_explanation:{score:.1},
    request_binding:{schema_version:'decision-request-v1',canonical_request,sha256:[...new Uint8Array(bytes)].map(b=>b.toString(16).padStart(2,'0')).join('')}}
}
describe('complete decision response validation',()=>{
  it('accepts exact request-bound reproducible local evidence',async()=>expect(await verifyDecisionResponse(await fixture(),input,83)).toBe(true))
  it('respects four-decimal score rounding at the displayed classification threshold',async()=>{
    for(const prediction of [0,1]){
      const data:any=await fixture(),policy=data.decision_audit.policy_trace
      data.ml_evaluations.SVM={probability:.5,prediction,verdict:prediction?'Fraud':'Legitimate'}
      policy.model_scores.find((row:any)=>row.model==='SVM').score=.5
      policy.mean_score=policy.model_scores.reduce((sum:number,row:any)=>sum+row.score,0)/6
      policy.conditions.find((row:any)=>row.id==='MEAN_SCORE').observed=policy.mean_score
      data.decision_audit.consensus_ml_risk=Number(policy.mean_score.toFixed(4))
      expect(await verifyDecisionResponse(data,input,83)).toBe(true)
    }
  })
  it('rejects another claim or decision configuration even when its packet is coherent',async()=>{
    const data=await fixture()
    for(const change of [{ClaimAmount:31541},{PatientIncome:6225001},{PatientAge:33},{PatientGender:'M'},{ClaimDate:'2024-03-16'},
      {PatientMaritalStatus:'Single'},{PatientEmploymentStatus:'Student'},{ProviderSpecialty:'Cardiology'},{ClaimType:'Inpatient'},{ClaimSubmissionMethod:'Paper'},
      {Cluster:1},{decision_provider:'openrouter'},{decision_focus:'disagreement'},{decision_evidence_scope:'investigation'}])
      expect(await verifyDecisionResponse(data,{...input,...change},83)).toBe(false)
  })
  it('rejects incomplete rosters, substituted scores and inconsistent forest sensitivity',async()=>{
    for(const mutate of [(d:any)=>delete d.ml_evaluations.SVM,(d:any)=>d.ml_evaluations.SVM.probability=.9,
      (d:any)=>d.decision_audit.policy_trace.model_scores[0].model='SVM',(d:any)=>d.xai_explanation.score=.2,
      (d:any)=>d.ml_evaluations.SVM.prediction=1]){
      const data=await fixture();mutate(data);expect(await verifyDecisionResponse(data,input,83)).toBe(false)
    }
  })
  it('rejects altered policy arithmetic or claimed remote provenance without a typed response',async()=>{
    for(const mutate of [(d:any)=>d.decision_audit.policy_trace.mean_score=.9,
      (d:any)=>{d.decision_audit.decision_source='live_decisions';d.decision_audit.decision_trace.source='live_decisions'},
      (d:any)=>d.decision_audit.confidence_score=.5]){
      const data=await fixture();mutate(data);expect(await verifyDecisionResponse(data,input,83)).toBe(false)
    }
  })
  it('rejects missing, malformed or modified request bindings and unit mappings',async()=>{
    for(const mutate of [(d:any)=>delete d.request_binding,(d:any)=>d.request_binding.canonical_request='{}',
      (d:any)=>d.request_binding.sha256='0'.repeat(64),(d:any)=>d.inr_per_model_unit=84]){
      const data=await fixture();mutate(data);expect(await verifyDecisionResponse(data,input,83)).toBe(false)
    }
  })
  it('fails closed on malformed data or missing explicit inputs',async()=>{
    for(const data of [null,{},[],{success:true}])expect(await verifyDecisionResponse(data,input,83)).toBe(false)
    for(const field of ['PatientAge','Cluster']){const partial:Record<string,unknown>={...input};delete partial[field]
      expect(await verifyDecisionResponse(await fixture(),partial,83)).toBe(false)}
  })
  it('checks expanded supervised DL means while excluding the anomaly score',async()=>{
    const data:any=await fixture(),body=JSON.parse(data.request_binding.canonical_request)
    body.options.decision_evidence_scope='investigation';data.evidence_scope='investigation'
    data.request_binding.canonical_request=JSON.stringify(body)
    const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(data.request_binding.canonical_request))
    data.request_binding.sha256=[...new Uint8Array(digest)].map(b=>b.toString(16).padStart(2,'0')).join('')
    data.method_evidence={dl_evaluations:{models:Object.fromEntries(['MLP','ResidualMLP','CNN1D','TabTransformer','Autoencoder'].map(name=>[name,{probability:name==='Autoencoder'?1:.2}])),mean_dl_risk_pct:20}}
    data.additional_evidence={supervised_dl_risk_pct:20}
    const expanded={...input,decision_evidence_scope:'investigation'}
    expect(await verifyDecisionResponse(data,expanded,83)).toBe(true)
    data.method_evidence.dl_evaluations.mean_dl_risk_pct=36;data.additional_evidence.supervised_dl_risk_pct=36
    expect(await verifyDecisionResponse(data,expanded,83)).toBe(false)
  })
})
