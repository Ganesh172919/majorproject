import { apiFetch as fetch } from "../lib/api"
import { IndiaClaimDetails, type IndiaMetadata } from "../components/IndiaClaimDetails"
import { displayEnum } from "../lib/enums"
import { usePlatformConfig, type InputWarning } from '../lib/platform'
import { formatMoney, modelClaimToInr, formatFixed, formatPercentPoints } from "../lib/format"
import { MoneyInput } from '../components/MoneyInput'
import { InputWarnings } from '../components/InputWarnings'
import { ReviewExplanation } from '../components/ReviewExplanation'
import { ModelSensitivity } from '../components/ModelSensitivity'
import {DecisionMethods} from '../components/DecisionMethods'
import { verifyDecisionResponse } from '../lib/decisionResponse'
import React, { useEffect, useState, useRef } from "react"
import { useAuth } from "../lib/auth"
import { SignInRequired } from "../components/AuthPanel"

interface DecisionModelsResponse {
  providers: Record<string, { label: string; configured: boolean; key_count: number; default_model: string; cooling_down: boolean }>
  openrouter_free_models: Array<{ id: string; name: string; context_length: number }>
  suggested_models: Record<string, string[]>
}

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
  decision_provider: string
  decision_model_id: string
  decision_focus: string
  decision_evidence_scope: string
}

const INITIAL_FORM: ClaimForm = {
  ClaimAmount: 24500,
  ClaimDate: "2024-06-15",
  PatientAge: 45,
  PatientGender: "F",
  ProviderSpecialty: "Cardiology",
  PatientIncome: 60000,
  PatientMaritalStatus: "Married",
  PatientEmploymentStatus: "Employed",
  ClaimType: "Inpatient",
  ClaimSubmissionMethod: "Online",
  Cluster: 1,
  decision_provider: "heuristic",
  decision_model_id: "",
  decision_focus: "screening",
  decision_evidence_scope: "quick",
}

