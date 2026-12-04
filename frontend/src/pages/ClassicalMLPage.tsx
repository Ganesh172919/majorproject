import { apiFetch as fetch, compareModels } from "../lib/api"
import { IndiaClaimDetails, type IndiaMetadata } from "../components/IndiaClaimDetails"
import { displayEnum } from "../lib/enums"
import { usePlatformConfig, type InputWarning } from '../lib/platform'
import { formatMoney, modelClaimToInr, formatPercentPoints } from "../lib/format"
import { MoneyInput } from '../components/MoneyInput'
import { InputWarnings } from '../components/InputWarnings'
import React, { useEffect, useState, useRef } from "react"
import type { MLMetricsRow } from "../types"
import { useAuth } from "../lib/auth"
import { SignInRequired } from "../components/AuthPanel"

const MODELS = ["LogisticRegression", "RandomForest", "XGBoost", "SVM", "GradientBoosting", "DenseMLP"] as const
type ModelName = typeof MODELS[number]

interface ClaimForm {
  ClaimAmount: number
  ClaimDate: string
  PatientAge: number
  PatientGender: "F" | "M"
  ProviderSpecialty: string
  PatientIncome: number
  PatientMaritalStatus: string
  PatientEmploymentStatus: string
  ClaimType: string
  ClaimSubmissionMethod: string
  Cluster: number
}

