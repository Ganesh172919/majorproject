/** INR is an API presentation mapping. The workbook's currency is unverified. */
export const inrPerModelUnit = Number(process.env.INR_PER_MODEL_UNIT ?? 83)
if (!Number.isFinite(inrPerModelUnit) || inrPerModelUnit <= 0) throw new Error('INR_PER_MODEL_UNIT must be finite and greater than zero')
// Owner removed additional-language work on 2 December 2026.
export const supportedLocales = ['en-IN'] as const
export const unitRanges = { ClaimAmount: { min: 100.12, max: 9997.20 }, PatientIncome: { min: 20006.87, max: 149957.52 } }

export class MoneyInputError extends TypeError {
  readonly status = 422
  readonly error_code = 'INVALID_MONEY_VALUE'
}
function finite(value: unknown): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) throw new MoneyInputError('Money must be a finite JSON number')
  return value
}
export function inrToUnits(value: number, rate = inrPerModelUnit) {
  if (!Number.isFinite(rate) || rate <= 0) throw new RangeError('Conversion rate must be finite and positive')
  return finite(finite(value) / rate)
}
export function unitsToInr(value: number, rate = inrPerModelUnit) {
  if (!Number.isFinite(rate) || rate <= 0) throw new RangeError('Conversion rate must be finite and positive')
  const mapped = finite(finite(value) * rate)
  return finite(Math.round((mapped + Math.sign(mapped) * Number.EPSILON) * 100) / 100)
}
export const formatModelMoney = (value: number) => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 }).format(unitsToInr(value))

export const requestMoneyFields = ['ClaimAmount', 'PatientIncome', 'claim_amount', 'patient_income'] as const
const presentationFields = ['amount_currency', 'inr_per_model_unit', 'input_warnings']
export const excludedMetadata = [
  'ClaimID', 'PatientID', 'ProviderID', 'ClaimStatus', 'ClaimLegitimacy', 'DiagnosisCode', 'ProcedureCode', 'ProviderLocation',
  'india_metadata', 'claim_mode', 'policy_type', 'tpa_name', 'hospital_network_status', 'state', 'state_code', 'pin_code',
  'abha_number', 'aadhaar_number', 'policy_number', 'tpa_claim_number', 'hospital_rohini_id',
]
function copy<T>(value: T): T { return structuredClone(value) }
export function stripModelMetadata<T extends Record<string, unknown>>(input: T): Record<string, unknown> {
  return Object.fromEntries(Object.entries(input).filter(([key]) => !excludedMetadata.includes(key) && !presentationFields.includes(key)))
}
export function requestToUnits(input: Record<string, any>): Record<string, any> {
  const result = Object.fromEntries(Object.entries(copy(input)).filter(([key]) => !presentationFields.includes(key)))
  for (const field of requestMoneyFields) if (Object.hasOwn(result, field)) result[field] = inrToUnits(result[field])
  if (Array.isArray(result.claims)) result.claims = result.claims.map((claim: Record<string, any>) => requestToUnits(claim))
  if (result.claim_data && typeof result.claim_data === 'object' && !Array.isArray(result.claim_data)) result.claim_data = requestToUnits(result.claim_data)
  return result
}

const auditMoney = ['similar_claims.neighbors.*.claim_amount', 'similar_claims.neighbors.*.patient_income',
  'counterfactual.peer_median_amount', 'counterfactual.submitted_amount']
const prefix = (base: string, paths: string[]) => paths.map(path => `${base}.${path}`)
/** Paths are explicit: an XAI coefficient named ClaimAmount is not an amount. */
export const responseMoneyPaths = {
  prediction: [],
  chain: [],
  investigation: ['claim.ClaimAmount', 'claim.PatientIncome', ...prefix('investigation', auditMoney)],
  decision: [],
  portfolio: ['*.ClaimAmount', '*.PatientIncome'],
  batch: ['adjudicated_claims.*.ClaimAmount', 'adjudicated_claims.*.PatientIncome', 'summary.flagged_fraud_exposure', 'summary.total_billed_volume'],
  catalog: ['*.claim_amount', '*.patient_income'],
  bill: ['line_items.*.unit_price', 'line_items.*.total', 'total_billed'],
  bill_verify: ['extracted_fields.annual_income', 'extracted_fields.total_billed'],
  history: ['claims.*.claim_amount', 'claims.*.patient_income', 'node_evaluations.*.claim_amount',
    ...prefix('claims.*.agentic_audit', auditMoney), ...prefix('chat_answers.*.responses.approach3.audit', auditMoney)],
  chat: ['explanation_claim.ClaimAmount', 'explanation_claim.PatientIncome', ...prefix('responses.approach3.audit', auditMoney)],
  save_preview: ['saved.claim_amount'],
} satisfies Record<string, string[]>
export type MoneyResponseKind = keyof typeof responseMoneyPaths

