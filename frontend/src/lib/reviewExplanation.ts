import { verifyEvidenceProof } from './evidence'

export const intakeFields = ['ClaimAmount','PatientIncome','PatientAge','PatientGender','PatientMaritalStatus',
  'PatientEmploymentStatus','ProviderSpecialty','ClaimType','ClaimSubmissionMethod','ClaimDate'] as const

export function explanationClaim(input: Record<string, unknown>): Record<string, unknown> {
  if (!input || intakeFields.some(key => input[key] === undefined)) throw new Error('All ten intake fields are required for model explanations.')
  return Object.fromEntries(intakeFields.map(key => [key,input[key]]))
}

function stable(value: any): string {
  if (value === null || typeof value !== 'object') return JSON.stringify(value)
  if (Array.isArray(value)) return '[' + value.map(stable).join(',') + ']'
  return '{' + Object.keys(value).sort().map(key => JSON.stringify(key)+':'+stable(value[key])).join(',') + '}'
}

function arithmeticEqual(left:any,right:any):boolean {
  if(typeof left==='number'&&typeof right==='number')return Number.isFinite(left)&&Number.isFinite(right)&&Math.abs(left-right)<=1e-12
  if(stable(left)===stable(right))return true
  if(!left||!right||typeof left!=='object'||typeof right!=='object')return false
  const keys=Object.keys(left)
  return keys.length===Object.keys(right).length&&keys.every(key=>Object.hasOwn(right,key)&&arithmeticEqual(left[key],right[key]))
}

async function sha(value: string) {
  const digest = await crypto.subtle.digest('SHA-256',new TextEncoder().encode(value))
  return [...new Uint8Array(digest)].map(byte=>byte.toString(16).padStart(2,'0')).join('')
}

export async function verifyBoundExplanation(data: any, input: Record<string, unknown>, rate: number): Promise<boolean> {
  try {
    if (!(rate > 0) || !Number.isFinite(rate) || data?.presentation?.inr_per_model_unit !== rate || !await verifyEvidenceProof(data)) return false
    const canonical = data?.request_binding?.canonical_claim
    if (typeof canonical !== 'string' || canonical.length > 10000) return false
    const expected = explanationClaim(input)
    expected.ClaimAmount = Number(expected.ClaimAmount) / rate
    expected.PatientIncome = Number(expected.PatientIncome) / rate
    const digest = await sha(canonical)
    return digest === data.request_binding.claim_sha256 && digest === data.evidence.claim_sha256
      && stable(JSON.parse(canonical)) === stable(expected)
  } catch { return false }
}

/** Reproduce the reported study policy, without pretending it explains a remote model's internals. */
export function verifyDecisionTrace(audit: any): boolean {
  try {
    const trace=audit.decision_trace, policy=trace.policy, rows=policy.conditions
    if (trace.schema_version!=='decision-trace-v1' || trace.requires_human_review!==true || trace.final_verdict!==audit.verdict || trace.source!==audit.decision_source) return false
    if (!Array.isArray(rows) || rows.length!==6 || new Set(rows.map((r:any)=>r.id)).size!==6) return false
    if (stable(policy)!==stable(audit.policy_trace)) return false
    const scores=policy.model_scores.map((r:any)=>r.score)
    if (scores.some((v:any)=>typeof v!=='number'||!Number.isFinite(v)||v<0||v>1) || scores.length!==policy.valid_model_count) return false
    const mean=scores.length?scores.reduce((a:number,b:number)=>a+b,0)/scores.length:0
    if (Math.abs(mean-policy.mean_score)>1e-12 || Math.abs(mean-audit.consensus_ml_risk)>.00005001) return false
    const expected: Record<string,(r:any)=>boolean>={
      MEAN_SCORE:r=>r.observed>=.70,
      HISTORICAL_CLUSTER:r=>r.observed===1,
      AMOUNT_MODEL_UNITS:r=>r.observed>15000,
      AMOUNT_INCOME_RATIO:r=>r.observed!==null&&r.observed>.40,
      EMERGENCY_AMOUNT:r=>r.observed.type==='Emergency'&&r.observed.amount_model_units<200,
      AGE_ROUTINE_AMOUNT:r=>r.observed.age>80&&r.observed.type==='Routine'&&r.observed.amount_model_units>8000,
    }
    const input=policy.input
    if ([input.amount_model_units,input.income_model_units,input.age,input.historical_cluster].some(v=>typeof v!=='number'||!Number.isFinite(v)))return false
    const observations: Record<string,unknown>={MEAN_SCORE:mean,HISTORICAL_CLUSTER:input.historical_cluster,
      AMOUNT_MODEL_UNITS:input.amount_model_units,AMOUNT_INCOME_RATIO:input.income_model_units>0?input.amount_model_units/input.income_model_units:null,
      EMERGENCY_AMOUNT:{type:input.type,amount_model_units:input.amount_model_units},
      AGE_ROUTINE_AMOUNT:{age:input.age,type:input.type,amount_model_units:input.amount_model_units}}
    const thresholds: Record<string,unknown>={MEAN_SCORE:.7,HISTORICAL_CLUSTER:1,AMOUNT_MODEL_UNITS:15000,
      AMOUNT_INCOME_RATIO:.4,EMERGENCY_AMOUNT:200,AGE_ROUTINE_AMOUNT:8000}
    const operators: Record<string,string>={MEAN_SCORE:'>=',HISTORICAL_CLUSTER:'==',AMOUNT_MODEL_UNITS:'>',AMOUNT_INCOME_RATIO:'>',
      EMERGENCY_AMOUNT:'type == Emergency AND amount <',AGE_ROUTINE_AMOUNT:'age > 80 AND type == Routine AND amount >'}
    if(rows.some((r:any)=>!arithmeticEqual(r.observed,observations[r.id])||r.threshold!==thresholds[r.id]||r.operator!==operators[r.id]))return false
    if (rows.some((r:any)=>!expected[r.id]||typeof r.triggered!=='boolean'||expected[r.id](r)!==r.triggered)) return false
    const count=rows.filter((r:any)=>r.triggered).length+(scores.length?0:1)
    if (count!==policy.flag_count || audit.flagged_indicators.length!==count || policy.missing_model_evidence!==(scores.length===0)) return false
    const local=!scores.length?'FLAGGED_FOR_INVESTIGATION':policy.mean_score>=.8||count>=3?'ESCALATED_TO_SIU':policy.mean_score>=.45||count?'FLAGGED_FOR_INVESTIGATION':'APPROVED'
    if (local!==trace.local_verdict) return false
    const flags=rows.filter((r:any)=>r.triggered).map((r:any)=>r.explanation)
    if(!scores.length)flags.push('No valid measured model predictions supplied')
    if(stable(flags)!==stable(audit.flagged_indicators))return false
    const signal=trace.typed_signal
    if (signal && (typeof signal.value!=='number'||!Number.isFinite(signal.value)||signal.value<0||signal.value>1||signal.review_cutoff!==.8
      || !['screening','disagreement','missing_evidence'].includes(signal.focus)||signal.value!==audit.decision_probability
      || signal.actual_model!==audit.model_used||signal.can_add_referral!==(signal.focus==='screening'))) return false
    const final=signal&&signal.focus==='screening'&&signal.value>=.8&&local==='APPROVED'?'FLAGGED_FOR_INVESTIGATION':local
    return final===trace.final_verdict && (!signal || signal.changed_route===(final!==local))
  } catch { return false }
}