const INITIAL: ClaimForm = {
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

const PRESETS: Array<{ name: string; badge: string; data: ClaimForm }> = [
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

export function ClassicalMLPage() {
  const { inr_per_model_unit: rate } = usePlatformConfig()
  const requestRevision = useRef(0)
  const intakeForm = useRef<HTMLFormElement>(null)
  const [warnings, setWarnings] = useState<InputWarning[]>([])
  const [metadata, setMetadata] = useState<IndiaMetadata>({})
  const [tab, setTab] = useState<"predict" | "results">("predict")
  const [model, setModel] = useState<ModelName>("RandomForest")
  const [form, setForm] = useState<ClaimForm>(() => modelClaimToInr(INITIAL, rate))
  const [result, setResult] = useState<any | null>(null)
  const [multiResults, setMultiResults] = useState<Array<{
    model: string
    score: number
    verdict: string
    latency_ms: number
    is_calibrated: boolean
  }> | null>(null)
  const [compareTiming, setCompareTiming] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [mlData, setMlData] = useState<MLMetricsRow[] | null>(null)
  const [metricsError, setMetricsError] = useState<string | null>(null)
  const { user } = useAuth()

  useEffect(() => {
    // Only accept an array of metric rows; an error object must not reach .map/.find.
    fetch("/api/results/ml")
      .then(async r => {
        const data = await r.json()
        if (!r.ok || !Array.isArray(data)) throw new Error(data?.error ?? "Metrics unavailable")
        setMlData(data)
      })
      .catch((err: Error) => setMetricsError(err.message))
  }, [])

  const resetAssessment = () => {
    requestRevision.current += 1
    setResult(null); setWarnings([]); setError(null); setLoading(false)
    setMultiResults(null)
  }

  const set = <K extends keyof ClaimForm>(k: K, v: ClaimForm[K]) => { resetAssessment(); setForm(f => ({ ...f, [k]: v })) }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const ticket = ++requestRevision.current
    setLoading(true)
    setError(null)
    setResult(null)
    setMultiResults(null)
    try {
      const res = await fetch(`/api/ml/predict?model=${encodeURIComponent(model)}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...form, india_metadata: metadata }),
      })
      const data = await res.json()
      if (ticket !== requestRevision.current) throw new Error("Assessment inputs changed")
      if (res.ok) {
        setWarnings(data.input_warnings ?? [])
        setResult({
          model: data.model_name ?? model,
          scenario: data.model_version ?? "Approch-1 baseline",
          score: typeof data.fraud_score === "number" ? data.fraud_score : 0,
          threshold: 0.5,
          flag_for_review: data.prediction === "Fraud",
          score_is_calibrated: data.score_is_calibrated ?? false,
            input_warnings: data.input_warnings ?? [],
          feature_count: data.feature_count ?? 29,
          note: `Live inference from ${data.model_name ?? model} model via FastAPI ml-service.`,
        })
        if (ticket === requestRevision.current) setLoading(false)
        return
      }
      if (res.status === 401) {
        setError("Your session has ended. Sign in again to run the models.")
        return
      }
      setError(data?.error && res.status === 502 ? `${data.error}. Start the FastAPI ml-service on port 8000.`
        : typeof data?.detail === 'string' ? data.detail
        : Array.isArray(data?.detail) ? data.detail.map((d: any) => `${(d.loc || []).slice(1).join('.')}: ${d.msg}`).join('; ')
        : data?.error || 'The claim was rejected by validation.')
    } catch {
      if (ticket !== requestRevision.current) return
      setError('Prediction service is unavailable. Start the Node gateway and FastAPI inference service, then retry.')
    } finally {
      if (ticket === requestRevision.current) setLoading(false)
    }
  }

  const handleCompareAll = async () => {
    if (!intakeForm.current?.reportValidity()) return
    const ticket = ++requestRevision.current
    setLoading(true)
    setError(null)
    setResult(null)
    setMultiResults(null)
    try {
      const compared = await compareModels('ml', { ...form, india_metadata: metadata }, MODELS)
      if (ticket !== requestRevision.current) return
      setMultiResults(compared.results.map(row => {
        return { model: row.model_name, score: row.fraud_score, verdict: row.prediction,
          latency_ms: row.latency_ms, is_calibrated: row.score_is_calibrated }
      }))
      setWarnings(compared.warnings)
      setCompareTiming(compared.timingScope)
    } catch (err: any) {
      if (ticket !== requestRevision.current) return
      setError(err?.message || "Failed to compare all models")
    } finally {
      if (ticket === requestRevision.current) setLoading(false)
    }
  }

  const isFraud = result?.flag_for_review === true

  return (
    <div>
      <div className="section-heading">
        <div className="section-heading-icon">📊</div>
        <h2>Classical ML — Approach 1</h2>
      </div>
      <p className="page-description">
        Six fitted classifiers use the 29-feature baseline, including the tabular DenseMLP.
        Select a model and submit a claim for fraud scoring.
      </p>

      {/* Inner tabs */}
      <div className="inner-tabs">
        <button className={`inner-tab ${tab === "predict" ? "active" : ""}`} onClick={() => setTab("predict")}>
          🔮 Predict
        </button>
        <button className={`inner-tab ${tab === "results" ? "active" : ""}`} onClick={() => setTab("results")}>
          📈 Benchmark Results
        </button>
      </div>

      {tab === "predict" && (
        <>
          {/* Model selector */}
          <div className="card" style={{ marginBottom: "1.5rem" }}>
            <div className="form-label" style={{ marginBottom: "0.75rem" }}>Select Model</div>
            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
              {MODELS.map(m => (
                <button
                  key={m}
                  onClick={() => { resetAssessment(); setModel(m) }}
                  style={{
                    background: model === m ? "var(--accent)" : "var(--bg-raised)",
                    border: `1px solid ${model === m ? "var(--accent)" : "var(--border)"}`,
                    color: "var(--text-primary)",
                    borderRadius: "var(--radius-sm)",
                    padding: "0.4rem 0.8rem",
                    cursor: "pointer",
                    fontFamily: "inherit",
                    fontSize: "0.83rem",
                    fontWeight: model === m ? 600 : 400,
                    transition: "all 0.15s",
                  }}>
                  {m}
                </button>
              ))}
            </div>
            {mlData && (() => {
              const m = mlData.find(x => x.Model === model)
              return m ? (
                <div style={{ marginTop: "0.75rem", fontSize: "0.78rem", color: "var(--text-muted)" }}>
                  Test — F1: {formatPercentPoints((m.Test_F1 * 100), 1)} · PR-AUC: {formatPercentPoints((m.Test_PR_AUC * 100), 1)} · ROC-AUC: {formatPercentPoints((m.Test_ROC_AUC * 100), 1)}
                </div>
              ) : null
            })()}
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
                  onClick={() => { resetAssessment(); setMetadata({}); setForm(modelClaimToInr(p.data, rate)) }}
                >
                  <strong>{p.name}</strong> ({formatMoney(p.data.ClaimAmount * rate)})
                  <span style={{ fontSize: "0.7rem", opacity: 0.8, marginLeft: "0.3rem" }}>· {p.badge}</span>
                </button>
              ))}
            </div>
          </div>

          {!user && <SignInRequired action="run the classical ML checkpoints" />}
          <div className="predict-layout">
            {/* Form */}
            <div className="card">
              <form ref={intakeForm} onSubmit={handleSubmit}>
                <div className="form-grid">
                  <div className="form-group">
                    <label className="form-label" htmlFor="ml-claim-amount">Claim amount (₹)</label>
                    <MoneyInput id="ml-claim-amount" value={form.ClaimAmount} onChange={value => set("ClaimAmount", value)} />
                  </div>

                  <div className="form-group">
                    <label className="form-label" htmlFor="ml-claim-date">Claim Date</label>
                    <input id="ml-claim-date" className="form-input" type="date"
                      value={form.ClaimDate}
                      onChange={e => set("ClaimDate", e.target.value)}
                      required />
                  </div>

                  <div className="form-group">
                    <label className="form-label" htmlFor="ml-patient-age">Patient Age</label>
                    <input id="ml-patient-age" className="form-input" type="number" min={0} max={120}
                      value={Number.isFinite(form.PatientAge) ? form.PatientAge : ""}
                      onChange={e => set("PatientAge", e.currentTarget.valueAsNumber)}
                      required />
                  </div>

                  <div className="form-group">
                    <label className="form-label" htmlFor="ml-income">Patient annual income (₹)</label>
                    <MoneyInput id="ml-income" value={form.PatientIncome} onChange={value => set("PatientIncome", value)} />
                  </div>

                  <div className="form-group">
                    <label className="form-label" htmlFor="ml-gender">Gender</label>
                    <select id="ml-gender" className="form-select" value={form.PatientGender}
                      onChange={e => set("PatientGender", e.target.value as any)}>
                      <option value="F">Female</option>
                      <option value="M">Male</option>
                    </select>
                  </div>

                  <div className="form-group">
                    <label className="form-label" htmlFor="ml-specialty">Provider Specialty</label>
                    <select id="ml-specialty" className="form-select" value={form.ProviderSpecialty}
                      onChange={e => set("ProviderSpecialty", e.target.value)}>
                      <option value="Cardiology">Cardiology</option>
                      <option value="General Practice">{displayEnum("General Practice")}</option>
                      <option value="Neurology">Neurology</option>
                      <option value="Orthopedics">{displayEnum("Orthopedics")}</option>
                      <option value="Pediatrics">{displayEnum("Pediatrics")}</option>
                    </select>
                  </div>

                  <div className="form-group">
                    <label className="form-label" htmlFor="ml-marital">Marital Status</label>
                    <select id="ml-marital" className="form-select" value={form.PatientMaritalStatus}
                      onChange={e => set("PatientMaritalStatus", e.target.value)}>
                      <option value="Divorced">Divorced</option>
                      <option value="Married">Married</option>
                      <option value="Single">Single</option>
                      <option value="Widowed">Widowed</option>
                    </select>
                  </div>

                  <div className="form-group">
                    <label className="form-label" htmlFor="ml-employment">Employment</label>
                    <select id="ml-employment" className="form-select" value={form.PatientEmploymentStatus}
                      onChange={e => set("PatientEmploymentStatus", e.target.value)}>
                      <option value="Employed">Employed</option>
                      <option value="Retired">Retired</option>
                      <option value="Student">Student</option>
                      <option value="Unemployed">Unemployed</option>
                    </select>
                  </div>

                  <div className="form-group">
                    <label className="form-label" htmlFor="ml-claim-type">Claim Type</label>
                    <select id="ml-claim-type" className="form-select" value={form.ClaimType}
                      onChange={e => set("ClaimType", e.target.value)}>
                      <option value="Emergency">Emergency</option>
                      <option value="Inpatient">{displayEnum("Inpatient")}</option>
                      <option value="Outpatient">{displayEnum("Outpatient")}</option>
                      <option value="Routine">{displayEnum("Routine")}</option>
                    </select>
                  </div>

                  <div className="form-group">
                    <label className="form-label" htmlFor="ml-submission">Submission Method</label>
                    <select id="ml-submission" className="form-select" value={form.ClaimSubmissionMethod}
                      onChange={e => set("ClaimSubmissionMethod", e.target.value)}>
                      <option value="Online">{displayEnum("Online")}</option>
                      <option value="Paper">{displayEnum("Paper")}</option>
                      <option value="Phone">{displayEnum("Phone")}</option>
                    </select>
                  </div>

                  <div className="form-group">
                    <label className="form-label" htmlFor="ml-cluster">Patient cohort (K-means cluster 0–3)</label>
                    <input id="ml-cluster" className="form-input" type="number" min={0} max={3}
                      value={Number.isFinite(form.Cluster) ? form.Cluster : ""}
                      onChange={e => set("Cluster", e.currentTarget.valueAsNumber)}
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
                    {loading ? <><span className="spinner" /> Predicting…</> : user ? <>📊 Run {model} Prediction</> : <>🔒 Sign in to run {model}</>}
                  </button>
                  <button
                    type="button"
                    className="btn-secondary"
                    onClick={handleCompareAll}
                    disabled={loading || !user}
                  >
                    ⚡ Compare All 6 Models Concurrently
                  </button>
                </div>
              <IndiaClaimDetails id="ml-metadata" value={metadata} onChange={value => { resetAssessment(); setMetadata(value) } } />
          </form>
            </div>

            {/* Multi-Model Comparison Result */}
            {multiResults && (
              <div className="result-panel">
                <InputWarnings warnings={warnings} />
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
                  <div>
                    <div style={{ fontSize: "1.05rem", fontWeight: 700, color: "var(--text-primary)" }}>
                      Simultaneous 6-Model Verification Matrix
                    </div>
              <p className="form-help">{compareTiming}</p>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                      Six classical classifiers share one preprocessing pass over the frozen 29-feature baseline.
                    </div>
                  </div>
                  <div style={{ textAlign: "right" }}>
                    <div style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>Consensus Risk</div>
                    <div style={{ fontSize: "1.1rem", fontWeight: 800, color: (multiResults.reduce((acc, r) => acc + r.score, 0) / multiResults.length) >= 0.5 ? "#f87171" : "#4ade80" }}>
                      {formatPercentPoints(((multiResults.reduce((acc, r) => acc + r.score, 0) / multiResults.length) * 100), 1)}
                    </div>
                  </div>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))", gap: "0.75rem" }}>
                  {multiResults.map(r => {
                    const isFlagged = r.score >= 0.5 || r.verdict === "Fraud"
                    return (
                      <div key={r.model} style={{ background: "var(--bg)", border: "1px solid var(--border)", borderRadius: "var(--radius-sm)", padding: "0.75rem" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.3rem" }}>
                          <span style={{ fontSize: "0.8rem", fontWeight: 700 }}>{r.model}</span>
                          <span style={{ fontSize: "0.65rem", padding: "0.1rem 0.35rem", borderRadius: "3px", background: isFlagged ? "#fee2e2" : "#dcfce7", color: isFlagged ? "#991b1b" : "#166534", fontWeight: 600 }}>
                            {r.verdict}
                          </span>
                        </div>
                        <div style={{ fontSize: "1.2rem", fontWeight: 800, color: isFlagged ? "#ef4444" : "#10b981", margin: "0.2rem 0" }}>
                          {formatPercentPoints((r.score * 100), 1)}
                        </div>
                        <div className="score-bar-track" style={{ height: "4px", margin: "0.3rem 0" }}>
                          <div
                            className={`score-bar-fill ${isFlagged ? "score-bar-danger" : "score-bar-safe"}`}
                            style={{ width: `${Math.min(100, r.score * 100)}%` }}
                          />
                        </div>
                        <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.65rem", color: "var(--text-muted)" }}>
                          <span>{r.latency_ms} ms</span>
                          <span>{r.is_calibrated ? "Calibrated" : "Uncalibrated"}</span>
                        </div>
                      </div>
                    )
                  })}
                </div>
              </div>
            )}

            {/* Single Result */}
            {result ? (
              <div className="result-panel">
                <InputWarnings warnings={warnings} />
                <div className="result-verdict">
                  <div className={`verdict-icon ${isFraud ? "verdict-fraud" : "verdict-legit"}`}>
                    {isFraud ? "🚨" : "✅"}
                  </div>
                  <div>
                    <div className="verdict-label">{result.model} Verdict</div>
                    <div className={`verdict-value ${isFraud ? "verdict-fraud-text" : "verdict-legit-text"}`}>
                      {isFraud ? "Flag for Review" : "Legitimate"}
                    </div>
                  </div>
                </div>

                <div className="score-bar-wrap">
                  <div className="score-bar-label">
                    <span>Fraud Score</span>
                    <span>{formatPercentPoints((result.score * 100), 1)}</span>
                  </div>
                  <div className="score-bar-track">
                    <div className={`score-bar-fill ${isFraud ? "score-bar-danger" : "score-bar-safe"}`}
                      style={{ width: `${result.score * 100}%` }} />
                  </div>
                </div>

                <div className="result-meta">
                  <div className="result-meta-row">
                    <span className="result-meta-key">Model</span>
                    <span className="result-meta-value">{result.model}</span>
                  </div>
                  <div className="result-meta-row">
                    <span className="result-meta-key">Scenario</span>
                    <span className="result-meta-value">{result.scenario}</span>
                  </div>
                  <div className="result-meta-row">
                    <span className="result-meta-key">Threshold</span>
                    <span className="result-meta-value">{result.threshold}</span>
                  </div>
                  <div className="result-meta-row">
                    <span className="result-meta-key">Features</span>
                    <span className="result-meta-value">{result.feature_count}</span>
                  </div>
                </div>

                {result.note && (
                  <div className="notice notice-info" style={{ marginTop: "1rem" }}>
                    <span>ℹ️</span><span style={{ fontSize: "0.8rem" }}>{result.note}</span>
                  </div>
                )}
              </div>
            ) : !multiResults ? (
              <div className="result-panel placeholder-center">
                <div className="placeholder-icon">📊</div>
                <div className="placeholder-title">Awaiting prediction</div>
                <div className="placeholder-text">Select a model, fill the form, and click Predict or Compare All.</div>
              </div>
            ) : null}
          </div>
        </>
      )}

      {tab === "results" && mlData && (
        <>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Model</th>
                  <th>Val Acc</th>
                  <th>Val F1</th>
                  <th>Val PR-AUC</th>
                  <th>Test Acc</th>
                  <th>Test Precision</th>
                  <th>Test Recall</th>
                  <th>Test F1</th>
                  <th>Test PR-AUC</th>
                </tr>
              </thead>
              <tbody>
                {mlData.map(row => (
                  <tr key={row.Model}>
                    <td>{row.Model}</td>
                    <td>{formatPercentPoints((row.Val_Accuracy * 100), 2)}</td>
                    <td>{formatPercentPoints((row.Val_F1 * 100), 2)}</td>
                    <td>{formatPercentPoints((row.Val_PR_AUC * 100), 2)}</td>
                    <td>{formatPercentPoints((row.Test_Accuracy * 100), 2)}</td>
                    <td>{formatPercentPoints((row.Test_Precision * 100), 2)}</td>
                    <td>{formatPercentPoints((row.Test_Recall * 100), 2)}</td>
                    <td className={row.Test_F1 >= 0.987 ? "best-cell" : ""}>{formatPercentPoints((row.Test_F1 * 100), 2)}</td>
                    <td className={row.Test_PR_AUC >= 0.99 ? "best-cell" : ""}>{formatPercentPoints((row.Test_PR_AUC * 100), 2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div style={{ marginTop: "1rem", fontSize: "0.8rem", color: "var(--text-muted)" }}>
            ✦ Green = best values in column · Read from Approch-1/evaluation/model_results.json · Models: {mlData.map(row => row.Model).join(", ")}
          </div>
        </>
      )}

      {tab === "results" && !mlData && (
        <div className="notice notice-info">
          <span>ℹ️</span><span>{metricsError ? `Metrics could not be loaded (${metricsError}). ` : ""}Start the Node.js backend to load live metrics.</span>
        </div>
      )}
    </div>
  )
}
