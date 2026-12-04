import { formatFixed } from './format'

export type Paradigm = 'ML' | 'DL' | 'AGENT' | 'DECISION' | 'SYS'
export type LogStage = { agent: string; status: string; latency_ms?: number }
export type InferenceSummary = { paradigm: Paradigm; summary?: string; stages?: LogStage[] }

const routes = ['/api/ml/predict', '/api/dl/predict', '/api/ml/compare', '/api/dl/compare',
  '/agentic/predict', '/api/agentic/investigate', '/api/batch/evaluate', '/api/chat', '/api/decision/custom']

export const isInferenceRoute = (path: string) => routes.includes(path)
export function detectParadigm(path: string): Paradigm {
  if (path === '/api/ml/predict' || path === '/api/ml/compare') return 'ML'
  if (path === '/api/dl/predict' || path === '/api/dl/compare') return 'DL'
  if (['/agentic/predict', '/api/agentic/investigate', '/api/batch/evaluate'].includes(path)) return 'AGENT'
  return path === '/api/decision/custom' ? 'DECISION' : 'SYS'
}

const record = (value: unknown): Record<string, unknown> =>
  value !== null && typeof value === 'object' && !Array.isArray(value) ? value as Record<string, unknown> : {}
const text = (value: unknown, fallback = 'unavailable') => typeof value === 'string' ? value.slice(0, 240) : fallback
const finite = (value: unknown): value is number => typeof value === 'number' && Number.isFinite(value)
function prediction(value: unknown, paradigm: Paradigm): InferenceSummary | undefined {
  const data = record(value)
  if (!finite(data.fraud_score) || typeof data.model_name !== 'string' || typeof data.prediction !== 'string') return
  const features = finite(data.feature_count) ? ` · ${data.feature_count} features` : ''
  const timing = finite(data.latency_ms) ? ` · model ${formatFixed(data.latency_ms, 3)} ms` : ''
  return { paradigm, summary: `${text(data.model_name)} → ${text(data.prediction)} · score ${formatFixed(data.fraud_score, 4)}${features}${timing}${data.score_is_calibrated ? '' : ' · uncalibrated'}` }
}
function stages(value: unknown): LogStage[] {
  if (!Array.isArray(value)) return []
  return value.slice(0, 20).map(item => {
    const stage = record(item)
    return { agent: text(stage.agent ?? stage.stage), status: text(stage.status),
      ...(finite(stage.latency_ms) ? { latency_ms: stage.latency_ms } : {}) }
  })
}

/** Select measured outputs only: never retain request bodies, identities or cookies. */
export function summariseInference(path: string, value: unknown): InferenceSummary[] {
  const data = record(value), paradigm = detectParadigm(path)
  if (path === '/api/ml/compare' || path === '/api/dl/compare') {
    const results = Array.isArray(data.results) ? data.results : []
    const summaries = results.map(row => prediction(row, paradigm)).filter((row): row is InferenceSummary => Boolean(row))
    if (summaries.length !== results.length || !summaries.length) {
      summaries.push({ paradigm, summary: typeof data.detail === 'string' ? text(data.detail) : 'Comparison returned missing or invalid model results.' })
    }
    return summaries
  }
  if (path === '/agentic/predict' && Array.isArray(data.audit_trail)) {
    return [{ ...prediction(data, 'AGENT'), paradigm: 'AGENT', stages: stages(data.audit_trail) }]
  }
  if (path === '/api/agentic/investigate' && data.investigation) {
    const investigation = record(data.investigation)
    return [{ paradigm, summary: `Agent K → ${text(investigation.agentic_verdict)}${finite(investigation.agentic_risk_pct) ? ` · study risk ${formatFixed(investigation.agentic_risk_pct, 1)}%` : ''} · human review required` }]
  }
  if (path === '/api/batch/evaluate' && data.summary) {
    const summary = record(data.summary)
    return [{ paradigm, summary: `${finite(summary.total_claims) ? summary.total_claims : 'Unknown number of'} claims evaluated · study portfolio triage · human review required` }]
  }
  if (path === '/api/chat') {
    return [{ paradigm, summary: `${Object.keys(record(data.responses)).length} answer card(s) · source ${text(data.source, 'n/a')}` }]
  }
  if (path === '/api/decision/custom' && data.decision_audit) {
    const decision = record(data.decision_audit)
    const source = decision.decision_source === 'live_decisions' ? 'Live decision model' : decision.requested_provider === 'heuristic' ? 'Local rules' : 'Local fallback'
    return [{ paradigm, summary: `${source} · ${text(decision.verdict).replaceAll('_', ' ')}${source === 'Local fallback' && typeof decision.provider_fallback_reason === 'string' ? ' · ' + text(decision.provider_fallback_reason) : ''}`,
      stages: stages(record(data.telemetry).stages) }]
  }
  return [prediction(data, paradigm) ?? { paradigm, ...(typeof data.detail === 'string' ? { summary: text(data.detail) } : {}) }]
}