function mapPath(value: any, parts: string[]) {
  const [part, ...rest] = parts
  if (value === null || typeof value !== 'object') return
  const keys = part === '*' ? Object.keys(value) : Object.hasOwn(value, part) ? [part] : []
  for (const key of keys) {
    if (rest.length) mapPath(value[key], rest)
    else if (typeof value[key] === 'number' && Number.isFinite(value[key])) value[key] = unitsToInr(value[key])
  }
}
const ruleUnitFields = ['amount_units', 'income_units', 'threshold_units', 'income_threshold_units', 'lower_threshold_units', 'upper_threshold_units']
function ruleMoney(value: any) {
  if (!value || typeof value !== 'object') return
  if ((typeof value.rule === 'string' || typeof value.rule_id === 'string') && value.params && typeof value.params === 'object') {
    for (const key of ruleUnitFields) if (typeof value.params[key] === 'number' && Number.isFinite(value.params[key])) {
      value.params[key.replace(/_units$/, '_inr')] = unitsToInr(value.params[key])
    }
  }
  for (const item of Object.values(value)) ruleMoney(item)
}
export function responseToInr<T>(input: T, kind: MoneyResponseKind): T {
  const result: any = copy(input)
  if (!result || typeof result !== 'object') return result
  for (const row of Array.isArray(result) ? result : [result]) {
    if (row?.amount_currency === 'INR' && row.inr_per_model_unit !== undefined && row.inr_per_model_unit !== inrPerModelUnit) throw new Error('Upstream INR conversion rate differs from gateway configuration')
  }
  // Explicitly tagged upstream INR variants must never be converted twice.
  if (!Array.isArray(result) && result.amount_currency !== 'INR') {
    for (const path of responseMoneyPaths[kind]) mapPath(result, path.split('.'))
  } else if (Array.isArray(result)) {
    for (let i = 0; i < result.length; i++) {
      if (result[i]?.amount_currency === 'INR') continue
      for (const path of responseMoneyPaths[kind]) if (path.startsWith('*.')) mapPath(result[i], path.slice(2).split('.'))
    }
  }
  ruleMoney(result)
  const tag = (row: any) => row && typeof row === 'object' ? { ...row, amount_currency: 'INR', inr_per_model_unit: inrPerModelUnit } : row
  return (Array.isArray(result) ? result.map(tag) : tag(result)) as T
}
export function trainingRanges() {
  return { ...Object.fromEntries(Object.entries(unitRanges).map(([field, range]) => [field, { min_inr: unitsToInr(range.min), max_inr: unitsToInr(range.max) }])),
    ClaimDate: { min: '2022-07-09', max: '2024-07-08' }, PatientAge: { min: 0, max: 99 } }
}
export function inputWarnings(input: Record<string, any>) {
  const warnings: Array<Record<string, unknown>> = []
  for (const [field, range] of Object.entries(unitRanges)) {
    const value = input[field] ?? input[field === 'ClaimAmount' ? 'claim_amount' : 'patient_income']
    if (typeof value === 'number' && Number.isFinite(value)) {
      const units = inrToUnits(value)
      if (units < range.min - 1e-9 || units > range.max + 1e-9) warnings.push({ field, code: 'OUTSIDE_TRAINING_RANGE', value_inr: value, min_inr: unitsToInr(range.min), max_inr: unitsToInr(range.max) })
    }
  }
  const age = input.PatientAge ?? input.patient_age
  if (typeof age === 'number' && Number.isFinite(age) && (age < 0 || age > 99)) warnings.push({ field: 'PatientAge', code: 'OUTSIDE_TRAINING_RANGE', value: age, min: 0, max: 99 })
  const date = input.ClaimDate
  if (typeof date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(date) && (date < '2022-07-09' || date > '2024-07-08')) warnings.push({ field: 'ClaimDate', code: 'OUTSIDE_TRAINING_RANGE', value: date, min: '2022-07-09', max: '2024-07-08' })
  return warnings
}
