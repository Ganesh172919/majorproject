import assert from 'node:assert/strict'
import test from 'node:test'
import { evaluateClinicalRulesFallback } from '../src/agentic/predict.js'

test('Gateway fallback honors 16 hand-calculated rule boundaries and reports six consumed fields', () => {
  const base = { claim_amount: 1000, patient_income: 100000, patient_age: 18,
    provider_specialty: 'General Practice', claim_type: 'Outpatient', submission_method: 'Online',
    cluster: 0, diagnosis_codes: [], procedure_codes: [] }
  const cases: Array<[Partial<typeof base>, number]> = [
    [{ claim_amount: 12499.99 }, .05], [{ claim_amount: 12500 }, .19],
    [{ claim_amount: 19999.99 }, .19], [{ claim_amount: 20000 }, .33],
    [{ provider_specialty: 'Pediatrics' }, .05], [{ provider_specialty: 'Pediatrics', patient_age: 19 }, .33],
    [{ claim_type: 'Routine', claim_amount: 6499.99 }, .05], [{ claim_type: 'Routine', claim_amount: 6500 }, .33],
    [{ claim_type: 'Emergency', claim_amount: 199.99 }, .19], [{ claim_type: 'Emergency', claim_amount: 200 }, .05],
    [{ patient_income: 53000, claim_amount: 6000 }, .33], [{ patient_income: 53000.01, claim_amount: 6000 }, .05],
    [{ patient_income: 53000, claim_amount: 5999.99 }, .05],
    [{ submission_method: 'Paper', claim_amount: 7999.99 }, .05], [{ submission_method: 'Paper', claim_amount: 8000 }, .19],
    [{ patient_income: 50000, claim_amount: 20000, patient_age: 19, provider_specialty: 'Pediatrics',
      claim_type: 'Routine', submission_method: 'Paper' }, .96],
  ]
  for (const [change, expected] of cases) {
    const result = evaluateClinicalRulesFallback({ ...base, ...change })
    assert.equal(result.fraud_score, expected)
    assert.equal(result.prediction, expected >= .5 ? 'Fraud' : 'Legitimate')
    assert.equal(result.feature_count, 6)
    assert.equal(result.model_name, 'Approach-3-ClinicalRules-Fallback')
  }
})
