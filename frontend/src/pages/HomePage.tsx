import { useEffect, useState } from "react"

interface Props { onNavigate: (tab: string) => void }
interface ResultRow {
  model: string
  accuracy: number
  precision: number
  recall: number
  f1: number
  roc_auc: number | null
  pr_auc: number | null
  latency_p95_ms: number
}
interface Cohort { cases: number; fraud_cases: number; metrics: ResultRow[] }
interface ValidationReport { cohorts: Record<string, Cohort>; execution_status: string }
const portal = 'http://127.0.0.1:8001'
const percent = (value: number | null) => typeof value === 'number' && Number.isFinite(value) ? `${(value * 100).toFixed(2)}%` : 'N/A'
const family = (name: string) => name === 'AgentK' ? 'Agent K' : name === 'DecisionRules' ? 'Local decision rules' : ['MLP','ResidualMLP','CNN1D','TabTransformer','Autoencoder'].includes(name) ? 'PyTorch' : 'Approach 1'

export function HomePage({ onNavigate }: Props) {
  const [report, setReport] = useState<ValidationReport | null>(null)
  const [loadErr, setLoadErr] = useState<string | null>(null)
  const [cohortKey, setCohortKey] = useState('heldout_675')
  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/results/cross-paradigm', {signal: controller.signal}).then(async response => {
      if (!response.ok) throw new Error('Benchmark evidence unavailable')
      setReport(await response.json())
    }).catch((error: Error) => {
      if (error.name !== 'AbortError') setLoadErr('Unable to read the local benchmark report. Check the Node gateway or open the combined research portal.')
    })
    return () => controller.abort()
  }, [])
  const cohort = report?.cohorts?.[cohortKey]
  const heldOut = report?.cohorts?.heldout_675
  const best = heldOut?.metrics.filter(row => family(row.model) === 'Approach 1').reduce<ResultRow | undefined>((a,b) => !a || a.f1 < b.f1 ? b : a, undefined)
  return <div>
    <div className="hero-banner">
      <div className="hero-badge">IIIT Dharwad · B.Tech Mini-Project 2</div>
      <h1 className="hero-title">Claim Fraud Lab</h1>
      <p className="hero-sub">Compare classical models, neural networks, Agent K, and decision support using the same internal research data.</p>
      <p className="hero-sub">J. Ganesh · B. Varshith · M. Jagadeshwar · Adviser: Prof. Ramesh Athe</p>
    </div>
    <div className="notice notice-info">
      <span>Unified Research Platform</span>
      <span>
        Compare classical ML, deep learning, Agent K and the Decision Model with explanations, benchmark bills and the viva guide.
        (Our standalone FastAPI hub on <a href={portal} target="_blank" rel="noreferrer">Port 8001</a> runs concurrently as the dedicated headless API server).
      </span>
    </div>
    <div className="stats-grid">
      <div className="stat-card"><div className="stat-value">{heldOut ? heldOut.metrics.filter(row => !['AgentK', 'DecisionRules'].includes(row.model)).length : '—'}</div><div className="stat-label">Learned models in the benchmark</div></div>
      <div className="stat-card"><div className="stat-value">{heldOut?.cases ?? '—'}</div><div className="stat-label">Held-out claims ({heldOut?.fraud_cases ?? '—'} fraud)</div></div>
      <div className="stat-card"><div className="stat-value">{best ? percent(best.f1) : '—'}</div><div className="stat-label">Best Approach 1 F1 {best ? `(${best.model})` : ''}</div></div>
      <div className="stat-card"><div className="stat-value">29</div><div className="stat-label">Baseline features (ClaimStatus excluded)</div></div>
    </div>
    <div className="section-heading"><div className="section-heading-icon">🎓</div><h2>About the project</h2></div>
    <div className="about-grid">
      <div className="card">
        <h3>Problem</h3>
        <p>Decide which health insurance claims a human investigator should review. The dataset has 4,500 claims and 270 fraud labels (6.0%), so accuracy alone is misleading; we report PR-AUC, recall, precision and F1 on a fixed 675-claim test split.</p>
      </div>
      <div className="card">
        <h3>Team</h3>
        <ul>
          <li><strong>J. Ganesh (23BDS024)</strong> — Approach 1: classical ML, XAI, decision model, research portal, IEEE paper.</li>
          <li><strong>M. Jagadeshwar (23BDS033)</strong> — Approach 2: PyTorch models, this React dashboard, Node gateway, ML service.</li>
          <li><strong>B. Varshith (23BDS011)</strong> — Approach 3: agent chain, audit trail, Agent K.</li>
          <li>Faculty adviser: <strong>Prof. Ramesh Athe</strong>, IIIT Dharwad.</li>
        </ul>
      </div>
      <div className="card">
        <h3>How the services fit together</h3>
        <ul>
          <li>React (5173) → Node gateway (3000) → FastAPI ML service (8000) for the 6 classical and 5 neural checkpoints.</li>
          <li>Node → Approach 3 agent service (8020); if it is offline, the gateway answers with the same rules and says so.</li>
          <li>Sign-in, chat and the decision model come from the research portal (8001); the session cookie is shared.</li>
        </ul>
      </div>
      <div className="card">
        <h3>Production Rules &amp; Engineering Controls</h3>
        <ul>
          <li><strong>Leakage Prevention:</strong> <code>ClaimStatus</code> is strictly excluded from all training and inference representations (frozen 29-feature contract).</li>
          <li><strong>Authentication &amp; Session Security:</strong> Cryptographically signed HTTP-only cookies; PBKDF2 password hashing; 12-hour expiration.</li>
          <li><strong>Strict Input Validation:</strong> Non-finite and malformed payloads are rejected immediately (HTTP 422) via Pydantic without echoing sensitive patient data.</li>
          <li><strong>Provider fallback.</strong> Decision logs identify the cloud provider or local rules that returned the recommendation.</li>
          <li><strong>Regulatory Auditability:</strong> Every inference is logged to SQLite with timestamps, latencies, and human-in-the-loop review recommendations.</li>
        </ul>
      </div>
    </div>
    <div className="section-heading"><div className="section-heading-icon">🔬</div><h2>Try the approaches</h2></div>
    <div className="approach-grid">
      <button className="approach-card" onClick={() => onNavigate('classical')}><div className="approach-icon">📊</div><div className="approach-title">Classical ML</div><p className="approach-desc">Compare six fitted classifiers, including the tabular DenseMLP.</p></button>
      <button className="approach-card" onClick={() => onNavigate('dl')}><div className="approach-icon">🧠</div><div className="approach-title">Deep Learning</div><p className="approach-desc">Four supervised checkpoints and an unsupervised anomaly baseline.</p></button>
      <button className="approach-card" onClick={() => onNavigate('agentic')}><div className="approach-icon">🤖</div><div className="approach-title">Agentic AI</div><p className="approach-desc">Run the six-agent chain and read each agent's timing and exact rule contributions. The portal also runs Agent K (seven tools plus a counterfactual deep-dive).</p></button>
      <button className="approach-card" onClick={() => onNavigate('decision')}><div className="approach-icon">⚖️</div><div className="approach-title">Decision Model</div><p className="approach-desc">Compare Respan and Parallel review signals with the local screening rules.</p></button>
      <button className="approach-card" onClick={() => onNavigate('research')}><div className="approach-icon">📚</div><div className="approach-title">Research & Viva</div><p className="approach-desc">Official IEEE paper (PDF), 61 viva defense Q&As, weekly logbook, batch triage & hospital bill verification.</p></button>
    </div>
    <div className="section-heading" style={{marginTop:'2rem'}}><div className="section-heading-icon">📈</div><h2>Measured model performance</h2></div>
    <label htmlFor="overview-cohort">Evaluation cohort </label>
    <select id="overview-cohort" value={cohortKey} onChange={event => setCohortKey(event.target.value)}>
      <option value="heldout_675">Held-out test set</option><option value="balanced_100">Balanced demonstration</option>
    </select>
    <p className="approach-desc" style={{margin:'0.75rem 0'}}>{cohort ? `${cohort.cases} cases, ${cohort.fraud_cases} dataset fraud labels. ${cohortKey === 'balanced_100' ? 'The balanced demo can overlap training and is not held-out evidence.' : 'Internal dataset only.'}` : loadErr ?? (report ? 'No measured results for this cohort yet.' : 'Loading measured report…')}</p>
    {cohort && <div className="table-wrap"><table>
      <thead><tr><th>Model</th><th>Method</th><th>F1</th><th>Precision</th><th>Recall</th><th>ROC-AUC</th><th>PR-AUC</th><th>p95 latency</th></tr></thead>
      <tbody>{cohort.metrics.map(row => <tr key={row.model}>
        <td><strong>{row.model}</strong></td><td>{family(row.model)}</td><td>{percent(row.f1)}</td><td>{percent(row.precision)}</td><td>{percent(row.recall)}</td><td>{percent(row.roc_auc)}</td><td>{percent(row.pr_auc)}</td><td>{row.latency_p95_ms.toFixed(2)} ms</td>
      </tr>)}</tbody>
    </table></div>}
    <p className="approach-desc" style={{marginTop:'1rem'}}>Autoencoder scores measure reconstruction error. Decision Rules F1 measures whether a case was referred; it does not measure cloud LLM accuracy.</p>
  </div>
}
