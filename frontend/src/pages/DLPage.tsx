import React, { useEffect, useState } from "react"
import type { DLPredictionRequest, DLPredictionResponse } from "../types"
import { useAuth } from "../lib/auth"
import { SignInRequired } from "../components/AuthPanel"

const DL_MODELS = [
  { id: "MLP", name: "MLP (Baseline)", icon: "🧠", type: "Supervised Feedforward" },
  { id: "ResidualMLP", name: "Residual MLP", icon: "⚡", type: "Deep Residual" },
  { id: "CNN1D", name: "1D-CNN", icon: "📈", type: "1D Convolutional" },
  { id: "TabTransformer", name: "TabTransformer", icon: "✨", type: "Multi-Head Self-Attention" },
  { id: "Autoencoder", name: "Autoencoder", icon: "🔍", type: "Unsupervised Anomaly Detector" },
] as const

type DLModelId = typeof DL_MODELS[number]["id"]

const INITIAL: DLPredictionRequest = {
  ClaimAmount: 5000,
  ClaimDate: "2024-06-15",
  PatientAge: 45,
  PatientGender: "F",
  ProviderSpecialty: "Cardiology",
  PatientIncome: 60000,
  PatientMaritalStatus: "Married",
  PatientEmploymentStatus: "Employed",
  ClaimType: "Routine",
  ClaimSubmissionMethod: "Online",
  Cluster: 1,
}

const PRESETS: Array<{ name: string; badge: string; data: DLPredictionRequest }> = [
  {
    name: "Routine Cardiology Checkup",
    badge: "Legitimate Baseline",
    data: {
      ClaimAmount: 380,
      ClaimDate: "2024-04-12",
      PatientAge: 42,
      PatientGender: "F",
      ProviderSpecialty: "Cardiology",
      PatientIncome: 62000,
      PatientMaritalStatus: "Married",
      PatientEmploymentStatus: "Employed",
      ClaimType: "Routine",
      ClaimSubmissionMethod: "Online",
      Cluster: 1,
    }
  },
  {
    name: "High-Value Inpatient Surgery",
    badge: "Severe Risk Outlier",
    data: {
      ClaimAmount: 18500,
      ClaimDate: "2024-03-15",
      PatientAge: 58,
      PatientGender: "M",
      ProviderSpecialty: "Cardiology",
      PatientIncome: 45000,
      PatientMaritalStatus: "Married",
      PatientEmploymentStatus: "Employed",
      ClaimType: "Inpatient",
      ClaimSubmissionMethod: "Online",
      Cluster: 1,
    }
  },
  {
    name: "Adult Under Pediatrics",
    badge: "Clinical Discrepancy",
    data: {
      ClaimAmount: 4500,
      ClaimDate: "2024-05-20",
      PatientAge: 34,
      PatientGender: "F",
      ProviderSpecialty: "Pediatrics",
      PatientIncome: 52000,
      PatientMaritalStatus: "Single",
      PatientEmploymentStatus: "Employed",
      ClaimType: "Routine",
      ClaimSubmissionMethod: "Paper",
      Cluster: 2,
    }
  },
  {
    name: "Emergency Low-Income Spike",
    badge: "Income Ratio Anomaly",
    data: {
      ClaimAmount: 14000,
      ClaimDate: "2024-06-10",
      PatientAge: 29,
      PatientGender: "M",
      ProviderSpecialty: "General Practice",
      PatientIncome: 32000,
      PatientMaritalStatus: "Single",
      PatientEmploymentStatus: "Unemployed",
      ClaimType: "Emergency",
      ClaimSubmissionMethod: "Online",
      Cluster: 3,
    }
  }
]

