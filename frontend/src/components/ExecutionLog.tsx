import { useEffect, useState } from 'react'
import { markSignedOut } from '../lib/auth'

/**
 * Execution-log boxes for the dashboard.
 *
 * Every fetch is timed in the browser. For model routes the JSON response is
 * read from a clone and summarised (model, prediction, score, agent stages,
 * which service answered), so the box shows the real result, not just a status.
 * Request bodies, cookies and credentials are never recorded.
 */
type Stage = { agent: string; status: string; latency_ms?: number }
type Entry = {
  id: number; time: string; method: string; path: string; status: string; ms: number
  summary?: string; stages?: Stage[]; paradigm?: 'ML' | 'DL' | 'AGENT' | 'DECISION' | 'SYS'
}
const entries: Entry[] = []
const fetchOriginal = window.fetch.bind(window)
let sequence = 0
const MODEL_ROUTES = ['/api/ml/predict', '/api/dl/predict', '/agentic/predict', '/api/chat', '/api/decision/custom']

function detectParadigm(path: string): Entry['paradigm'] {
  if (path.includes('/api/ml/predict')) return 'ML'
  if (path.includes('/api/dl/predict')) return 'DL'
  if (path.includes('/agentic/predict')) return 'AGENT'
  if (path.includes('/api/decision/custom')) return 'DECISION'
  return 'SYS'
}

function summarise(path: string, data: any): Pick<Entry, 'summary' | 'stages' | 'paradigm'> {
  const paradigm = detectParadigm(path)
  if (!data || typeof data !== 'object') return { paradigm }
  if (path === '/agentic/predict' && Array.isArray(data.audit_trail)) {
    return {
      paradigm: 'AGENT',
      summary: `${data.prediction} · score ${Number(data.fraud_score).toFixed(3)} · ${data.model_name} · ${data.served_by ?? 'agentic service'}`,
      stages: data.audit_trail.map((s: any) => ({ agent: s.agent, status: s.status, latency_ms: s.latency_ms })),
    }
  }
  if (path === '/api/chat') {
    return { paradigm: 'SYS', summary: `${Object.keys(data.responses ?? {}).length} answer card(s) · source ${data.source ?? 'n/a'}` }
  }
  if (path === '/api/decision/custom' && data.decision_audit) {
    const decision = data.decision_audit
    const source = decision.decision_source === 'live_decisions' ? 'Live decision model' : decision.requested_provider === 'heuristic' ? 'Local rules' : 'Local fallback'
    return {
      paradigm: 'DECISION',
      summary: `${source} · ${decision.verdict.replaceAll('_', ' ')}${decision.provider_fallback_reason && source === 'Local fallback' ? ' · ' + decision.provider_fallback_reason : ''}`,
      stages: (data.telemetry?.stages ?? []).map((stage: {stage: string; status: string; latency_ms: number}) => ({agent: stage.stage, status: stage.status, latency_ms: stage.latency_ms})),
    }
  }
  if (typeof data.fraud_score === 'number') {
    return {
      paradigm,
      summary: `${data.model_name} → ${data.prediction} · score ${data.fraud_score.toFixed(4)} · ${data.feature_count} features${data.score_is_calibrated ? '' : ' · uncalibrated'}`
    }
  }
  if (typeof data.detail === 'string') return { paradigm, summary: data.detail }
  return { paradigm }
}

function publish(entry: Entry) {
  entries.push(entry)
  if (entries.length > 50) entries.shift()
  window.dispatchEvent(new Event('inference-log'))
}

// Guard against double wrapping when Vite hot-reloads this module.
if (!(window.fetch as any).__executionLog) {
  const wrapped = async (input: RequestInfo | URL, init?: RequestInit) => {
    const start = performance.now()
    const url = new URL(typeof input === 'string' ? input : input instanceof URL ? input.href : input.url, location.href)
    const method = init?.method || 'GET'
    const base: Entry = {
      id: ++sequence,
      time: new Date().toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata', hour12: false }),
      method,
      path: url.pathname,
      status: 'NETWORK ERROR',
      ms: 0,
      paradigm: detectParadigm(url.pathname),
    }
    try {
      const response = await fetchOriginal(input, init)
      base.status = String(response.status)
      base.ms = Math.round(performance.now() - start)
      if (response.status === 401 && !url.pathname.startsWith('/api/auth/')) markSignedOut()
      if (MODEL_ROUTES.includes(url.pathname) && (response.headers.get('content-type') || '').includes('json')) {
        response.clone().json().then(data => publish({ ...base, ...summarise(url.pathname, data) })).catch(() => publish(base))
      } else {
        publish(base)
      }
      return response
    } catch (error) {
      base.ms = Math.round(performance.now() - start)
      if (!(error instanceof Error && error.name === 'AbortError')) publish(base)
      throw error
    }
  }
  ;(wrapped as any).__executionLog = true
  window.fetch = wrapped as typeof window.fetch
}

const statusClass = (status: string) =>
  status.startsWith('2') ? 'ok' : status.startsWith('4') ? 'warn' : 'bad'

