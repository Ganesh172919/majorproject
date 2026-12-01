import React, { useState } from "react"
import type { AgenticResponse } from "../types"
import { useAuth } from "../lib/auth"
import { SignInRequired } from "../components/AuthPanel"

const AGENTS = [
  { id: "agent-001", key: "ingestion", role: "Ingestion", desc: "Normalises the claim fields the agents read" },
  { id: "agent-002", key: "validation", role: "Validation", desc: "Flags unknown categories and zero income" },
  { id: "agent-003", key: "risk-scorer", role: "Risk Scorer", desc: "Additive clinical/financial rulebook" },
  { id: "agent-004", key: "xai-explainer", role: "XAI Explainer", desc: "Exact per-rule contribution to the score" },
  { id: "agent-005", key: "decision-policy", role: "Decision", desc: "0.5 threshold and human-review route" },
  { id: "agent-006", key: "audit", role: "Audit", desc: "Chain-of-custody audit id" },
]

const PRESETS = [
  {
    name: "Routine Cardiology Checkup",
    badge: "Legitimate Baseline",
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
    badge: "Severe Risk Outlier",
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
    badge: "Clinical Discrepancy",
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
    badge: "Income Ratio Anomaly",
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
  const [pipelineMode, setPipelineMode] = useState<"standard" | "agentk">("agentk")
  const [form, setForm] = useState(INITIAL_FORM)
  const [result, setResult] = useState<AgenticResponse | null>(null)
  const [agentKResult, setAgentKResult] = useState<any | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const { user } = useAuth()

  const set = (k: keyof typeof INITIAL_FORM, v: string) =>
    setForm(f => ({ ...f, [k]: v }))

  const applyPreset = (p: typeof PRESETS[number]) => {
    setForm(f => ({
      ...f,
      claim_amount: p.amount,
      patient_age: p.age,
      patient_income: p.income,
      claim_type: p.type,
      provider_specialty: p.specialty,
      cluster: p.cluster,
      submission_method: p.method,
      claim_date: p.date,
    }))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    setResult(null)
    setAgentKResult(null)

    try {
      if (pipelineMode === "standard") {
        const res = await fetch("/agentic/predict", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            claim_amount: parseFloat(form.claim_amount),
            patient_age: parseInt(form.patient_age),
            patient_income: parseFloat(form.patient_income),
            claim_type: form.claim_type,
            provider_specialty: form.provider_specialty,
            cluster: parseInt(form.cluster),
            submission_method: form.submission_method,
          }),
        })
        const data = await res.json()
        if (!res.ok) {
          const detail = Array.isArray(data?.detail?.detail)
            ? data.detail.detail.map((d: any) => `${(d.loc || []).slice(1).join(".")}: ${d.msg}`).join("; ")
            : typeof data?.detail === "string" ? data.detail : ""
          setError(res.status === 401 ? "Sign in to run the agents." : `${data?.error ?? "Agent pipeline failed"}${detail ? ` — ${detail}` : ""}`)
          return
        }
        setResult(data)
      } else {
        // Agent K Autonomous Deep-Dive Investigation via Node Gateway
        const res = await fetch("/api/agentic/investigate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            PatientAge: parseInt(form.patient_age),
            PatientGender: form.patient_gender,
            PatientIncome: parseFloat(form.patient_income),
            PatientMaritalStatus: form.patient_marital_status,
            PatientEmploymentStatus: form.patient_employment_status,
            ProviderSpecialty: form.provider_specialty,
            ClaimType: form.claim_type,
            ClaimSubmissionMethod: form.submission_method,
            ClaimAmount: parseFloat(form.claim_amount),
            ClaimDate: form.claim_date,
            Cluster: parseInt(form.cluster),
          }),
        })
        const data = await res.json()
        if (!res.ok) {
          setError(res.status === 401 ? "Sign in to run Agent K autonomous investigation." : (data?.error ?? "Agent K investigation failed."))
          return
        }
        setAgentKResult(data)
      }
    } catch {
      setError("Cannot reach agentic API. Make sure the Node.js backend is running on port 3000.")
    } finally {
      setLoading(false)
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
          <h2>Agentic AI — Autonomous Multi-Agent Reasoning Graph</h2>
          <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginTop: "0.2rem" }}>
            Approach 3 · IIIT Dharwad · Lead: B. Varshith (23BDS011)
          </div>
        </div>
      </div>

      <p className="page-description">
        Choose between the <strong>6-Agent Sequential Orchestration Pipeline</strong> (Ingestion → Validation → Risk Scorer → XAI → Decision Policy → Audit) and <strong>Agent K Autonomous Deep-Dive</strong> (7 Diagnostic Tools, Reflective Counterfactuals, Training-only KNN Similar Claims, and Dossier Generation).
      </p>

      {/* Mode Selector */}
      <div className="inner-tabs" style={{ marginBottom: "1.25rem" }}>
        <button
          className={`inner-tab ${pipelineMode === "agentk" ? "active" : ""}`}
          onClick={() => { setPipelineMode("agentk"); setError(null); }}
        >
          🔬 Agent K Autonomous Deep-Dive (7 Tools + Counterfactuals)
        </button>
        <button
          className={`inner-tab ${pipelineMode === "standard" ? "active" : ""}`}
          onClick={() => { setPipelineMode("standard"); setError(null); }}
        >
          ⚡ Standard 6-Agent Pipeline (FastAPI :8020)
        </button>
      </div>

      {/* Quick Presets */}
      <div className="card" style={{ marginBottom: "1.25rem" }}>
        <div style={{ fontSize: "0.8rem", fontWeight: 700, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: "0.6rem" }}>
          Clinical Intake Presets (1-Click Test Scenarios)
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
              <strong>{p.name}</strong> (${parseInt(p.amount).toLocaleString()})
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
                  <div className="step-id">{ran ? `${ran.status}${typeof ran.latency_ms === "number" ? ` · ${ran.latency_ms.toFixed(2)} ms` : ""}` : a.id}</div>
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
                <label className="form-label" htmlFor="ag-claim-amount">Claim Amount (USD)</label>
                <input id="ag-claim-amount" className="form-input" type="number" min={0} step="0.01"
                  value={form.claim_amount}
                  onChange={e => set("claim_amount", e.target.value)}
                  required />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ag-patient-age">Patient Age</label>
                <input id="ag-patient-age" className="form-input" type="number" min={0} max={120}
                  value={form.patient_age}
                  onChange={e => set("patient_age", e.target.value)}
                  required />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ag-income">Patient Income (USD)</label>
                <input id="ag-income" className="form-input" type="number" min={0} step="0.01"
                  value={form.patient_income}
                  onChange={e => set("patient_income", e.target.value)}
                  required />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ag-cluster">Risk Cluster (0–3)</label>
                <input id="ag-cluster" className="form-input" type="number" min={0} max={3}
                  value={form.cluster}
                  onChange={e => set("cluster", e.target.value)}
                  required />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ag-claim-type">Claim Type</label>
                <select id="ag-claim-type" className="form-select" value={form.claim_type}
                  onChange={e => set("claim_type", e.target.value)}>
                  <option value="Emergency">Emergency</option>
                  <option value="Inpatient">Inpatient</option>
                  <option value="Outpatient">Outpatient</option>
                  <option value="Routine">Routine</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ag-specialty">Provider Specialty</label>
                <select id="ag-specialty" className="form-select" value={form.provider_specialty}
                  onChange={e => set("provider_specialty", e.target.value)}>
                  <option value="Cardiology">Cardiology</option>
                  <option value="General Practice">General Practice</option>
                  <option value="Neurology">Neurology</option>
                  <option value="Orthopedics">Orthopedics</option>
                  <option value="Pediatrics">Pediatrics</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="ag-submission">Submission Method</label>
                <select id="ag-submission" className="form-select" value={form.submission_method}
                  onChange={e => set("submission_method", e.target.value)}>
                  <option value="Online">Online</option>
                  <option value="Paper">Paper</option>
                  <option value="Phone">Phone</option>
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
                pipelineMode === "agentk" ? "🔬 Run Agent K Autonomous Investigation" : "🤖 Run 6-Agent Pipeline"
              ) : (
                "🔒 Sign in to run agents"
              )}
            </button>
          </form>
        </div>

        {/* ── Mode 1 Results: Standard 6-Agent Pipeline ───────────────── */}
        {pipelineMode === "standard" && (
          result ? (
            <div className="result-panel">
              <div className="result-verdict">
                <div className={`verdict-icon ${isStandardFraud ? "verdict-fraud" : "verdict-legit"}`}>
                  {isStandardFraud ? "🚨" : "✅"}
                </div>
                <div>
                  <div className="verdict-label">Agent Decision</div>
                  <div className={`verdict-value ${isStandardFraud ? "verdict-fraud-text" : "verdict-legit-text"}`}>
                    {result.prediction}
                  </div>
                </div>
              </div>

              <div className="score-bar-wrap">
                <div className="score-bar-label">
                  <span>Fraud Score</span>
                  <span>{(result.fraud_score * 100).toFixed(1)}%</span>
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
                        <span>{entry.status}{typeof entry.latency_ms === "number" ? ` · ${entry.latency_ms.toFixed(3)} ms` : ""} · {new Date(entry.timestamp).toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata", hour12: false })}</span>
                      </header>
                      {typeof entry.score === "number" && <div>Rule score: {(entry.score * 100).toFixed(1)}%</div>}
                      {rules && (rules.length ? <ul>{rules.map(r => <li key={r.rule}><strong>{r.rule}</strong> ({r.severity}): {r.detail}</li>)}</ul> : <div>No rule triggered.</div>)}
                      {contributions && (contributions.length
                        ? <ul>{contributions.map(c => <li key={c.rule}>{c.rule}: +{(c.contribution * 100).toFixed(1)} pts</li>)}</ul>
                        : <div>Score is the 5% base rate; no rule added risk.</div>)}
                      {entry.details?.review_route && <div>Review route: <strong>{String(entry.details.review_route).replace(/_/g, " ")}</strong></div>}
                      {entry.details?.warnings?.length > 0 && <div>Warnings: {entry.details.warnings.join("; ")}</div>}
                    </li>
                  )
                })}
              </ol>
              {result.served_by && <p className="approach-desc" style={{ marginTop: "0.75rem" }}>Served by: {result.served_by === "approach3-service-8020" ? "Approach 3 FastAPI service (port 8020)" : "Node gateway fallback rules (port 8020 offline)"}</p>}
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
              <div className="result-verdict">
                <div className={`verdict-icon ${isAgentKFraud ? "verdict-fraud" : "verdict-legit"}`}>
                  {isAgentKFraud ? "🚨" : "🛡️"}
                </div>
                <div>
                  <div className="verdict-label">Agent K Synthesized Verdict</div>
                  <div className={`verdict-value ${isAgentKFraud ? "verdict-fraud-text" : "verdict-legit-text"}`}>
                    {inv.agentic_verdict} · {String(inv.review_route).replace(/_/g, " ")}
                  </div>
                </div>
              </div>

              <div className="score-bar-wrap">
                <div className="score-bar-label">
                  <span>Fused Cross-Model Risk</span>
                  <span>{inv.agentic_risk_pct?.toFixed(1)}%</span>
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
                    {inv.review_route}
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
                        {tool.status} · {tool.latency_ms?.toFixed(2)} ms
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
                    Peer Group: <strong>{inv.counterfactual.peer_group}</strong> (Median: ${inv.counterfactual.peer_median_amount?.toLocaleString()})<br />
                    Submitted: ${inv.counterfactual.submitted_amount?.toLocaleString()} → Risk Delta: {inv.counterfactual.delta_pct_points > 0 ? `+${inv.counterfactual.delta_pct_points}` : inv.counterfactual.delta_pct_points}%<br />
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
                        <span>Claim #{n.claim_id ?? i + 1} (${n.ClaimAmount?.toLocaleString() ?? "N/A"})</span>
                        <span style={{ fontWeight: 600, color: n.IsFraudulent ? "var(--danger)" : "var(--success)" }}>
                          {n.IsFraudulent ? "🚨 Fraud" : "✅ Legit"} (Dist: {n.distance?.toFixed(3)})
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
