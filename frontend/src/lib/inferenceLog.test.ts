import { describe, expect, it } from 'vitest'
import { detectParadigm, isInferenceRoute, summariseInference } from './inferenceLog'

describe('measured execution-log summaries', () => {
  it('records each ML and DL comparison result with the correct paradigm and measured timing', () => {
    for (const family of ['ml', 'dl']) {
      const route = `/api/${family}/compare`
      expect(isInferenceRoute(route)).toBe(true)
      const rows = summariseInference(route, { results: [
        { model_name: 'A', prediction: 'Fraud', fraud_score: .8, feature_count: 29, latency_ms: 2.5 },
        { model_name: 'B', prediction: 'Legitimate', fraud_score: .2, feature_count: 29, latency_ms: 1.25 },
      ] })
      expect(rows).toHaveLength(2)
      expect(rows.every(row => row.paradigm === family.toUpperCase())).toBe(true)
      expect(rows[0].summary).toContain('A → Fraud')
      expect(rows[0].summary).toContain('model 2.500 ms')
      expect(rows[1].summary).toContain('uncalibrated')
    }
  })
  it('reports malformed comparisons without inventing valid scores or logging raw input', () => {
    const rows = summariseInference('/api/ml/compare', { results: [{ fraud_score: NaN }], claim_data: 'private-input-fixture', cookie: 'secret-fixture' })
    expect(rows).toEqual([{ paradigm: 'ML', summary: 'Comparison returned missing or invalid model results.' }])
    expect(JSON.stringify(rows)).not.toContain('private-input-fixture')
    expect(JSON.stringify(rows)).not.toContain('secret-fixture')
  })
  it('includes Agent K and batch activity while keeping recommendations labelled for human review', () => {
    expect(detectParadigm('/api/agentic/investigate')).toBe('AGENT')
    expect(summariseInference('/api/agentic/investigate', { investigation: { agentic_verdict: 'REVIEW', agentic_risk_pct: 42 } })[0].summary).toContain('42.0%')
    expect(summariseInference('/api/batch/evaluate', { summary: { total_claims: 20 } })[0].summary).toContain('20 claims evaluated')
    expect(summariseInference('/api/batch/evaluate', { summary: { total_claims: 20 } })[0].summary).toContain('human review required')
  })
  it('handles incomplete decision and error responses without throwing', () => {
    expect(summariseInference('/api/decision/custom', { decision_audit: {} })[0].summary).toContain('unavailable')
    expect(summariseInference('/api/dl/compare', { detail: 'Service unavailable' })[0].summary).toBe('Service unavailable')
    expect(isInferenceRoute('/api/auth/login')).toBe(false)
  })
})
