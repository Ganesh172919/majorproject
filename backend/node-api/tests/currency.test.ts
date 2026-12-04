import test from 'node:test'
import assert from 'node:assert/strict'
import { readdir, readFile } from 'node:fs/promises'
import { inrToUnits, unitsToInr, inputWarnings, requestToUnits, responseToInr, responseMoneyPaths, stripModelMetadata, trainingRanges, type MoneyResponseKind } from '../src/shared/currency.js'

test('INR round trips preserve paise and requests never round model units', () => {
  for (const rate of [.5, 21, 83, 100.25]) for (let i = 0; i < 1000; i++) {
    const amount = (i * 19373 % 100000000) / 100
    assert.ok(Math.abs(unitsToInr(inrToUnits(amount, rate), rate) - amount) < .01)
  }
  assert.ok(Math.abs(inrToUnits(8309.96) - 100.12) < 1e-12)
  assert.equal(unitsToInr(9997.2), 829767.6)
  for (const invalid of [NaN, Infinity, -Infinity, null, '8300']) assert.throws(() => inrToUnits(invalid as number))
  for (const invalid of [0, -1, NaN, Infinity]) assert.throws(() => inrToUnits(100, invalid))
})

test('explicit request fields, batch and chat context convert without mutating metadata', () => {
  const input = { ClaimAmount: 83000, PatientIncome: 8300000, ClaimStatus: 'Approved', india_metadata: { pin_code: '580001', amount: 500 },
    claims: [{ claim_amount: 16600, patient_income: 1660000, fraud_score: .2 }], claim_data: { ClaimAmount: 24900 }, inr_per_model_unit: 1 }
  const converted = requestToUnits(input)
  assert.equal(converted.ClaimAmount, 1000); assert.equal(converted.PatientIncome, 100000)
  assert.equal(converted.claims[0].claim_amount, 200); assert.equal(converted.claim_data.ClaimAmount, 300)
  assert.equal(converted.claims[0].fraud_score, .2); assert.deepEqual(converted.india_metadata, input.india_metadata)
  assert.equal(converted.inr_per_model_unit, undefined); assert.equal(input.ClaimAmount, 83000)
  const clean = stripModelMetadata(converted)
  assert.equal(clean.india_metadata, undefined); assert.equal(clean.ClaimStatus, undefined)
  for (const name of ['ClaimID', 'PatientID', 'ProviderID', 'abha_number', 'aadhaar_number', 'policy_number', 'pin_code']) assert.equal(stripModelMetadata({ [name]: 'fixture' })[name], undefined)
})

function valuesAt(value: any, path: string[]): unknown[] {
  if (!path.length) return [value]
  if (!value || typeof value !== 'object') return []
  const [part, ...rest] = path
  return (part === '*' ? Object.values(value) : Object.hasOwn(value, part) ? [value[part]] : []).flatMap(item => valuesAt(item, rest))
}
test('recorded response shapes map every declared money path while preserving scores and timing', async () => {
  const folder = new URL('../test/fixtures/', import.meta.url)
  const names = await readdir(folder)
  const kindFor = (name: string): MoneyResponseKind => name.startsWith('investigation') ? 'investigation' : name.startsWith('chain') ? 'chain' : /^(ml|dl)/.test(name) ? 'prediction' : name as MoneyResponseKind
  const seen = new Set<string>()
  for (const filename of names.filter(name => name.endsWith('.json'))) {
    const fixture = JSON.parse(await readFile(new URL(filename, folder), 'utf8'))
    const kind = kindFor(filename.replace(/\.json$/, ''))
    assert.ok(Object.hasOwn(responseMoneyPaths, kind), filename)
    const before = structuredClone(fixture.response)
    const after: any = responseToInr(fixture.response, kind)
    assert.deepEqual(fixture.response, before, 'Original response mutated')
    for (const path of responseMoneyPaths[kind]) {
      const old = valuesAt(before, path.split('.')), mapped = valuesAt(after, path.split('.'))
      assert.deepEqual(mapped, old.map(value => typeof value === 'number' ? unitsToInr(value) : value), `${filename}: ${path}`)
      if (old.length) seen.add(`${kind}:${path}`)
    }
    const tag = Array.isArray(after) ? after[0] : after
    assert.equal(tag.amount_currency, 'INR')
    for (const path of ['fraud_score', 'total_latency_ms', 'summary.total_claims', 'telemetry.total_latency_ms']) assert.deepEqual(valuesAt(after, path.split('.')), valuesAt(before, path.split('.')))
  }
  assert.ok(seen.has('investigation:investigation.counterfactual.peer_median_amount'))
  assert.ok(seen.has('history:claims.*.claim_amount'))
  const xai = { claim: { ClaimAmount: 100 }, feature_importance: { ClaimAmount: .25 }, ml_evaluations: { rf: { threshold: .5 } } }
  const mapped = responseToInr(xai, 'investigation')
  assert.equal(mapped.claim.ClaimAmount, 8300); assert.equal(mapped.feature_importance.ClaimAmount, .25); assert.equal(mapped.ml_evaluations.rf.threshold, .5)
})

test('upstream INR variants do not convert twice; raw rule units gain explicit INR params', () => {
  const input = { total_billed: 8300, amount_currency: 'INR', inr_per_model_unit: 83 }
  assert.equal(responseToInr(input, 'bill').total_billed, 8300)
  assert.throws(() => responseToInr({ ...input, inr_per_model_unit: 84 }, 'bill'), /rate/)
  const result = responseToInr({ findings: [{ rule: 'FIXTURE_RULE', params: { amount_units: 100, threshold_units: 200, ratio_pct: 12.5 } }] }, 'chain')
  assert.deepEqual(result.findings[0].params, { amount_units: 100, threshold_units: 200, amount_inr: 8300, threshold_inr: 16600, ratio_pct: 12.5 })
})

test('range warnings describe the converted values without clamping or changing predictions', () => {
  const input = { ClaimAmount: 830, PatientIncome: 830000, PatientAge: 100, ClaimDate: '2026-01-01' }
  assert.deepEqual(inputWarnings(input).map(row => row.field), ['ClaimAmount', 'PatientIncome', 'PatientAge', 'ClaimDate'])
  assert.equal(inputWarnings(input)[0].min_inr, 8309.96)
  assert.equal(input.ClaimAmount, 830)
  assert.deepEqual(inputWarnings({ ClaimAmount: 8309.96, PatientIncome: 1660570.21, PatientAge: 99, ClaimDate: '2024-07-08' }), [])
  assert.equal(trainingRanges().ClaimDate.max, '2024-07-08')
})
