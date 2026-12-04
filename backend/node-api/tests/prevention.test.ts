import { test } from 'node:test'
import assert from 'node:assert/strict'
import { preventionPresentation } from '../src/routes/prevention.js'

test('operational presentation preserves source evidence and flags extrapolated model context',()=>{
  const data={context:{model_claim:{ClaimAmount:10000,PatientIncome:65000,PatientAge:45,ClaimDate:'2024-03-15'},operational_claim:{amount_inr:'830000.00'}}}
  const before=JSON.stringify(data);const view=preventionPresentation(data)
  assert.equal(JSON.stringify(data),before);assert.equal(view.amount_currency,'INR')
  const amount=view.input_warnings.find(row=>row.field==='ClaimAmount')
  assert.ok(amount);assert.equal(amount.value_inr,830000)
})
test('operational-only reviews invent no model-range evidence',()=>{
  assert.deepEqual(preventionPresentation({context:{model_claim:null}}).input_warnings,[])
})
test('age/date extrapolation remains visible on operational model investigations',()=>{
  const view=preventionPresentation({context:{model_claim:{ClaimAmount:1000,PatientIncome:65000,PatientAge:100,ClaimDate:'2025-01-01'}}})
  assert.ok(view.input_warnings.some(row=>row.field==='PatientAge'));assert.ok(view.input_warnings.some(row=>row.field==='ClaimDate'))
})