export function ExecutionLog() {
  const [rows, setRows] = useState<Entry[]>([...entries])
  const [filter, setFilter] = useState<'all' | 'models' | 'system'>('all')
  const [runningDemo, setRunningDemo] = useState(false)

  useEffect(() => {
    const refresh = () => setRows([...entries])
    window.addEventListener('inference-log', refresh)
    return () => window.removeEventListener('inference-log', refresh)
  }, [])

  const modelRows = rows.filter(row => row.paradigm !== 'SYS').slice(-12).reverse()
  const otherRows = rows.filter(row => !MODEL_ROUTES.includes(row.path)).slice(-8)

  const handleClear = () => {
    entries.length = 0
    setRows([])
  }

  const runQuickTriage = async () => {
    setRunningDemo(true)
    const sampleClaim = {
      ClaimAmount: 18500,
      ClaimDate: '2024-03-15',
      PatientAge: 58,
      PatientGender: 'M',
      ProviderSpecialty: 'Cardiology',
      PatientIncome: 45000,
      PatientMaritalStatus: 'Married',
      PatientEmploymentStatus: 'Employed',
      ClaimType: 'Inpatient',
      ClaimSubmissionMethod: 'Online',
      Cluster: 1,
    }

    try {
      await Promise.allSettled([
        fetch('/api/ml/predict?model=XGBoost', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(sampleClaim),
          credentials: 'include',
        }),
        fetch('/api/dl/predict?model=TabTransformer', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(sampleClaim),
          credentials: 'include',
        }),
        fetch('/agentic/predict', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(sampleClaim),
          credentials: 'include',
        }),
        fetch('/api/decision/custom', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ ...sampleClaim, decision_provider: 'heuristic' }),
          credentials: 'include',
        }),
      ])
    } finally {
      setRunningDemo(false)
    }
  }

  return (
    <section className="execution-log" aria-label="Execution log">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '0.5rem' }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.05rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <span>⚡</span>
            <span>Student Laboratory Execution Console</span>
            <span style={{ fontSize: '0.75rem', padding: '0.15rem 0.5rem', borderRadius: '4px', background: 'var(--accent)', color: 'white', fontWeight: 600 }}>
              Live Telemetry
            </span>
          </h2>
          <p style={{ margin: '0.2rem 0 0', fontSize: '0.78rem', color: 'var(--text-muted)' }}>
            Request timings, checkpoint scores, agent stages and Decision Model outcomes.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
          <button
            type="button"
            className="btn-secondary"
            style={{ fontSize: '0.75rem', padding: '0.35rem 0.65rem' }}
            onClick={runQuickTriage}
            disabled={runningDemo}
          >
            {runningDemo ? 'Evaluating…' : '⚡ Test 4 Paradigms Concurrently'}
          </button>
          <button
            type="button"
            className="btn-secondary"
            style={{ fontSize: '0.75rem', padding: '0.35rem 0.65rem' }}
            onClick={handleClear}
          >
            Clear Boxes
          </button>
        </div>
      </div>

      <div style={{ display: 'flex', gap: '0.5rem', margin: '0.75rem 0', fontSize: '0.78rem' }}>
        <button
          className={`inner-tab ${filter === 'all' ? 'active' : ''}`}
          style={{ padding: '0.25rem 0.6rem', fontSize: '0.75rem' }}
          onClick={() => setFilter('all')}
        >
          All Boxes ({modelRows.length + otherRows.length})
        </button>
        <button
          className={`inner-tab ${filter === 'models' ? 'active' : ''}`}
          style={{ padding: '0.25rem 0.6rem', fontSize: '0.75rem' }}
          onClick={() => setFilter('models')}
        >
          Model Inferences ({modelRows.length})
        </button>
        <button
          className={`inner-tab ${filter === 'system' ? 'active' : ''}`}
          style={{ padding: '0.25rem 0.6rem', fontSize: '0.75rem' }}
          onClick={() => setFilter('system')}
        >
          System Audits ({otherRows.length})
        </button>
      </div>

      {filter !== 'system' && (
        <div className="log-box-grid" aria-live="polite">
          {modelRows.length ? modelRows.map(row => (
            <div key={row.id} className={`log-box log-box--${statusClass(row.status)}`}>
              <div className="log-box__head">
                <span style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                  {row.paradigm && (
                    <span style={{
                      fontSize: '0.65rem',
                      fontWeight: 700,
                      padding: '0.1rem 0.35rem',
                      borderRadius: '3px',
                      background: row.paradigm === 'ML' ? '#3b82f6' : row.paradigm === 'DL' ? '#8b5cf6' : row.paradigm === 'AGENT' ? '#10b981' : row.paradigm === 'DECISION' ? '#f59e0b' : '#64748b',
                      color: 'white',
                    }}>
                      {row.paradigm}
                    </span>
                  )}
                  <code>{row.method} {row.path}</code>
                </span>
                <span>{row.status} · {row.ms} ms</span>
              </div>
              {row.summary && <div className="log-box__summary">{row.summary}</div>}
              {row.stages && (
                <ol className="log-box__stages">
                  {row.stages.map((stage, index) => (
                    <li key={index}>
                      <strong>{stage.agent}:</strong> {stage.status}
                      {typeof stage.latency_ms === 'number' ? ` · ${stage.latency_ms.toFixed(2)} ms` : ''}
                    </li>
                  ))}
                </ol>
              )}
              <div className="log-box__time">{row.time} IST</div>
            </div>
          )) : (
            <div className="log-box log-box--idle">
              Run a Classical ML, Deep Learning, Agentic AI or Decision prediction to inspect real-time log boxes.
            </div>
          )}
        </div>
      )}

      {(filter === 'all' || filter === 'system') && (
        <div role="log" aria-live="polite" style={{ marginTop: '0.75rem' }}>
          <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.3rem' }}>
            HTTP Request &amp; Gateway Audit Stream:
          </div>
          {otherRows.length ? otherRows.map(row => (
            <div key={row.id} style={{ display: 'flex', justifyContent: 'space-between', padding: '0.2rem 0', fontSize: '0.72rem' }}>
              <span>{row.time}</span>
              <strong>{row.status}</strong>
              <code>{row.method} {row.path}</code>
              <span>{row.ms} ms</span>
            </div>
          )) : (
            <div style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>No secondary gateway traffic yet.</div>
          )}
        </div>
      )}
    </section>
  )
}