export function DecisionPage() {
  const { inr_per_model_unit: rate } = usePlatformConfig()
  const requestRevision = useRef(0)
  const [warnings, setWarnings] = useState<InputWarning[]>([])
  const [metadata, setMetadata] = useState<IndiaMetadata>({})
  const [form, setForm] = useState<ClaimForm>(() => modelClaimToInr(INITIAL_FORM, rate))
  const [catalog, setCatalog] = useState<DecisionModelsResponse | null>(null)
  const [result, setResult] = useState<any | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const { user } = useAuth()
  useEffect(() => {
    requestRevision.current += 1
    setResult(null); setWarnings([]); setError(null); setLoading(false)
    setForm(modelClaimToInr(INITIAL_FORM, rate)); setMetadata({})
    return () => { requestRevision.current += 1 }
  }, [user?.username])

  useEffect(() => {
    fetch("/api/decision/models")
      .then(async (r) => {
        if (r.ok) {
          const data = await r.json()
          setCatalog(data)
        }
      })
      .catch(() => {})
  }, [])

  const resetAssessment = () => {
    requestRevision.current += 1
    setResult(null); setWarnings([]); setError(null); setLoading(false)
  }

  const set = <K extends keyof ClaimForm>(k: K, v: ClaimForm[K]) => { resetAssessment(); setForm((f) => ({ ...f, [k]: v })) }

  const loadPreset = (preset: "fraud" | "legit" | "pediatric") => {
    resetAssessment()
    if (preset === "fraud") {
      setForm((f) => ({
        ...f,
        ClaimAmount: 38500 * rate,
        PatientAge: 68,
        ProviderSpecialty: "Cardiology",
        PatientIncome: 42000 * rate,
        ClaimType: "Inpatient",
        Cluster: 1,
      }))
    } else if (preset === "legit") {
      setForm((f) => ({
        ...f,
        ClaimAmount: 380 * rate,
        PatientAge: 32,
        ProviderSpecialty: "General Practice",
        PatientIncome: 75000 * rate,
        ClaimType: "Routine",
        Cluster: 0,
      }))
    } else {
      setForm((f) => ({
        ...f,
        ClaimAmount: 8500 * rate,
        PatientAge: 72,
        ProviderSpecialty: "Pediatrics",
        PatientIncome: 30000 * rate,
        ClaimType: "Emergency",
        Cluster: 1,
      }))
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const ticket = ++requestRevision.current
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const res = await fetch("/api/decision/custom", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ ...form, india_metadata: metadata }),
      })
      const data = await res.json()
      if (ticket !== requestRevision.current) throw new Error("Assessment inputs changed")
      if (!res.ok) {
        if (res.status === 401) {
          setError("Sign in required to run the decision model.")
        } else {
          setError(typeof data.detail === "string" ? data.detail : data.error || "Check the claim fields and provider selection.")
        }
        return
      }
      if(!await verifyDecisionResponse(data,{...form},rate))throw new Error('Decision response failed request binding or model/policy consistency checks. No recommendation is displayed.')
      if(ticket!==requestRevision.current)return
      setWarnings(data.input_warnings ?? []); setResult({...data,submitted_claim:{...form}})
    } catch (cause) {
      if (ticket !== requestRevision.current) return
      setError(cause instanceof Error?cause.message:'Decision API is unavailable.')
    } finally {
      if (ticket === requestRevision.current) setLoading(false)
    }
  }

  const audit = result?.decision_audit
  const xai = result?.xai_explanation
  const mls = result?.ml_evaluations
  const telemetry = result?.telemetry
  const verdict = audit?.verdict || "PENDING"
  const isSiu = verdict === "ESCALATED_TO_SIU"
  const isApproved = verdict === "APPROVED"

  return (
    <div>
      <div className="section-heading">
        <div className="section-heading-icon">⚖️</div>
        <div>
          <h2>Decision Intelligence &amp; Claim Review Support</h2>
          <p className="page-description" style={{ margin: 0 }}>
            Six fitted model scores support a human review recommendation. Optional cloud explanations require current consent; local review remains available.
          </p>
        </div>
      </div>

      {/* Preset pills */}
      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1.25rem" }}>
        <span style={{ fontSize: "0.8rem", color: "var(--text-muted)", alignSelf: "center", marginRight: "0.25rem" }}>
          Quick Personas:
        </span>
        <button
          type="button"
          onClick={() => loadPreset("fraud")}
          style={{ background: "rgba(239, 68, 68, 0.15)", border: "1px solid rgba(239, 68, 68, 0.3)", color: "#fca5a5", padding: "0.3rem 0.75rem", borderRadius: "var(--radius-sm)", fontSize: "0.78rem", cursor: "pointer" }}
        >
          🚨 High-Risk Inpatient ({formatMoney(38500 * rate)})
        </button>
        <button
          type="button"
          onClick={() => loadPreset("legit")}
          style={{ background: "rgba(16, 185, 129, 0.15)", border: "1px solid rgba(16, 185, 129, 0.3)", color: "#6ee7b7", padding: "0.3rem 0.75rem", borderRadius: "var(--radius-sm)", fontSize: "0.78rem", cursor: "pointer" }}
        >
          ✅ Routine General Practice ({formatMoney(380 * rate)})
        </button>
        <button
          type="button"
          onClick={() => loadPreset("pediatric")}
          style={{ background: "rgba(245, 158, 11, 0.15)", border: "1px solid rgba(245, 158, 11, 0.3)", color: "#fde68a", padding: "0.3rem 0.75rem", borderRadius: "var(--radius-sm)", fontSize: "0.78rem", cursor: "pointer" }}
        >
          ⚠️ Specialty-Age Mismatch (Age 72 / Pediatrics)
        </button>
      </div>

      {!user && <SignInRequired action="run the Decision Model" />}
      <p className="notice">Prefilled personas are fictional controls. Replace every field with source-supported values before a research comparison. A provider's age, scheme total and publication date are not patient inputs. <a href="?tab=public-case">Audit the public case</a>.</p>

      <div className="predict-layout">
        {/* Form panel */}
        <div className="card">
          <form onSubmit={handleSubmit}>
            <div style={{ fontSize: "0.8rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "0.75rem" }}>
              1. Reasoning Engine Configuration
            </div>

            <div className="form-grid" style={{ marginBottom: "1rem" }}>
              <div className="form-group">
                <label className="form-label" htmlFor="dec-provider">Reasoning Provider</label>
                <select
                  id="dec-provider"
                  className="form-select"
                  value={form.decision_provider}
                  onChange={(e) => { resetAssessment(); setForm(current => ({...current, decision_provider: e.target.value, decision_model_id: ""})) }}
                >
                  <option value="openrouter">OpenRouter Decisions</option>
                  <option value="heuristic">Clinical Policy Engine (Local Heuristics)</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dec-model-id">Model ID / Name</label>
                <select
                  id="dec-model-id"
                  className="form-select"
                  value={form.decision_model_id}
                  disabled={form.decision_provider === "heuristic"}
                  onChange={(e) => set("decision_model_id", e.target.value)}
                >
                  <option value="">{form.decision_provider === "heuristic" ? "Local rules" : "Automatic"}</option>
                  {form.decision_provider === "openrouter" && (catalog?.openrouter_free_models || [
                    { id: "respan/span-01-lite:free", name: "Respan Span-01 Lite" },
                    { id: "parallel/decisions-fast:free", name: "Parallel Decisions Fast" },
                  ]).map((m) => (
                    <option key={m.id} value={m.id}>{m.name || m.id}</option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="dec-scope">Evidence</label>
                <select id="dec-scope" className="form-select" value={form.decision_evidence_scope}
                  onChange={event => set("decision_evidence_scope", event.target.value)}>
                  <option value="quick">ML scores and explanation</option>
                  <option value="investigation">ML, DL and Agent K</option>
                </select>
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="dec-focus">Review question</label>
                <select id="dec-focus" className="form-select" value={form.decision_focus}
                  onChange={event => set("decision_focus", event.target.value)}>
                  <option value="screening">Does this warrant review?</option>
                  <option value="disagreement">Do the models disagree?</option>
                  <option value="missing_evidence">Are the signals incomplete?</option>
                </select>
              </div>
            </div>

            <div style={{ fontSize: "0.8rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "0.75rem" }}>
              2. Clinical &amp; Financial Intake Fields
            </div>

            <div className="form-grid">
              <div className="form-group">
                <label className="form-label" htmlFor="dec-claim-amount">Claim amount (₹)</label>
                <MoneyInput id="dec-claim-amount" value={form.ClaimAmount} onChange={value => set("ClaimAmount", value)} />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dec-claim-date">Claim Date</label>
                <input
                  id="dec-claim-date"
                  className="form-input"
                  type="date"
                  value={form.ClaimDate}
                  onChange={(e) => set("ClaimDate", e.target.value)}
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dec-patient-age">Patient Age</label>
                <input
                  id="dec-patient-age"
                  className="form-input"
                  type="number"
                  min={0}
                  max={120}
                  value={Number.isFinite(form.PatientAge) ? form.PatientAge : ""}
                  onChange={(e) => set("PatientAge", e.currentTarget.valueAsNumber)}
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dec-income">Patient annual income (₹)</label>
                <MoneyInput id="dec-income" value={form.PatientIncome} onChange={value => set("PatientIncome", value)} />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dec-gender">Gender</label>
                <select
                  id="dec-gender"
                  className="form-select"
                  value={form.PatientGender}
                  onChange={(e) => set("PatientGender", e.target.value as any)}
                >
                  <option value="F">Female</option>
                  <option value="M">Male</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dec-specialty">Provider Specialty</label>
                <select
                  id="dec-specialty"
                  className="form-select"
                  value={form.ProviderSpecialty}
                  onChange={(e) => set("ProviderSpecialty", e.target.value)}
                >
                  <option value="Cardiology">Cardiology</option>
                  <option value="General Practice">{displayEnum("General Practice")}</option>
                  <option value="Neurology">Neurology</option>
                  <option value="Orthopedics">{displayEnum("Orthopedics")}</option>
                  <option value="Pediatrics">{displayEnum("Pediatrics")}</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dec-claim-type">Claim Type</label>
                <select
                  id="dec-claim-type"
                  className="form-select"
                  value={form.ClaimType}
                  onChange={(e) => set("ClaimType", e.target.value)}
                >
                  <option value="Emergency">Emergency</option>
                  <option value="Inpatient">{displayEnum("Inpatient")}</option>
                  <option value="Outpatient">{displayEnum("Outpatient")}</option>
                  <option value="Routine">{displayEnum("Routine")}</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dec-submission">Submission Method</label>
                <select
                  id="dec-submission"
                  className="form-select"
                  value={form.ClaimSubmissionMethod}
                  onChange={(e) => set("ClaimSubmissionMethod", e.target.value)}
                >
                  <option value="Online">{displayEnum("Online")}</option>
                  <option value="Paper">{displayEnum("Paper")}</option>
                  <option value="Phone">{displayEnum("Phone")}</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="dec-cluster">Patient cohort (K-means cluster 0–3)</label>
                <input
                  id="dec-cluster"
                  className="form-input"
                  type="number"
                  min={0}
                  max={3}
                  value={Number.isFinite(form.Cluster) ? form.Cluster : ""}
                  onChange={(e) => set("Cluster", e.currentTarget.valueAsNumber)}
                  required
                />
              </div>
              <div className="form-group"><label className="form-label" htmlFor="dec-marital">Patient marital status</label>
                <select id="dec-marital" className="form-select" value={form.PatientMaritalStatus} onChange={event=>set('PatientMaritalStatus',event.target.value)}>
                  {['Divorced','Married','Single','Widowed'].map(value=><option key={value}>{value}</option>)}
                </select></div>
              <div className="form-group"><label className="form-label" htmlFor="dec-employment">Patient employment status</label>
                <select id="dec-employment" className="form-select" value={form.PatientEmploymentStatus} onChange={event=>set('PatientEmploymentStatus',event.target.value)}>
                  {['Employed','Retired','Student','Unemployed'].map(value=><option key={value}>{value}</option>)}
                </select></div>
            </div>

            {error && (
              <div role="alert" className="notice notice-error" style={{ marginTop: "1rem" }}>
                <span>⚠️ {error}</span>
              </div>
            )}

            <button className="btn-primary" type="submit" disabled={loading || !user} style={{ marginTop: "1.25rem" }}>
              {loading ? (
                <>
                  <span className="spinner" /> Synthesizing Clinical Decision…
                </>
              ) : user ? (
                <>⚖️ Evaluate with Decision Model</>
              ) : (
                <>🔒 Sign in to run Decision Model</>
              )}
            </button>
          <IndiaClaimDetails id="dec-metadata" value={metadata} onChange={value => { resetAssessment(); setMetadata(value) } } />
          </form>
        </div>

        {/* Results panel */}
        {result ? (
          <div style={{ display: "grid", gap: "1rem" }}>
            {/* Verdict summary card */}
            <div className="result-panel">
                <InputWarnings warnings={warnings} />
              <div className="result-verdict">
                <div className={`verdict-icon ${isSiu ? "verdict-fraud" : isApproved ? "verdict-legit" : ""}`}>
                  {isSiu ? "🚨" : isApproved ? "✅" : "⚠️"}
                </div>
                <div>
                  <div className="verdict-label">Study review recommendation</div>
                  <div className={`verdict-value ${isSiu ? "verdict-fraud-text" : isApproved ? "verdict-legit-text" : ""}`}>
                    {isApproved ? "Routine human review" : isSiu ? "Specialist human review" : "Manual review"}
                  </div>
                </div>
              </div>
              <p className="page-description">Study policy code: {verdict}. This output does not approve payment or establish fraud.</p>

              <div className="result-meta" style={{ marginTop: "0.75rem" }}>
                <div className="result-meta-row">
                  <span className="result-meta-key">Engine / Source</span>
                  <span className="result-meta-value">{audit?.engine || audit?.decision_source || "Heuristic Engine"}</span>
                </div>
                <div className="result-meta-row">
                  <span className="result-meta-key">{audit?.confidence_kind === "policy_support_not_calibrated" ? "Rule support (uncalibrated)" : "Answer score (uncalibrated)"}</span>
                  <span className="result-meta-value">{formatPercentPoints(((audit?.confidence_score ?? 0.5) * 100), 1)}</span>
                </div>
                <div className="result-meta-row">
                  <span className="result-meta-key">Mean model score (uncalibrated)</span>
                  <span className="result-meta-value">{formatPercentPoints(((audit?.consensus_ml_risk ?? 0) * 100), 1)}</span>
                </div>
                <div className="result-meta-row">
                  <span className="result-meta-key">Total Latency</span>
                  <span className="result-meta-value">{formatFixed((telemetry?.total_latency_ms ?? 0), 1)} ms</span>
                </div>
              </div>

              {audit?.clinical_reasoning && (
                <div style={{ marginTop: "1rem", background: "var(--bg)", padding: "0.85rem", borderRadius: "var(--radius-sm)", border: "1px solid var(--border)" }}>
                  <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--text-primary)", marginBottom: "0.3rem" }}>
                    Study rationale and evidence:
                  </div>
                  <p style={{ margin: 0, fontSize: "0.78rem", color: "var(--text-secondary)", lineHeight: 1.5 }}>
                    {audit.clinical_reasoning}
                  </p>
                </div>
              )}

              {/* Flagged indicators */}
              {audit?.flagged_indicators && audit.flagged_indicators.length > 0 && (
                <div style={{ marginTop: "0.85rem" }}>
                  <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "#fca5a5", marginBottom: "0.3rem" }}>
                    Flagged Risk Indicators ({audit.flagged_indicators.length}):
                  </div>
                  <ul style={{ margin: 0, paddingLeft: "1.2rem", fontSize: "0.75rem", color: "var(--text-secondary)" }}>
                    {audit.flagged_indicators.map((ind: string, idx: number) => (
                      <li key={idx} style={{ marginBottom: "0.2rem" }}>{ind}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Recommended actions */}
              {audit?.recommended_actions && audit.recommended_actions.length > 0 && (
                <div style={{ marginTop: "0.85rem" }}>
                  <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "#93c5fd", marginBottom: "0.3rem" }}>
                    Recommended Next Actions:
                  </div>
                  <ul style={{ margin: 0, paddingLeft: "1.2rem", fontSize: "0.75rem", color: "var(--text-secondary)" }}>
                    {audit.recommended_actions.map((act: string, idx: number) => (
                      <li key={idx} style={{ marginBottom: "0.2rem" }}>{act}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            {xai&&<ModelSensitivity data={xai}/>}
            <DecisionMethods data={result.method_evidence}/>

            {/* Multi-model Probability Breakdown */}
            {mls && (
              <div className="card">
                <div style={{ fontSize: "0.85rem", fontWeight: 700, color: "var(--text-primary)", marginBottom: "0.75rem" }}>
                  Simultaneous 6-Model Verification Telemetry
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(130px, 1fr))", gap: "0.5rem" }}>
                  {Object.entries(mls).map(([mName, mVal]: [string, any]) => (
                    <div key={mName} style={{ background: "var(--bg)", border: "1px solid var(--border)", borderRadius: "var(--radius-sm)", padding: "0.5rem", textAlign: "center" }}>
                      <div style={{ fontSize: "0.7rem", color: "var(--text-muted)", fontWeight: 600 }}>{mName}</div>
                      <div style={{ fontSize: "0.95rem", fontWeight: 700, color: mVal.verdict === "Fraud" ? "#f87171" : "#4ade80", margin: "0.15rem 0" }}>
                        {formatPercentPoints((mVal.probability * 100), 1)}
                      </div>
                      <div style={{ fontSize: "0.65rem", color: "var(--text-secondary)" }}>{mVal.verdict} · {formatFixed(mVal.latency_ms, 1)}ms</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="result-panel placeholder-center">
            <div className="placeholder-icon">⚖️</div>
            <div className="placeholder-title">Awaiting Decision Model Synthesis</div>
            <div className="placeholder-text">Configure the reasoning provider, enter claim fields, and click Evaluate.</div>
          </div>
        )}
      </div>
      {result&&<ReviewExplanation claim={result.submitted_claim} decision={result.decision_audit} source="submitted_form"/>}
    </div>
  )
}