export function DLPage() {
  const [selectedModel, setSelectedModel] = useState<DLModelId>("MLP")
  const [form, setForm] = useState<DLPredictionRequest>(INITIAL)
  const [result, setResult] = useState<DLPredictionResponse | null>(null)
  const [multiResults, setMultiResults] = useState<Array<{
    id: string
    name: string
    type: string
    score: number
    verdict: string
    latency_ms: number
    is_calibrated: boolean
  }> | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [allMetrics, setAllMetrics] = useState<Record<string, any>>({})
  const { user } = useAuth()

  useEffect(() => {
    fetch("/api/results/dl/all")
      .then(r => r.json())
      .then(data => {
        if (data && typeof data === "object") {
          setAllMetrics(data)
        }
      })
      .catch(() => {})
  }, [])

  const set = <K extends keyof DLPredictionRequest>(k: K, v: DLPredictionRequest[K]) =>
    setForm(f => ({ ...f, [k]: v }))

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    setResult(null)
    setMultiResults(null)
    try {
      const res = await fetch(`/api/dl/predict?model=${encodeURIComponent(selectedModel)}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      })
      const data = await res.json()
      if (!res.ok) {
        setError(res.status === 401 ? "Your session has ended. Sign in again to run the models."
          : typeof data?.detail === "string" ? data.detail
          : Array.isArray(data?.detail) ? data.detail.map((d: any) => `${(d.loc || []).slice(1).join('.')}: ${d.msg}`).join('; ')
          : String(data?.error ?? "Prediction failed"))
        return
      }
      setResult(data)
    } catch {
      setError("Cannot reach prediction service. Make sure the Node API and FastAPI ml-service are running.")
    } finally {
      setLoading(false)
    }
  }

  const handleCompareAll = async () => {
    setLoading(true)
    setError(null)
    setResult(null)
    setMultiResults(null)
    try {
      const results = await Promise.all(
        DL_MODELS.map(async (m) => {
          const t0 = performance.now()
          const res = await fetch(`/api/dl/predict?model=${encodeURIComponent(m.id)}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(form),
          })
          const latency_ms = Math.round(performance.now() - t0)
          const data = await res.json()
          if (!res.ok) throw new Error(data?.detail || data?.error || `Failed on ${m.id}`)
          return {
            id: m.id,
            name: m.name,
            type: m.type,
            score: typeof data.fraud_score === "number" ? data.fraud_score : 0,
            verdict: data.prediction ?? "Unknown",
            latency_ms,
            is_calibrated: data.score_is_calibrated ?? false,
          }
        })
      )
      setMultiResults(results)
    } catch (err: any) {
      setError(err?.message || "Failed to compare deep learning architectures")
    } finally {
      setLoading(false)
    }
  }

  const isFraud = result?.prediction === "Fraud"
  const currentModelKey = selectedModel.toLowerCase()
  const modelMetrics = allMetrics[currentModelKey]
  const testM = modelMetrics?.metrics?.test
  // The Autoencoder threshold is stored per split (metrics.test.threshold); the
  // live response also returns the threshold the checkpoint actually used.
  const anomalyThreshold: number | undefined =
    typeof (result as any)?.anomaly_threshold === "number" ? (result as any).anomaly_threshold
      : typeof testM?.threshold === "number" ? testM.threshold
      : typeof modelMetrics?.threshold === "number" ? modelMetrics.threshold : undefined

  return (
    <div>
      <div className="section-heading">
        <div className="section-heading-icon">🧠</div>
        <h2>Deep Learning — Approach 2</h2>
      </div>
      <p className="page-description">
        Five neural architectures trained on the frozen 29-feature contract.
        Select an architecture, inspect its test benchmarks, and run real-time inference.
      </p>

      {/* Model Selection Tabs */}
      <div className="model-selector-bar" style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1.25rem" }}>
        {DL_MODELS.map(m => {
          const isActive = selectedModel === m.id
          return (
            <button
              key={m.id}
              type="button"
              onClick={() => {
                setSelectedModel(m.id)
                setResult(null)
                setError(null)
              }}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.4rem",
                padding: "0.5rem 0.9rem",
                borderRadius: "8px",
                border: isActive ? "2px solid #3b82f6" : "1px solid #334155",
                background: isActive ? "rgba(59, 130, 246, 0.15)" : "#1e293b",
                color: isActive ? "#60a5fa" : "#94a3b8",
                fontWeight: isActive ? 600 : 500,
                fontSize: "0.85rem",
                cursor: "pointer",
                transition: "all 0.15s ease",
              }}
            >
              <span>{m.icon}</span>
              <span>{m.name}</span>
            </button>
          )
        })}
      </div>

      {/* Model Benchmark Strip */}
      <div className="model-info-strip">
        <div className="model-info-icon">📋</div>
        <div className="model-info-text">
          <h4>{selectedModel} — Architecture & Test Metrics</h4>
          {selectedModel === "Autoencoder" ? (
            <p>
              Unsupervised Reconstruction Anomaly Detector · Fitted validation threshold: {typeof anomalyThreshold === 'number' ? anomalyThreshold.toFixed(4) : 'unavailable'} · Ranking PR-AUC: {typeof testM?.pr_auc === 'number' ? `${(testM.pr_auc * 100).toFixed(2)}%` : 'unavailable'} · <em>Anomaly scores are normalized MSE reconstruction errors. They are not calibrated fraud probabilities.</em>
            </p>
          ) : testM ? (
            <p>
              Accuracy {(testM.accuracy * 100).toFixed(1)}% ·
              Precision {(testM.precision * 100).toFixed(1)}% ·
              Recall {(testM.recall * 100).toFixed(1)}% ·
              F1 {(testM.f1 * 100).toFixed(1)}% ·
              PR-AUC {(testM.pr_auc * 100).toFixed(1)}%
              {testM.roc_auc != null ? ` · ROC-AUC ${(testM.roc_auc * 100).toFixed(1)}%` : ""}
            </p>
          ) : (
            <p>Trained and evaluated on frozen 29-feature contract with zero data leakage.</p>
          )}
        </div>
      </div>

      {/* Quick Presets */}
      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <div className="form-label" style={{ marginBottom: "0.5rem" }}>Clinical Intake Presets (1-Click Test Scenarios)</div>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          {PRESETS.map((p, i) => (
            <button
              key={i}
              type="button"
              className="btn-secondary"
              style={{ fontSize: "0.8rem", padding: "0.4rem 0.75rem" }}
              onClick={() => setForm(p.data)}
            >
              <strong>{p.name}</strong> (${p.data.ClaimAmount.toLocaleString()})
              <span style={{ fontSize: "0.7rem", opacity: 0.8, marginLeft: "0.3rem" }}>· {p.badge}</span>
            </button>
          ))}
        </div>
      </div>

      {!user && <SignInRequired action="run the PyTorch checkpoints" />}
      <div className="predict-layout">
        {/* Form */}
        <div className="card">
          <form onSubmit={handleSubmit}>
            <div className="form-grid">
              <div className="form-group">
                <label className="form-label" htmlFor="dl-claim-amount">Claim Amount (USD)</label>
                <input id="dl-claim-amount" className="form-input" type="number" min={0} step="0.01"
                  value={form.ClaimAmount}
                  onChange={e => set("ClaimAmount", parseFloat(e.target.value) || 0)}
                  required />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dl-claim-date">Claim Date</label>
                <input id="dl-claim-date" className="form-input" type="date"
                  value={form.ClaimDate}
                  onChange={e => set("ClaimDate", e.target.value)}
                  required />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dl-patient-age">Patient Age</label>
                <input id="dl-patient-age" className="form-input" type="number" min={0} max={120}
                  value={form.PatientAge}
                  onChange={e => set("PatientAge", parseInt(e.target.value) || 0)}
                  required />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dl-patient-gender">Patient Gender</label>
                <select id="dl-patient-gender" className="form-select"
                  value={form.PatientGender}
                  onChange={e => set("PatientGender", e.target.value as any)}>
                  <option value="F">Female</option>
                  <option value="M">Male</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dl-specialty">Provider Specialty</label>
                <select id="dl-specialty" className="form-select"
                  value={form.ProviderSpecialty}
                  onChange={e => set("ProviderSpecialty", e.target.value as any)}>
                  <option value="Cardiology">Cardiology</option>
                  <option value="General Practice">General Practice</option>
                  <option value="Neurology">Neurology</option>
                  <option value="Orthopedics">Orthopedics</option>
                  <option value="Pediatrics">Pediatrics</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dl-income">Patient Annual Income (USD)</label>
                <input id="dl-income" className="form-input" type="number" min={0} step="any"
                  value={form.PatientIncome}
                  onChange={e => set("PatientIncome", parseFloat(e.target.value) || 0)}
                  required />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dl-marital">Marital Status</label>
                <select id="dl-marital" className="form-select"
                  value={form.PatientMaritalStatus}
                  onChange={e => set("PatientMaritalStatus", e.target.value as any)}>
                  <option value="Single">Single</option>
                  <option value="Married">Married</option>
                  <option value="Divorced">Divorced</option>
                  <option value="Widowed">Widowed</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dl-employment">Employment Status</label>
                <select id="dl-employment" className="form-select"
                  value={form.PatientEmploymentStatus}
                  onChange={e => set("PatientEmploymentStatus", e.target.value as any)}>
                  <option value="Employed">Employed</option>
                  <option value="Retired">Retired</option>
                  <option value="Student">Student</option>
                  <option value="Unemployed">Unemployed</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dl-claim-type">Claim Type</label>
                <select id="dl-claim-type" className="form-select"
                  value={form.ClaimType}
                  onChange={e => set("ClaimType", e.target.value as any)}>
                  <option value="Emergency">Emergency</option>
                  <option value="Inpatient">Inpatient</option>
                  <option value="Outpatient">Outpatient</option>
                  <option value="Routine">Routine</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dl-submission">Submission Method</label>
                <select id="dl-submission" className="form-select"
                  value={form.ClaimSubmissionMethod}
                  onChange={e => set("ClaimSubmissionMethod", e.target.value as any)}>
                  <option value="Online">Online</option>
                  <option value="Paper">Paper</option>
                  <option value="Phone">Phone</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dl-cluster">Risk Cluster (0–3)</label>
                <input id="dl-cluster" className="form-input" type="number" min={0} max={3}
                  value={form.Cluster}
                  onChange={e => set("Cluster", parseInt(e.target.value) || 0)}
                  required />
              </div>
            </div>

            {error && (
              <div className="notice notice-error" style={{ marginTop: "1rem" }}>
                <span>⚠️</span><span>{error}</span>
              </div>
            )}

            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "1rem" }}>
              <button className="btn-primary" type="submit" disabled={loading || !user}>
                {loading ? <><span className="spinner" /> Inferring…</> : user ? <>⚡ Run {selectedModel} Inference</> : <>🔒 Sign in to run {selectedModel}</>}
              </button>
              <button
                type="button"
                className="btn-secondary"
                onClick={handleCompareAll}
                disabled={loading || !user}
              >
                ⚡ Compare All 5 DL Architectures
              </button>
            </div>
          </form>
        </div>

        {/* Multi-Architecture Comparison Matrix */}
        {multiResults && (
          <div className="result-panel">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
              <div>
                <div style={{ fontSize: "1.05rem", fontWeight: 700, color: "var(--text-primary)" }}>
                  Simultaneous 5-Architecture Deep Learning Matrix
                </div>
                <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                  Supervised neural models and unsupervised Autoencoder anomaly detector run concurrently.
                </div>
              </div>
              <div style={{ textAlign: "right" }}>
                <div style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>Mean Supervised Risk</div>
                <div style={{ fontSize: "1.1rem", fontWeight: 800, color: (multiResults.filter(r => r.id !== "Autoencoder").reduce((acc, r) => acc + r.score, 0) / 4) >= 0.5 ? "#f87171" : "#4ade80" }}>
                  {((multiResults.filter(r => r.id !== "Autoencoder").reduce((acc, r) => acc + r.score, 0) / 4) * 100).toFixed(1)}%
                </div>
              </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))", gap: "0.75rem" }}>
              {multiResults.map(r => {
                const isFlagged = r.score >= 0.5 || r.verdict === "Fraud"
                return (
                  <div key={r.id} style={{ background: "var(--bg)", border: "1px solid var(--border)", borderRadius: "var(--radius-sm)", padding: "0.75rem" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.3rem" }}>
                      <span style={{ fontSize: "0.8rem", fontWeight: 700 }}>{r.name}</span>
                      <span style={{ fontSize: "0.65rem", padding: "0.1rem 0.35rem", borderRadius: "3px", background: isFlagged ? "#fee2e2" : "#dcfce7", color: isFlagged ? "#991b1b" : "#166534", fontWeight: 600 }}>
                        {r.verdict}
                      </span>
                    </div>
                    <div style={{ fontSize: "0.65rem", color: "var(--text-muted)", marginBottom: "0.2rem" }}>{r.type}</div>
                    <div style={{ fontSize: "1.2rem", fontWeight: 800, color: isFlagged ? "#ef4444" : "#10b981", margin: "0.2rem 0" }}>
                      {(r.score * 100).toFixed(1)}%
                    </div>
                    <div className="score-bar-track" style={{ height: "4px", margin: "0.3rem 0" }}>
                      <div
                        className={`score-bar-fill ${isFlagged ? "score-bar-danger" : "score-bar-safe"}`}
                        style={{ width: `${Math.min(100, r.score * 100)}%` }}
                      />
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.65rem", color: "var(--text-muted)" }}>
                      <span>{r.latency_ms} ms</span>
                      <span>{r.id === "Autoencoder" ? "MSE Error" : "Sigmoid"}</span>
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {/* Result */}
        {result ? (
          <div className="result-panel">
            <div className="result-verdict">
              <div className={`verdict-icon ${isFraud ? "verdict-fraud" : "verdict-legit"}`}>
                {isFraud ? "🚨" : "✅"}
              </div>
              <div>
                <div className="verdict-label">{result.model_name} Prediction</div>
                <div className={`verdict-value ${isFraud ? "verdict-fraud-text" : "verdict-legit-text"}`}>
                  {result.prediction}
                </div>
              </div>
            </div>

            <div className="score-bar-wrap">
              <div className="score-bar-label">
                <span>{selectedModel === "Autoencoder" ? "Anomaly Score" : "Fraud Score"}</span>
                <span>{(result.fraud_score * 100).toFixed(1)}%</span>
              </div>
              <div className="score-bar-track">
                <div className={`score-bar-fill ${isFraud ? "score-bar-danger" : "score-bar-safe"}`}
                  style={{ width: `${Math.min(result.fraud_score * 100, 100)}%` }} />
              </div>
            </div>

            <div className="result-meta">
              <div className="result-meta-row">
                <span className="result-meta-key">Model</span>
                <span className="result-meta-value">{result.model_name}</span>
              </div>
              <div className="result-meta-row">
                <span className="result-meta-key">Version</span>
                <span className="result-meta-value">{result.model_version}</span>
              </div>
              <div className="result-meta-row">
                <span className="result-meta-key">Features</span>
                <span className="result-meta-value">{result.feature_count}</span>
              </div>
              <div className="result-meta-row">
                <span className="result-meta-key">Score calibrated</span>
                <span className="result-meta-value">
                  {result.score_is_calibrated ? "Yes" : selectedModel === "Autoencoder" ? "No — reconstruction MSE" : "No — raw sigmoid"}
                </span>
              </div>
              <div className="result-meta-row">
                <span className="result-meta-key">Contract</span>
                <span className="result-meta-value" style={{ fontSize: "0.7rem", maxWidth: "160px", textAlign: "right" }}>
                  {result.feature_contract}
                </span>
              </div>
            </div>

            {selectedModel === "Autoencoder" && (
              <div className="notice notice-info" style={{ marginTop: "1rem" }}>
                <span>ℹ️</span>
                <span style={{ fontSize: "0.8rem" }}>
                  <strong>Autoencoder Anomaly Detection:</strong> Evaluates MSE reconstruction error against the fitted validation threshold ({typeof anomalyThreshold === 'number' ? anomalyThreshold.toFixed(4) : 'n/a'}, 95th percentile of normal claims){typeof (result as any)?.reconstruction_error === 'number' ? `; this claim's error is ${(result as any).reconstruction_error.toFixed(4)}` : ''}. Errors exceeding the threshold trigger an anomalous flag. This measures feature reconstruction discrepancy, not a supervised fraud probability.
                </span>
              </div>
            )}
          </div>
        ) : !multiResults ? (
          <div className="result-panel placeholder-center">
            <div className="placeholder-icon">🧪</div>
            <div className="placeholder-title">Awaiting inference</div>
            <div className="placeholder-text">Select an architecture, fill the form, and click Run or Compare All.</div>
          </div>
        ) : null}
      </div>
    </div>
  )
}
