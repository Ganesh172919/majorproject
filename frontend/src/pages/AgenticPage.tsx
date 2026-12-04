import { apiFetch as fetch } from "../lib/api"
import { IndiaClaimDetails, type IndiaMetadata } from "../components/IndiaClaimDetails"
import { displayEnum } from "../lib/enums"
import { usePlatformConfig, type InputWarning } from '../lib/platform'
import { formatMoney, modelClaimToInr, formatFixed, formatPercentPoints, formatTime } from "../lib/format"
import { MoneyInput } from '../components/MoneyInput'
import { InputWarnings } from '../components/InputWarnings'
import React, { useState, useRef } from "react"
import type { AgenticResponse } from "../types"
import { useAuth } from "../lib/auth"
import { SignInRequired } from "../components/AuthPanel"
import { EvidenceInvestigation } from '../components/EvidenceInvestigation'
import { verifyEvidenceProof } from '../lib/evidence'
import { apiErrorMessage } from '../lib/api'

const AGENTS = [
  { id: "agent-001", key: "ingestion", role: "Ingestion", desc: "Normalises the claim fields the agents read" },
  { id: "agent-002", key: "validation", role: "Validation", desc: "Flags unknown categories and zero income" },
  { id: "agent-003", key: "risk-scorer", role: "Risk Scorer", desc: "Additive study-rule screening" },
  { id: "agent-004", key: "xai-explainer", role: "XAI Explainer", desc: "Exact per-rule contribution to the score" },
  { id: "agent-005", key: "decision-policy", role: "Decision", desc: "0.5 threshold and human-review route" },
  { id: "agent-006", key: "audit", role: "Audit", desc: "Chain-of-custody audit id" },
]

const PRESETS = [
  {
    name: "Routine Cardiology Checkup",
    badge: "Low-amount study example",
    amount: "380",
    age: "42",
    income: "62000",
    type: "Routine",
    specialty: "Cardiology",
    cluster: "1",
    method: "Online",
    date: "2024-04-12",
  },
  {
    name: "High-Value Inpatient Surgery",
    badge: "High-amount study example",
    amount: "18500",
    age: "58",
    income: "45000",
    type: "Inpatient",
    specialty: "Cardiology",
    cluster: "1",
    method: "Online",
    date: "2024-03-15",
  },
  {
    name: "Adult Under Pediatrics",
    badge: "Age-specialty study rule",
    amount: "4500",
    age: "34",
    income: "52000",
    type: "Routine",
    specialty: "Pediatrics",
    cluster: "2",
    method: "Paper",
    date: "2024-05-20",
  },
  {
    name: "Emergency Low-Income Spike",
    badge: "Income-ratio study signal",
    amount: "14000",
    age: "29",
    income: "32000",
    type: "Emergency",
    specialty: "General Practice",
    cluster: "3",
    method: "Online",
    date: "2024-06-10",
  },
]

const INITIAL_FORM = {
  claim_amount: "5000",
  patient_age: "45",
  patient_income: "60000",
  claim_type: "Routine",
  provider_specialty: "Cardiology",
  cluster: "1",
  submission_method: "Online",
  claim_date: "2024-03-15",
  patient_gender: "F",
  patient_marital_status: "Married",
  patient_employment_status: "Employed",
}

