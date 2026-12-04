import { apiFetch as fetch } from "../lib/api"
import { useEffect, useRef, useState } from "react"
import { usePlatformConfig } from "../lib/platform"
import { useAuth } from "../lib/auth"
import { formatMoney, formatNumber, formatPercent, modelClaimToInr } from "../lib/format"
import featureNames from "../../../Approch-1/data/processed/feature_names.txt?raw"
const FEATURE_NAMES = featureNames.trim().split(/\r?\n/)

interface HowToUseProps {
  onNavigate?: (tab: string) => void
}

export function HowToUsePage({ onNavigate }: HowToUseProps) {
  const { inr_per_model_unit: rate } = usePlatformConfig()
  const { user } = useAuth()
  const trace = useRef<AbortController | null>(null)
  useEffect(() => () => trace.current?.abort(), [])
  const [activeSection, setActiveSection] = useState<string>("quickstart")
  const [selectedDemoPreset, setSelectedDemoPreset] = useState<string>("surgery")
  const [isSimulating, setIsSimulating] = useState<boolean>(false)
  const [simulationLog, setSimulationLog] = useState<string[]>([])

  const DEMO_PRESETS: Record<string, {
    title: string
    specialty: string
    amount: number
    age: number
    type: string
    cluster: number
    notes: string
    raw11: Record<string, any>
    encoded29Preview: string[]
  }> = {
    surgery: {
      title: `Inpatient High-Value Surgery (${formatMoney(24500 * rate)})`,
      specialty: "Cardiology",
      amount: 24500,
      age: 62,
      type: "Inpatient",
      cluster: 1,
      notes: "High-amount synthetic example. Review the measured scores and training-range warnings; the preset supplies no verified fraud label.",
      raw11: {
        PatientAge: 62,
        PatientGender: "M",
        PatientIncome: 42000,
        PatientMaritalStatus: "Married",
        PatientEmploymentStatus: "Employed",
        ProviderSpecialty: "Cardiology",
        ClaimType: "Inpatient",
        ClaimSubmissionMethod: "Paper",
        ClaimAmount: 24500.0,
        ClaimDate: "2024-03-15",
        Cluster: 1
      },
      encoded29Preview: FEATURE_NAMES
    },
    pediatric: {
      title: `Adult Patient Under Pediatric Specialty (${formatMoney(8719 * rate)})`,
      specialty: "Pediatrics",
      amount: 8719,
      age: 48,
      type: "Outpatient",
      cluster: 0,
      notes: "Adult age with paediatric specialty triggers a study review rule. The clinical records would need human verification; this is not proof of incorrect care.",
      raw11: {
        PatientAge: 48,
        PatientGender: "F",
        PatientIncome: 31000,
        PatientMaritalStatus: "Single",
        PatientEmploymentStatus: "Unemployed",
        ProviderSpecialty: "Pediatrics",
        ClaimType: "Outpatient",
        ClaimSubmissionMethod: "Online",
        ClaimAmount: 8719.0,
        ClaimDate: "2024-02-18",
        Cluster: 0
      },
      encoded29Preview: FEATURE_NAMES
    },
    routine: {
      title: `Routine Pediatric Wellness Exam (${formatMoney(380 * rate)})`,
      specialty: "Pediatrics",
      amount: 380,
      age: 3,
      type: "Routine",
      cluster: 0,
      notes: "Low-amount synthetic child example. Read the actual outputs; no consensus score is assumed in advance.",
      raw11: {
        PatientAge: 3,
        PatientGender: "M",
        PatientIncome: 65000,
        PatientMaritalStatus: "Single",
        PatientEmploymentStatus: "Student",
        ProviderSpecialty: "Pediatrics",
        ClaimType: "Routine",
        ClaimSubmissionMethod: "Online",
        ClaimAmount: 380.0,
        ClaimDate: "2024-04-10",
        Cluster: 0
      },
      encoded29Preview: FEATURE_NAMES
    }
  }

  const runPipelineSimulation = async () => {
    if (!user) { setSimulationLog(['Sign in to run the live local trace.']); return }
    trace.current?.abort()
    const controller = new AbortController()
    trace.current = controller
    setIsSimulating(true)
    setSimulationLog([])
    const claim = modelClaimToInr(DEMO_PRESETS[selectedDemoPreset].raw11, rate)
    const append = (line: string) => setSimulationLog(previous => [...previous, line])
    const started = performance.now()
    append(`11 intake fields; claim amount ${formatMoney(claim.ClaimAmount)}. No identifiers or outcome label are sent.`)
    const operations = [
      { label: 'Six classical models', path: '/api/ml/compare', body: claim },
      { label: 'Five neural models', path: '/api/dl/compare', body: claim },
      { label: 'Six-stage rule chain', path: '/agentic/predict', body: claim },
      { label: 'Agent K local tools', path: '/api/agentic/investigate', body: { ...claim, agent_reasoning: 'local' } },
      { label: 'Heuristic decision support', path: '/api/decision/custom', body: { ...claim, decision_provider: 'heuristic' } },
    ]
    try {
      for (const operation of operations) {
        const before = performance.now()
        const response = await fetch(operation.path, { method: 'POST', credentials: 'same-origin',
          headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(operation.body), signal: controller.signal })
        const data = await response.json()
        if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : data.error ?? `HTTP ${response.status}`)
        append(`${operation.label}: HTTP ${response.status}; measured browser elapsed ${formatNumber(performance.now() - before, { maximumFractionDigits: 1 })} ms.`)
        if (Array.isArray(data.results)) for (const result of data.results) {
          append(`${result.model_name}: ${result.prediction}; score ${formatPercent(result.fraud_score)}; ${result.feature_count} features; ${result.score_kind ?? 'uncalibrated score'}.`)
        }
        if (data.fraud_score !== undefined) append(`Rule-chain result: ${data.prediction}; score ${formatPercent(data.fraud_score)}.`)
        if (data.investigation) append(`Agent K route: ${data.investigation.review_route}; ${data.investigation.agent_tools?.length ?? 0} recorded tools.`)
        if (data.decision) append(`Decision source: ${data.decision.decision_source}; recommendation: ${data.decision.verdict}.`)
        if (data.input_warnings?.length) append(`${data.input_warnings.length} training-range warning(s); inspect the corresponding claim tab before interpreting the score.`)
      }
      append(`Completed in ${formatNumber(performance.now() - started, { maximumFractionDigits: 1 })} ms. These are live previews; no official adjudication or automatic history save is implied.`)
    } catch (error) {
      if (!controller.signal.aborted) append(`Trace stopped: ${error instanceof Error ? error.message : 'Service unavailable'}`)
    } finally {
      if (trace.current === controller) { trace.current = null; setIsSimulating(false) }
    }
  }

  return (
    <div className="tab-pane active" style={{ maxWidth: "1280px", margin: "0 auto", paddingBottom: "3rem" }}>
      {/* Header Banner */}
      <div className="card" style={{ marginBottom: "1.5rem", borderLeft: "4px solid var(--accent)" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "1rem" }}>
          <div>
            <div style={{ display: "inline-block", background: "rgba(14, 165, 233, 0.12)", color: "var(--accent)", fontSize: "0.75rem", fontWeight: 700, padding: "0.2rem 0.6rem", borderRadius: "4px", marginBottom: "0.4rem" }}>
              STUDENT ENGINEERING MANUAL & AUDITOR RUNBOOK
            </div>
            <h2 style={{ fontSize: "1.45rem", fontWeight: 800, margin: "0 0 0.4rem 0" }}>
              Platform User Guide & Architecture Walkthrough
            </h2>
            <p style={{ color: "var(--text-muted)", fontSize: "0.85rem", margin: 0, maxWidth: "800px" }}>
              Comprehensive operational guide authored by the student research team — <strong>J. Ganesh (23BDS024)</strong>, <strong>M. Jagadeshwar (23BDS033)</strong>, and <strong>B. Varshith (23BDS011)</strong> under the supervision of <strong>Prof. Ramesh Athe</strong> at the Department of DSAI, IIIT Dharwad.
            </p>
          </div>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <button
              onClick={() => onNavigate?.("classical")}
              className="btn btn-secondary"
              style={{ fontSize: "0.8rem", padding: "0.45rem 0.85rem" }}
            >
              🚀 Launch Evaluation Lab
            </button>
            <button
              onClick={() => onNavigate?.("chat")}
              className="btn btn-primary"
              style={{ fontSize: "0.8rem", padding: "0.45rem 0.85rem" }}
            >
              💬 Open AI Assistant
            </button>
          </div>
        </div>
      </div>

      {/* Navigation Sub-Tabs */}
      <section className="card" style={{marginBottom:'1.25rem'}}>
        <h3>Major Project: inspect the evidence-verified investigator</h3>
        <ol><li>Sign in, open Agentic AI and choose <strong>Evidence-Verified Investigator</strong>.</li>
          <li>Choose a synthetic preset. Inspect the 28-feature model score, grouped TreeSHAP, empirical prediction set and study-policy references.</li>
          <li>Read the executed plan and independently rechecked changes. The browser checks the investigation digest before display; download the evidence only to a private location.</li></ol>
        <p>The agent uses at most three fixed local model-tool calls. Empty sets require review. Reference membership, numerical consistency and content digests do not establish clinical truth or state-of-the-art accuracy.</p>
        <button className="btn-secondary" onClick={()=>onNavigate?.('agentic')}>Open the agent investigation workspace</button>
      </section>
      <div className="inner-tabs" style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem", marginBottom: "1.5rem" }}>
        {[
          { id: "quickstart", label: "⚡ 5-Minute Quickstart" },
          { id: "classical", label: "🌲 Approach 1: Classical ML & XAI" },
          { id: "dl", label: "🧠 Approach 2: Deep Learning" },
          { id: "agentic", label: "🕵️ Approach 3: Agent K Graph" },
          { id: "decision", label: "⚖️ Tier-2 Decision Model" },
          { id: "batch", label: "📊 Batch Triage & Invoicing" },
          { id: "architecture", label: "🔬 Pipeline Logs & Payload Inspector" },
          { id: "faq", label: "🎓 Student Viva Prep FAQ" }
        ].map(s => (
          <button
            key={s.id}
            onClick={() => setActiveSection(s.id)}
            className={`inner-tab ${activeSection === s.id ? "active" : ""}`}
            style={{ padding: "0.5rem 0.85rem", fontSize: "0.82rem", whiteSpace: "nowrap" }}
          >
            {s.label}
          </button>
        ))}
      </div>

      {/* SECTION 1: 5-Minute Quickstart */}
      {activeSection === "quickstart" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <div className="card">
            <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.5rem" }}>
              ⚡ How to Evaluate Your First Insurance Claim in 3 Steps
            </h3>
            <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "1.25rem" }}>
              This research demonstration compares four AI approaches on synthetic examples and an internal workbook. Recommendations require human review and do not adjudicate real claims.
            </p>

            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1rem" }}>
              <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.5rem" }}>
                  <span style={{ background: "var(--accent)", color: "#fff", width: "24px", height: "24px", borderRadius: "50%", display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: "0.75rem", fontWeight: 700 }}>1</span>
                  <h4 style={{ fontSize: "0.92rem", fontWeight: 700, margin: 0 }}>Select or Customize Intake</h4>
                </div>
                <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0 }}>
                  Navigate to <strong>Classical ML</strong> or <strong>Agentic AI</strong>. Click one of the four synthetic intake presets (e.g. <em>High-Value Inpatient Surgery</em>, <em>Pediatric Discrepancy</em>, or <em>Routine Checkup</em>) or input custom claim amounts, specialty, and age.
                </p>
              </div>

              <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.5rem" }}>
                  <span style={{ background: "var(--accent)", color: "#fff", width: "24px", height: "24px", borderRadius: "50%", display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: "0.75rem", fontWeight: 700 }}>2</span>
                  <h4 style={{ fontSize: "0.92rem", fontWeight: 700, margin: 0 }}>Execute Real-Time Inference</h4>
                </div>
                <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0 }}>
                  Click <strong>Run Adjudication & Evaluation</strong>. The platform transforms eleven intake fields into the frozen 29-feature contract and returns scores from eleven fitted models. Latency depends on the selected operation and host load.
                </p>
              </div>

              <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.5rem" }}>
                  <span style={{ background: "var(--accent)", color: "#fff", width: "24px", height: "24px", borderRadius: "50%", display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: "0.75rem", fontWeight: 700 }}>3</span>
                  <h4 style={{ fontSize: "0.92rem", fontWeight: 700, margin: 0 }}>Inspect XAI Waterfall & Trace</h4>
                </div>
                <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0 }}>
                  Inspect the measured feature sensitivity bars, Agent K tool observations and human-review recommendation. These diagnostics do not establish causality or fraud.
                </p>
              </div>
            </div>
          </div>

          {/* Quick-Jump Card Matrix */}
          <div className="card">
            <h3 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
              🗂️ Platform Capabilities Overview Matrix
            </h3>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Module / Tab</th>
                    <th>Lead Paradigm</th>
                    <th>Primary Metric / Focus</th>
                    <th>Key Action</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><strong>Classical ML</strong></td>
                    <td>XGBoost, RandomForest, LogisticRegression, SVM, GradientBoosting, DenseMLP</td>
                    <td>See Overview for measured metrics and the evaluation cohort.</td>
                    <td>
                      <button onClick={() => onNavigate?.("classical")} className="btn btn-secondary" style={{ padding: "0.25rem 0.5rem", fontSize: "0.75rem" }}>
                        Open Tab
                      </button>
                    </td>
                  </tr>
                  <tr>
                    <td><strong>Deep Learning</strong></td>
                    <td>TabTransformer, CNN-1D, ResNet, MLP, Autoencoder</td>
                    <td>Four supervised checkpoints and an unsupervised reconstruction baseline.</td>
                    <td>
                      <button onClick={() => onNavigate?.("dl")} className="btn btn-secondary" style={{ padding: "0.25rem 0.5rem", fontSize: "0.75rem" }}>
                        Open Tab
                      </button>
                    </td>
                  </tr>
                  <tr>
                    <td><strong>Agentic AI</strong></td>
                    <td>Agent K 7-Tool Graph & Sequential 6-Agent Pipeline</td>
                    <td>Tool audit trace · Counterfactual sensitivity · Internal holdout recall 40/40; external performance unverified</td>
                    <td>
                      <button onClick={() => onNavigate?.("agentic")} className="btn btn-secondary" style={{ padding: "0.25rem 0.5rem", fontSize: "0.75rem" }}>
                        Open Tab
                      </button>
                    </td>
                  </tr>
                  <tr>
                    <td><strong>Decision Model</strong></td>
                    <td>OpenRouter LLM Synthesis + Heuristic Rulebook</td>
                    <td>Clinical justification · Actionable SIU next-steps</td>
                    <td>
                      <button onClick={() => onNavigate?.("decision")} className="btn btn-secondary" style={{ padding: "0.25rem 0.5rem", fontSize: "0.75rem" }}>
                        Open Tab
                      </button>
                    </td>
                  </tr>
                  <tr>
                    <td><strong>Research & Viva</strong></td>
                    <td>11 viva questions, batch triage, synthetic bill comparison</td>
                    <td>Research manuscript, submission package and presentation</td>
                    <td>
                      <button onClick={() => onNavigate?.("research")} className="btn btn-secondary" style={{ padding: "0.25rem 0.5rem", fontSize: "0.75rem" }}>
                        Open Tab
                      </button>
                    </td>
                  </tr>
                  <tr>
                    <td><strong>AI Assistant</strong></td>
                    <td>Dedicated Multi-Paradigm Chat Interface</td>
                    <td>Interactive claim interrogation & student tutoring</td>
                    <td>
                      <button onClick={() => onNavigate?.("chat")} className="btn btn-primary" style={{ padding: "0.25rem 0.5rem", fontSize: "0.75rem" }}>
                        Open Tab
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* SECTION 2: Approach 1 Classical ML */}
      {activeSection === "classical" && (
        <div className="card">
          <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.5rem" }}>
            🌲 Approach 1: Classical Machine Learning & The Frozen 29-Feature Contract
          </h3>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "1rem" }}>
            Engineered by <strong>J. Ganesh (23BDS024)</strong>. Implements six fitted classifiers on an internally evaluated dataset with a 6.0% minority fraud label. Training settings vary by model.
          </p>

          <div className="guide-grid" style={{ gap: "1rem", marginBottom: "1.25rem" }}>
            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, color: "var(--accent)", marginBottom: "0.4rem" }}>
                1. Zero Target Leakage Safeguard
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                <code>ClaimStatus</code> (&ldquo;Approved&rdquo;, &ldquo;Denied&rdquo;) is an operational outcome recorded <em>after</em> human adjudication. Including it as a predictor can leak information unavailable at claim intake and inflate retrospective performance. We exclude <code>ClaimStatus</code> from model feature pipelines.
              </p>
            </div>

            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, color: "var(--accent)", marginBottom: "0.4rem" }}>
                2. Handling 94:6 Extreme Class Imbalance
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                The workbook contains 270 fraud labels among 4,500 claims (6.0%). XGBoost derives its positive-class weight from the training split. Class weighting changes the fitting objective; it does not guarantee calibrated scores or a particular PR-AUC.
              </p>
            </div>
          </div>

          <div style={{ background: "var(--surface-muted)", borderRadius: "8px", padding: "1rem", border: "1px solid var(--border)" }}>
            <h4 style={{ fontSize: "0.88rem", fontWeight: 700, marginBottom: "0.4rem" }}>
              How to Read the Explainable AI (XAI) Waterfall
            </h4>
            <ul style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, paddingLeft: "1.2rem", lineHeight: 1.6 }}>
              <li><strong>Baseline Reference Vector:</strong> The grouped sensitivity method replaces each feature group with its training mean. This reference is not a verified legitimate patient.</li>
              <li><strong style={{ color: "var(--danger, #ef4444)" }}>Red Positive Bars (+):</strong> A positive sensitivity difference means the submitted feature group increases this model score relative to the training-mean replacement.</li>
              <li><strong style={{ color: "var(--success, #22c55e)" }}>Green Negative Bars (-):</strong> A negative difference means the submitted feature group lowers this model score relative to that replacement. It does not prove legitimacy.</li>
              <li><strong>What-If Sensitivity Sliders:</strong> Compare synthetic presets and inspect conditional peer-median amount checks when Agent K selects that tool.</li>
            </ul>
          </div>
        </div>
      )}

      {/* SECTION 3: Approach 2 Deep Learning */}
      {activeSection === "dl" && (
        <div className="card">
          <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.5rem" }}>
            🧠 Approach 2: Tabular Deep Learning & The Autoencoder Finding
          </h3>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "1rem" }}>
            Engineered by <strong>M. Jagadeshwar (23BDS033)</strong>. Evaluates 5 PyTorch neural architectures comparing self-attention tokenization against unsupervised reconstruction error.
          </p>

          <div className="guide-grid" style={{ gap: "1rem", marginBottom: "1rem" }}>
            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, color: "var(--accent)", marginBottom: "0.4rem" }}>
                TabTransformer-inspired architecture
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                Projects each of the 29 numeric and one-hot input features into an embedding, applies self-attention and flattens the tokens before classification. This implementation is inspired by TabTransformer; it is not the original categorical-only architecture.
              </p>
            </div>

            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, color: "#ef4444", marginBottom: "0.4rem" }}>
                Autoencoder Failure Analysis (F1: 2.99%)
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                The served Autoencoder achieved 2.99% F1 on the internal held-out cohort at its selected threshold. Reconstruction error did not separate the workbook labels well in this experiment. The experiment does not establish a clinical explanation or rule out other unsupervised methods.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* SECTION 4: Approach 3 Agentic AI */}
      {activeSection === "agentic" && (
        <div className="card">
          <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.5rem" }}>
            🕵️ Approach 3: Autonomous Multi-Agent Reasoning & &ldquo;Agent K&rdquo;
          </h3>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "1rem" }}>
            Engineered by <strong>B. Varshith (23BDS011)</strong>. Combines deterministic study rules with an orchestrated tool graph for human review. Regulatory compliance and external clinical validity have not been established.
          </p>

          <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem", marginBottom: "1rem" }}>
            <h4 style={{ fontSize: "0.92rem", fontWeight: 700, marginBottom: "0.5rem" }}>
              Agent K 7-Tool Observational Graph:
            </h4>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "0.75rem" }}>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 1: get_claim_details</strong><br />
                Normalises the validated intake fields and records their study context.
              </div>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 2: run_ml_predictions</strong><br />
                Runs available baseline and cluster-free intake classical checkpoints.
              </div>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 3: run_dl_predictions</strong><br />
                Runs available supervised neural checkpoints and the anomaly baseline.
              </div>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 4: run_fraud_rules</strong><br />
                Applies the versioned study thresholds; flags are review prompts, not proof of fraud.
              </div>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 5: find_similar_claims</strong><br />
                Retrieves nearest claims from the training partition only.
              </div>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 6: compare_models</strong><br />
                Compares measured signals, missing outputs and disagreement.
              </div>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 7: get_explanations</strong><br />
                Summarises measured feature sensitivity. A conditional eighth tool tests the peer-median amount.
              </div>
            </div>
          </div>
        </div>
      )}

      {/* SECTION 5: Tier-2 Decision Model */}
      {activeSection === "decision" && (
        <div className="card">
          <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.5rem" }}>
            ⚖️ Tier-2 Decision Intelligence: OpenRouter Synthesis & Deterministic Fallback
          </h3>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "1rem" }}>
            The local policy combines measured model scores and study rules into a recommendation for a human reviewer. Optional cloud Decisions models receive aggregate evidence only and can add a review referral; they cannot authorise payment or denial.
          </p>

          <div className="guide-grid" style={{ gap: "1rem", marginBottom: "1rem" }}>
            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, color: "var(--accent)", marginBottom: "0.4rem" }}>
                OpenRouter Free Cloud Reasoning
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                Uses the configured <code>respan/span-01-lite:free</code> and <code>parallel/decisions-fast:free</code> typed Decisions endpoints. The returned review signal is not a calibrated fraud probability. Availability depends on provider access and quota.
              </p>
            </div>

            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, color: "var(--accent)", marginBottom: "0.4rem" }}>
                Labelled local fallback
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                When provider requests are unavailable, rejected or exceed the request budget, the engine returns the labelled local study policy. The output records the fallback reason and measured latency.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* SECTION 6: Batch Triage & Invoicing */}
      {activeSection === "batch" && (
        <div className="card">
          <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.5rem" }}>
            📊 Batch Portfolio Triage & Hospital Invoicing Verification
          </h3>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "1rem" }}>
            Available in the <strong>Research & Viva</strong> tab. Evaluates synthetic portfolios and compares parsed document fields with tabular records for research demonstrations.
          </p>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, marginBottom: "0.4rem" }}>
                1. 20-Claim Batch Adjudication
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                Evaluates a synthetic daily intake portfolio and reports measured run latency. Computes the <em>Simulated Financial Fraud Exposure</em> (rupees billed on escalated claims) and groups claims into high-risk, review, and routine human-review buckets.
              </p>
            </div>

            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, marginBottom: "0.4rem" }}>
                2. Hospital bill and claim form comparison
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                The catalogue contains 150 archived synthetic source PDFs. INR display copies are generated separately on demand. Local checks compare parsed source fields with the claim; SHA-256 identifies file bytes and does not establish issuer authenticity.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* SECTION 7: Pipeline Logs & Architecture Inspector */}
      {activeSection === "architecture" && (
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem", flexWrap: "wrap", gap: "0.5rem" }}>
            <div>
              <h3 style={{ fontSize: "1.1rem", fontWeight: 700, margin: 0 }}>
                🔬 Interactive Local Trace & Measured Execution Logs
              </h3>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: "0.2rem 0 0 0" }}>
                Run real requests across the four approaches. Browser timings and returned scores are measured; no cloud provider is called by this trace.
              </p>
            </div>
            <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
              <select
                value={selectedDemoPreset}
                onChange={e => setSelectedDemoPreset(e.target.value)}
                style={{ fontSize: "0.8rem", padding: "0.35rem 0.6rem" }}
              >
                <option value="surgery">Surgery ({formatMoney(24500 * rate)})</option>
                <option value="pediatric">Adult / paediatrics ({formatMoney(8719 * rate)})</option>
                <option value="routine">Routine child ({formatMoney(380 * rate)})</option>
              </select>
              <button
                onClick={runPipelineSimulation}
                disabled={isSimulating || !user}
                className="btn btn-primary"
                style={{ fontSize: "0.8rem", padding: "0.35rem 0.75rem" }}
              >
                {isSimulating ? "Running local requests…" : "▶ Run Step-by-Step Trace"}
              </button>
            </div>
          </div>

          <div className="guide-grid" style={{ gap: "1rem", marginBottom: "1rem" }}>
            <div>
              <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: "0.3rem" }}>
                Input: Eleven Synthetic Intake Fields (₹)
              </div>
              <pre style={{ background: "#0f172a", color: "#38bdf8", padding: "0.75rem", borderRadius: "6px", fontSize: "0.72rem", overflowX: "auto", maxHeight: "200px" }}>
                {JSON.stringify(modelClaimToInr(DEMO_PRESETS[selectedDemoPreset].raw11, rate), null, 2)}
              </pre>
            </div>

            <div>
              <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: "0.3rem" }}>
                Frozen 29-Feature Contract (Names; transformed values are not fabricated)
              </div>
              <div style={{ background: "#0f172a", color: "#a5f3fc", padding: "0.75rem", borderRadius: "6px", fontSize: "0.72rem", overflowY: "auto", maxHeight: "200px" }}>
                {DEMO_PRESETS[selectedDemoPreset].encoded29Preview.map((item, i) => (
                  <div key={i} style={{ marginBottom: "0.2rem" }}>
                    <code style={{ color: "#38bdf8" }}>[{i.toString().padStart(2, "0")}]</code> {item}
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Simulation Log Console */}
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.3rem" }}>
              <span style={{ fontSize: "0.8rem", fontWeight: 600 }}>Real-Time Stage Execution Telemetry:</span>
              <span style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>
                {simulationLog.length > 0 ? `${simulationLog.length} measured trace entries` : "Click Run to start"}
              </span>
            </div>
            <div style={{
              background: "#090d16",
              color: "#4ade80",
              fontFamily: "var(--font-mono, monospace)",
              fontSize: "0.74rem",
              padding: "0.85rem",
              borderRadius: "6px",
              minHeight: "160px",
              maxHeight: "260px",
              overflowY: "auto",
              border: "1px solid rgba(255, 255, 255, 0.1)"
            }}>
              {simulationLog.length === 0 ? (
                <div style={{ color: "#64748b" }}>
                  &gt; Live trace ready. Sign in, select a synthetic scenario and click &ldquo;Run Step-by-Step Trace&rdquo; to measure real local requests across the four approaches.
                </div>
              ) : (
                simulationLog.map((line, i) => (
                  <div key={i} style={{ marginBottom: "0.3rem", lineHeight: 1.4 }}>
                    {line}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* SECTION 8: Viva FAQ */}
      {activeSection === "faq" && (
        <div className="card">
          <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.5rem" }}>
            🎓 Student Viva-Voce Defense Highlights & Core Concepts
          </h3>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginBottom: "1rem" }}>
            Frequently probed questions by external academic examiners with model student answers.
          </p>

          <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            {[
              {
                q: "Q1: Why is overall Accuracy a flawed metric for this problem?",
                a: "Only 6.0% (270 / 4,500) of workbook rows have fraud labels. Predicting 'Legitimate' for every claim gives 94.0% accuracy and zero fraud-label recall. We therefore report average precision, minority F1 and confusion counts. Operational financial losses are not measured by this workbook."
              },
              {
                q: "Q2: How does scale_pos_weight=15.67 mathematically rebalance XGBoost?",
                a: "In the XGBoost log-loss gradient computation, each gradient and hessian term corresponding to a positive (fraudulent) instance is multiplied by 15.67 (ratio of negative to positive training samples: 4,230 / 270). This directly increases the loss penalty for false negatives, shifting the optimal classification threshold."
              },
              {
                q: "Q3: How should the attention comparator be compared with MLP?",
                a: "Read each recorded cohort and operating point. In the legacy 675-case replay the attention comparator has F1 0.9091 and MLP 0.9070; this small internal difference does not establish external superiority. The project's feature-token attention implementation is labelled TabTransformer for continuity and should not be presented as an exact reproduction of the original categorical-token architecture."
              },
              {
                q: "Q4: What ensures the OpenRouter Decision Model does not hallucinate during defense?",
                a: "Configured provider requests use bounded evidence and explicit provenance. A failed or unavailable provider selects labelled local study rules. Actual response timing is recorded; no fixed latency, clinical adjudication or explanation-truth guarantee is established. The major-project investigator independently verifies local model evidence without an LLM call."
              }
            ].map((faq, i) => (
              <div key={i} style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "6px", padding: "0.85rem" }}>
                <div style={{ fontWeight: 700, fontSize: "0.86rem", color: "var(--accent)", marginBottom: "0.3rem" }}>
                  {faq.q}
                </div>
                <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", lineHeight: 1.5 }}>
                  {faq.a}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