export function AgenticPage() {
  const { inr_per_model_unit: rate } = usePlatformConfig()
  const requestRevision = useRef(0)
  const [warnings, setWarnings] = useState<InputWarning[]>([])
  const [metadata, setMetadata] = useState<IndiaMetadata>({})
  const [pipelineMode, setPipelineMode] = useState<"standard" | "agentk" | "evidence">("agentk")
  const [majorResult,setMajorResult] = useState<any | null>(null)
  const [form, setForm] = useState(() => modelClaimToInr(INITIAL_FORM, rate))
  const [result, setResult] = useState<AgenticResponse | null>(null)
  const [agentKResult, setAgentKResult] = useState<any | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const { user } = useAuth()

  const resetAssessment = () => {
    requestRevision.current += 1
    setResult(null); setWarnings([]); setError(null); setLoading(false)
    setAgentKResult(null)
    setMajorResult(null)
  }

  const set = (k: keyof typeof INITIAL_FORM, v: string) => { resetAssessment(); setForm(f => ({ ...f, [k]: v })) }

  const applyPreset = (p: typeof PRESETS[number]) => {
    resetAssessment(); setMetadata({})
    setForm(f => ({
      ...f,
      claim_amount: String(Number(p.amount) * rate),
      patient_age: p.age,
      patient_income: String(Number(p.income) * rate),
      claim_type: p.type,
      provider_specialty: p.specialty,
      cluster: p.cluster,
      submission_method: p.method,
      claim_date: p.date,
    }))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const ticket = ++requestRevision.current
    setLoading(true)
    setError(null)
    setResult(null)
    setAgentKResult(null)
    setMajorResult(null)

    try {
      if (pipelineMode === 'evidence') {
        const res=await fetch('/api/agentic/evidence',{method:'POST',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({india_metadata:metadata,ClaimAmount:Number(form.claim_amount),PatientIncome:Number(form.patient_income),
            PatientAge:Number(form.patient_age),PatientGender:form.patient_gender,PatientMaritalStatus:form.patient_marital_status,
            PatientEmploymentStatus:form.patient_employment_status,ProviderSpecialty:form.provider_specialty,
            ClaimType:form.claim_type,ClaimSubmissionMethod:form.submission_method,ClaimDate:form.claim_date})})
        const data=await res.json()
        if (ticket!==requestRevision.current) return
        if (!res.ok) {setError(apiErrorMessage(data,'Required evidence is unavailable. No recommendation was produced.'));return}
        const valid=await verifyEvidenceProof(data)
        if (ticket!==requestRevision.current) return
        if (!valid) {setError('The investigation content failed its integrity check. No result is displayed.');return}
        setWarnings(data.input_warnings ?? []);setMajorResult(data)
      } else if (pipelineMode === "standard") {
        const res = await fetch("/agentic/predict", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            india_metadata: metadata,
            claim_amount: parseFloat(form.claim_amount),
            patient_age: parseFloat(form.patient_age),
            patient_income: parseFloat(form.patient_income),
            claim_type: form.claim_type,
            provider_specialty: form.provider_specialty,
            cluster: parseFloat(form.cluster),
            submission_method: form.submission_method,
          }),
        })
        const data = await res.json()
      if (ticket !== requestRevision.current) throw new Error("Assessment inputs changed")
        if (!res.ok) {
          const detail = Array.isArray(data?.detail?.detail)
            ? data.detail.detail.map((d: any) => `${(d.loc || []).slice(1).join(".")}: ${d.msg}`).join("; ")
            : typeof data?.detail === "string" ? data.detail : ""
          setError(res.status === 401 ? "Sign in to run the agents." : `${data?.error ?? "Agent pipeline failed"}${detail ? ` — ${detail}` : ""}`)
          return
        }
        setWarnings(data.input_warnings ?? []); setResult(data)
      } else {
        // Agent K Autonomous Deep-Dive Investigation via Node Gateway
        const res = await fetch("/api/agentic/investigate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            india_metadata: metadata,
            PatientAge: parseFloat(form.patient_age),
            PatientGender: form.patient_gender,
            PatientIncome: parseFloat(form.patient_income),
            PatientMaritalStatus: form.patient_marital_status,
            PatientEmploymentStatus: form.patient_employment_status,
            ProviderSpecialty: form.provider_specialty,
            ClaimType: form.claim_type,
            ClaimSubmissionMethod: form.submission_method,
            ClaimAmount: parseFloat(form.claim_amount),
            ClaimDate: form.claim_date,
            Cluster: parseFloat(form.cluster),
          }),
        })
        const data = await res.json()
      if (ticket !== requestRevision.current) throw new Error("Assessment inputs changed")
        if (!res.ok) {
          setError(res.status === 401 ? "Sign in to run Agent K autonomous investigation." : (data?.error ?? "Agent K investigation failed."))
          return
        }
        setWarnings(data.input_warnings ?? []); setAgentKResult(data)
      }
    } catch {
      if (ticket !== requestRevision.current) return
      setError("Cannot reach agentic API. Make sure the Node.js backend is running on port 3000.")
    } finally {
      if (ticket === requestRevision.current) setLoading(false)
    }
  }

  const isStandardFraud = result?.prediction === "Fraud"
  const inv = agentKResult?.investigation
  const isAgentKFraud = inv?.agentic_verdict === "FRAUD" || (inv?.agentic_risk_pct ?? 0) >= 50

  return (
    <div>
      <div className="section-heading">
        <div className="section-heading-icon">🤖</div>
        <div>
          <h2>Agentic AI — Bounded Investigation and XAI</h2>
          <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginTop: "0.2rem" }}>
            Approach 3 · IIIT Dharwad · Lead: B. Varshith (23BDS011)
          </div>
        </div>
      </div>

      <p className="page-description">
        Choose between the <strong>6-Agent Sequential Orchestration Pipeline</strong> (Ingestion → Validation → Risk Scorer → XAI → Decision Policy → Audit) and <strong>Agent K Autonomous Deep-Dive</strong> (7 Diagnostic Tools, Reflective Counterfactuals, Training-only KNN Similar Claims, and Dossier Generation).
      </p>
      <p className="page-description">Major Project extension: the evidence-verified investigator checks model arithmetic, source references and displayed counterfactual changes before handing the claim to a human reviewer. It uses fixed local tools and makes no LLM call.</p>

      {/* Mode Selector */}
      <div className="inner-tabs" style={{ marginBottom: "1.25rem" }}>
        <button className={`inner-tab ${pipelineMode==='evidence'?'active':''}`} onClick={()=>{resetAssessment();setPipelineMode('evidence')}}>
          🧭 Evidence-Verified Investigator
        </button>
        <button
          className={`inner-tab ${pipelineMode === "agentk" ? "active" : ""}`}
          onClick={() => { resetAssessment(); setPipelineMode("agentk"); }}
        >
          🔬 Agent K Autonomous Deep-Dive (7 Tools + Counterfactuals)
        </button>
        <button
          className={`inner-tab ${pipelineMode === "standard" ? "active" : ""}`}
          onClick={() => { resetAssessment(); setPipelineMode("standard"); }}
        >
          ⚡ Standard 6-Agent Pipeline (FastAPI)
        </button>
      </div>

      {/* Quick Presets */}
      <div className="card" style={{ marginBottom: "1.25rem" }}>
        <div style={{ fontSize: "0.8rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "0.6rem" }}>
          Study Intake Presets (1-Click Test Scenarios)
        </div>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          {PRESETS.map((p, i) => (
            <button
              key={i}
              type="button"
              className="btn-secondary"
              style={{ fontSize: "0.8rem", padding: "0.4rem 0.75rem" }}
              onClick={() => applyPreset(p)}
            >
              <strong>{p.name}</strong> ({formatMoney(Number(p.amount) * rate)})
              <span style={{ fontSize: "0.7rem", opacity: 0.8, marginLeft: "0.3rem" }}>· {p.badge}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Standard Agent Pipeline Overview Banner */}
      {pipelineMode === "standard" && (
        <div className="card" style={{ marginBottom: "1.5rem" }}>
          <div style={{ fontSize: "0.8rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "1rem" }}>
            6-Agent Execution Chain {result ? "· Completed Run" : "· Standby"}
          </div>
          <div className="agent-pipeline">
            {AGENTS.map((a, i) => {
              const ran = result?.audit_trail.find(entry => entry.agent === a.key)
              return (
                <div key={a.id} className={`agent-step ${ran ? "active" : ""}`} style={{ animationDelay: `${i * 60}ms` }}>
                  <div className={`step-dot ${ran ? "step-dot-active" : ""}`} />
                  <div className="step-role">{a.role}</div>
                  <div style={{ fontSize: "0.78rem", color: "var(--text-secondary)", flex: 2 }}>{a.desc}</div>
                  <div className="step-id">{ran ? `${ran.status}${typeof ran.latency_ms === "number" ? ` · ${formatFixed(ran.latency_ms, 2)} ms` : ""}` : a.id}</div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {!user && <SignInRequired action="run the autonomous agent pipeline" />}

      <div className="predict-layout">
        {/* Form */}
        <div className="card">
          <form onSubmit={handleSubmit}>
            <div className="form-grid">
              <div className="form-group">
                <label className="form-label" htmlFor="ag-claim-amount">Claim amount (₹)</label>
                <MoneyInput id="ag-claim-amount" value={parseFloat(form.claim_amount)} onChange={value => set("claim_amount", Number.isFinite(value) ? String(value) : "")} />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ag-patient-age">Patient Age</label>
                <input id="ag-patient-age" className="form-input" type="number" min={0} max={120}
                  value={form.patient_age}
                  onChange={e => set("patient_age", e.target.value)}
                  required />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ag-income">Patient annual income (₹)</label>
                <MoneyInput id="ag-income" value={parseFloat(form.patient_income)} onChange={value => set("patient_income", Number.isFinite(value) ? String(value) : "")} />
              </div>

              {pipelineMode!=='evidence' && <div className="form-group">
                <label className="form-label" htmlFor="ag-cluster">Patient cohort (K-means cluster 0–3)</label>
                <input id="ag-cluster" className="form-input" type="number" min={0} max={3}
                  value={form.cluster}
                  onChange={e => set("cluster", e.target.value)}
                  required />
              </div>}

              <div className="form-group">
                <label className="form-label" htmlFor="ag-claim-type">Claim Type</label>
                <select id="ag-claim-type" className="form-select" value={form.claim_type}
                  onChange={e => set("claim_type", e.target.value)}>
                  <option value="Emergency">Emergency</option>
                  <option value="Inpatient">{displayEnum("Inpatient")}</option>
                  <option value="Outpatient">{displayEnum("Outpatient")}</option>
                  <option value="Routine">{displayEnum("Routine")}</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ag-specialty">Provider Specialty</label>
                <select id="ag-specialty" className="form-select" value={form.provider_specialty}
                  onChange={e => set("provider_specialty", e.target.value)}>
                  <option value="Cardiology">Cardiology</option>
                  <option value="General Practice">{displayEnum("General Practice")}</option>
                  <option value="Neurology">Neurology</option>
                  <option value="Orthopedics">{displayEnum("Orthopedics")}</option>
                  <option value="Pediatrics">{displayEnum("Pediatrics")}</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ag-submission">Submission Method</label>
                <select id="ag-submission" className="form-select" value={form.submission_method}
                  onChange={e => set("submission_method", e.target.value)}>
                  <option value="Online">{displayEnum("Online")}</option>
                  <option value="Paper">{displayEnum("Paper")}</option>
                  <option value="Phone">{displayEnum("Phone")}</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ag-gender">Patient Gender</label>
                <select id="ag-gender" className="form-select" value={form.patient_gender}
                  onChange={e => set("patient_gender", e.target.value)}>
                  <option value="F">Female</option>
                  <option value="M">Male</option>
                </select>
              </div>
              {pipelineMode!=='standard' && <>
                <div className="form-group"><label className="form-label" htmlFor="ag-date">Service date</label>
                  <input id="ag-date" type="date" className="form-input" required value={form.claim_date} onChange={e=>set('claim_date',e.target.value)} /></div>
                <div className="form-group"><label className="form-label" htmlFor="ag-marital">Marital status</label>
                  <select id="ag-marital" className="form-select" value={form.patient_marital_status} onChange={e=>set('patient_marital_status',e.target.value)}>
                    {['Divorced','Married','Single','Widowed'].map(v=><option key={v}>{v}</option>)}</select></div>
                <div className="form-group"><label className="form-label" htmlFor="ag-employment">Employment status</label>
                  <select id="ag-employment" className="form-select" value={form.patient_employment_status} onChange={e=>set('patient_employment_status',e.target.value)}>
                    {['Employed','Retired','Student','Unemployed'].map(v=><option key={v}>{v}</option>)}</select></div>
              </>}
            </div>

            {error && (
              <div className="notice notice-error" style={{ marginTop: "1rem" }}>
                <span>⚠️</span><span>{error}</span>
              </div>
            )}

            <button className="btn-primary" type="submit" disabled={loading || !user} style={{ marginTop: "1rem" }}>
              {loading ? (
                <><span className="spinner" /> Running Investigation…</>
              ) : user ? (
                pipelineMode === 'evidence' ? '🧭 Run Evidence-Verified Investigation' : pipelineMode === "agentk" ? "🔬 Run Agent K Autonomous Investigation" : "🤖 Run 6-Agent Pipeline"
              ) : (
                "🔒 Sign in to run agents"
              )}
            </button>
          <IndiaClaimDetails id="ag-metadata" value={metadata} onChange={value => { resetAssessment(); setMetadata(value) } } />
          </form>
        </div>

        {pipelineMode==='evidence' && <div><InputWarnings warnings={warnings} />{majorResult ? <EvidenceInvestigation data={majorResult} />
          : <div className="result-panel placeholder-center"><div className="placeholder-icon">🧭</div><div className="placeholder-title">Awaiting verified evidence</div>
            <p>Collect trained-model evidence, verify TreeSHAP and uncertainty, plan bounded rechecks, then produce a source-linked human-review rationale.</p></div>}</div>}

        {/* ── Mode 1 Results: Standard 6-Agent Pipeline ───────────────── */}
        {pipelineMode === "standard" && (
          result ? (
            <div className="result-panel">
                <InputWarnings warnings={warnings} />
              <div className="result-verdict">
                <div className={`verdict-icon ${isStandardFraud ? "verdict-fraud" : "verdict-legit"}`}>
                  {isStandardFraud ? "🚨" : "✅"}
                </div>
                <div>
                  <div className="verdict-label">Study-rule classification</div>
                  <div className={`verdict-value ${isStandardFraud ? "verdict-fraud-text" : "verdict-legit-text"}`}>
                    {result.prediction}
                  </div>
                </div>
              </div>

              <div className="score-bar-wrap">
                <div className="score-bar-label">
                  <span>Study-rule score (uncalibrated)</span>
                  <span>{formatPercentPoints((result.fraud_score * 100), 1)}</span>
                </div>
                <div className="score-bar-track">
                  <div className={`score-bar-fill ${isStandardFraud ? "score-bar-danger" : "score-bar-safe"}`}
                    style={{ width: `${result.fraud_score * 100}%` }} />
                </div>
              </div>

              <div className="result-meta" style={{ marginBottom: "1rem" }}>
                <div className="result-meta-row">
                  <span className="result-meta-key">Model</span>
                  <span className="result-meta-value">{result.model_name}</span>
                </div>
                <div className="result-meta-row">
                  <span className="result-meta-key">Agent ID</span>
                  <span className="result-meta-value">{result.agent_id}</span>
                </div>
                <div className="result-meta-row">
                  <span className="result-meta-key">Features</span>
                  <span className="result-meta-value">{result.feature_count}</span>
                </div>
              </div>

              <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "0.5rem" }}>
                Audit Trail
              </div>
              <ol className="stage-list">
                {result.audit_trail.map((entry, i) => {
                  const contributions = entry.details?.rule_contributions as Array<{ rule: string; severity: string; contribution: number }> | undefined
                  const rules = entry.details?.rules_triggered as Array<{ rule: string; severity: string; detail: string }> | undefined
                  return (
                    <li key={i} className="stage-item">
                      <header>
                        <span>{i + 1}. {entry.agent}</span>
                        <span>{entry.status}{typeof entry.latency_ms === "number" ? ` · ${formatFixed(entry.latency_ms, 3)} ms` : ""} · {formatTime(entry.timestamp)}</span>
                      </header>
                      {typeof entry.score === "number" && <div>Rule score: {formatPercentPoints((entry.score * 100), 1)}</div>}
                      {rules && (rules.length ? <ul>{rules.map(r => <li key={r.rule}><strong>{r.rule}</strong> ({r.severity}): {r.detail}</li>)}</ul> : <div>No rule triggered.</div>)}
                      {contributions && (contributions.length
                        ? <ul>{contributions.map(c => <li key={c.rule}>{c.rule}: +{formatFixed((c.contribution * 100), 1)} pts</li>)}</ul>
                        : <div>Score is the 5% base rate; no rule added risk.</div>)}
                      {entry.details?.review_route && <div>Review route: <strong>{displayEnum(String(entry.details.review_route))}</strong></div>}
                      {entry.details?.warnings?.length > 0 && <div>Warnings: {entry.details.warnings.join("; ")}</div>}
                    </li>
                  )
                })}
              </ol>
              {result.served_by && <p className="approach-desc" style={{ marginTop: "0.75rem" }}>Served by: {result.served_by === "approach3-service-8020" ? "Approach 3 FastAPI service" : "Node gateway fallback rules (standalone service unavailable)"}</p>}
            </div>
          ) : (
            <div className="result-panel placeholder-center">
              <div className="placeholder-icon">🤖</div>
              <div className="placeholder-title">Awaiting agent run</div>
              <div className="placeholder-text">Submit a claim to execute the 6-agent chain.</div>
            </div>
          )
        )}

        {/* ── Mode 2 Results: Agent K Autonomous Deep-Dive ────────────── */}
        {pipelineMode === "agentk" && (
          inv ? (
            <div className="result-panel">
                <InputWarnings warnings={warnings} />
              <div className="result-verdict">
                <div className={`verdict-icon ${isAgentKFraud ? "verdict-fraud" : "verdict-legit"}`}>
                  {isAgentKFraud ? "🚨" : "🛡️"}
                </div>
                <div>
                  <div className="verdict-label">Agent K study classification and review route</div>
                  <div className={`verdict-value ${isAgentKFraud ? "verdict-fraud-text" : "verdict-legit-text"}`}>
                    {inv.agentic_verdict} · {displayEnum(String(inv.review_route))}
                  </div>
                </div>
              </div>

              <div className="score-bar-wrap">
                <div className="score-bar-label">
                  <span>Fused model/rule score (uncalibrated)</span>
                  <span>{formatPercentPoints(inv.agentic_risk_pct, 1)}</span>
                </div>
                <div className="score-bar-track">
                  <div className={`score-bar-fill ${isAgentKFraud ? "score-bar-danger" : "score-bar-safe"}`}
                    style={{ width: `${inv.agentic_risk_pct ?? 0}%` }} />
                </div>
              </div>

              <div className="result-meta" style={{ marginBottom: "1rem" }}>
                <div className="result-meta-row">
                  <span className="result-meta-key">Deliberation</span>
                  <span className="result-meta-value">{inv.deliberation_status}</span>
                </div>
                <div className="result-meta-row">
                  <span className="result-meta-key">Tools Executed</span>
                  <span className="result-meta-value">{inv.agent_tools?.length ?? 0} Diagnostic Tools</span>
                </div>
                <div className="result-meta-row">
                  <span className="result-meta-key">Review Routing</span>
                  <span className="result-meta-value" style={{ fontWeight: 700, color: "var(--accent)" }}>
                    {displayEnum(inv.review_route)}
                  </span>
                </div>
              </div>

              {/* 7 Diagnostic Tools Trace */}
              <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "0.5rem" }}>
                Agent K Observational Trace (7 Tools)
              </div>
              <ol className="stage-list" style={{ marginBottom: "1rem" }}>
                {inv.agent_tools?.map((tool: any, idx: number) => (
                  <li key={idx} className="stage-item">
                    <header>
                      <span>Stage {tool.stage}: <code>{tool.tool}</code></span>
                      <span className="badge badge-legit" style={{ fontSize: "0.7rem", padding: "0.15rem 0.4rem" }}>
                        {tool.status} · {formatFixed(tool.latency_ms, 2)} ms
                      </span>
                    </header>
                    <div style={{ fontSize: "0.8rem", color: "var(--text-secondary)", marginTop: "0.2rem" }}>
                      {tool.summary}
                    </div>
                  </li>
                ))}
              </ol>

              {/* Reflective Counterfactual Analysis */}
              {inv.counterfactual?.ready && (
                <div className="card" style={{ background: "var(--surface-muted)", border: "1px solid var(--border)", marginBottom: "1rem" }}>
                  <div style={{ fontSize: "0.8rem", fontWeight: 700, color: "var(--accent)", marginBottom: "0.3rem" }}>
                    🔄 Counterfactual Amount Sensitivity
                  </div>
                  <div style={{ fontSize: "0.8rem", color: "var(--text-secondary)", lineHeight: "1.4" }}>
                    Peer Group: <strong>{inv.counterfactual.peer_group}</strong> (Median: {formatMoney(inv.counterfactual.peer_median_amount)})<br />
                    Submitted: {formatMoney(inv.counterfactual.submitted_amount)} → Risk Delta: {inv.counterfactual.delta_pct_points > 0 ? `+${inv.counterfactual.delta_pct_points}` : inv.counterfactual.delta_pct_points}%<br />
                    <em>{inv.counterfactual.interpretation}</em>
                  </div>
                </div>
              )}

              {/* Training KNN Similar Claims */}
              {inv.similar_claims?.neighbors?.length > 0 && (
                <div>
                  <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "0.4rem" }}>
                    Historical Similar Claims (Training KNN k={inv.similar_claims.k})
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.35rem" }}>
                    {inv.similar_claims.neighbors.slice(0, 3).map((n: any, i: number) => (
                      <div key={i} style={{ display: "flex", justifyContent: "space-between", fontSize: "0.78rem", padding: "0.4rem 0.6rem", background: "var(--surface-muted)", borderRadius: "var(--radius-sm)" }}>
                        <span>Training neighbor {i + 1} ({formatMoney(n.claim_amount)})</span>
                        <span style={{ fontWeight: 600, color: n.IsFraudulent ? "var(--danger)" : "var(--success)" }}>
                          {n.is_fraud === 1 ? "🚨 Fraud label" : "✅ Legitimate label"} (Similarity index: {Number.isFinite(n.similarity_pct) ? `${formatPercentPoints(n.similarity_pct, 1)}` : "unavailable"})
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="result-panel placeholder-center">
              <div className="placeholder-icon">🔬</div>
              <div className="placeholder-title">Awaiting Agent K Investigation</div>
              <div className="placeholder-text">Submit the claim to execute the 7-tool autonomous diagnostic graph.</div>
            </div>
          )
        )}
      </div>
    </div>
  )
}
