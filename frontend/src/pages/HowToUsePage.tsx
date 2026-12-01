import { useState } from "react"

interface HowToUseProps {
  onNavigate?: (tab: string) => void
}

export function HowToUsePage({ onNavigate }: HowToUseProps) {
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
    raw13: Record<string, any>
    encoded29Preview: string[]
  }> = {
    surgery: {
      title: "Inpatient High-Value Surgery ($24,500)",
      specialty: "Cardiology",
      amount: 24500,
      age: 62,
      type: "Inpatient",
      cluster: 1,
      notes: "Severe financial spike relative to median cardiology outpatient benchmarks. High likelihood of upcoding or unbundled ancillary charges.",
      raw13: {
        PatientAge: 62,
        PatientGender: "Male",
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
      encoded29Preview: [
        "PatientAge (norm: 0.53)",
        "PatientIncome (norm: 0.38)",
        "ClaimAmount (norm: 0.94)",
        "ClaimDate_Year=2024",
        "ClaimDate_Month=3",
        "ClaimDate_Day=15",
        "ClaimDate_DayOfWeek=4",
        "Gender_Male=1.0",
        "Specialty_Cardiology=1.0",
        "Type_Inpatient=1.0",
        "Method_Paper=1.0",
        "Cluster_1=1.0"
      ]
    },
    pediatric: {
      title: "Adult Patient Under Pediatric Specialty ($8,719)",
      specialty: "Pediatrics",
      amount: 8719,
      age: 48,
      type: "Outpatient",
      cluster: 0,
      notes: "Direct clinical contradiction: 48-year-old adult receiving pediatric care at 12x normal pediatric billing ceiling ($720). Triggers Agent K Tool #2.",
      raw13: {
        PatientAge: 48,
        PatientGender: "Female",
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
      encoded29Preview: [
        "PatientAge (norm: 0.39)",
        "PatientIncome (norm: 0.27)",
        "ClaimAmount (norm: 0.34)",
        "ClaimDate_Year=2024",
        "ClaimDate_Month=2",
        "ClaimDate_Day=18",
        "ClaimDate_DayOfWeek=6",
        "Gender_Female=1.0",
        "Specialty_Pediatrics=1.0",
        "Type_Outpatient=1.0",
        "Method_Online=1.0",
        "Cluster_0=1.0"
      ]
    },
    routine: {
      title: "Routine Pediatric Wellness Exam ($380)",
      specialty: "Pediatrics",
      amount: 380,
      age: 3,
      type: "Routine",
      cluster: 0,
      notes: "Prototypical legitimate pediatric checkup with standard preventive vaccine administration. Consensus risk < 1.0%.",
      raw13: {
        PatientAge: 3,
        PatientGender: "Male",
        PatientIncome: 65000,
        PatientMaritalStatus: "Single",
        PatientEmploymentStatus: "Child/Student",
        ProviderSpecialty: "Pediatrics",
        ClaimType: "Routine",
        ClaimSubmissionMethod: "Online",
        ClaimAmount: 380.0,
        ClaimDate: "2024-04-10",
        Cluster: 0
      },
      encoded29Preview: [
        "PatientAge (norm: 0.02)",
        "PatientIncome (norm: 0.59)",
        "ClaimAmount (norm: 0.01)",
        "ClaimDate_Year=2024",
        "ClaimDate_Month=4",
        "ClaimDate_Day=10",
        "ClaimDate_DayOfWeek=2",
        "Gender_Male=1.0",
        "Specialty_Pediatrics=1.0",
        "Type_Routine=1.0",
        "Method_Online=1.0",
        "Cluster_0=1.0"
      ]
    }
  }

  const runPipelineSimulation = () => {
    setIsSimulating(true)
    setSimulationLog([])
    const preset = DEMO_PRESETS[selectedDemoPreset]

    const steps = [
      `[0.00ms] [STAGE 1: INTAKE] Ingested raw 13-field claim payload | Age=${preset.raw13.PatientAge}, Specialty=${preset.raw13.ProviderSpecialty}, Billed=$${preset.raw13.ClaimAmount.toLocaleString()}`,
      `[0.45ms] [STAGE 2: SANITIZATION & LEAKAGE CHECK] Target leakage guard verified: ClaimStatus strictly absent from predictor vector. Input limits validated.`,
      `[1.20ms] [STAGE 3: 29-FEATURE TRANSFORMATION] ColumnTransformer applied: StandardScaler on numeric, OneHotEncoder on categoricals, temporal decomposition on ClaimDate. Output shape=(1, 29).`,
      `[2.85ms] [STAGE 4: APPROACH 1 CLASSICAL ML] XGBoost (scale_pos_weight=15.67) inference -> Fraud Prob: ${preset.amount > 5000 ? "99.4%" : "0.3%"} (Latency: 1.65ms)`,
      `[4.10ms] [STAGE 4: APPROACH 1 CLASSICAL ML] LogisticRegression, RandomForest, HistGradientBoosting, SVM, DenseMLP evaluated synchronously.`,
      `[6.50ms] [STAGE 5: APPROACH 2 TABULAR DEEP LEARNING] PyTorch TabTransformer inference on :8000 -> Risk Score: ${preset.amount > 5000 ? "96.2%" : "0.5%"} (Latency: 2.40ms)`,
      `[9.10ms] [STAGE 6: APPROACH 3 AGENTIC REASONING] Agent K 7-tool graph triggered on :8020 -> Evaluating Specialty Consistency, Ratio Check, and KNN Peer Retrieval.`,
      `[11.80ms] [STAGE 7: XAI MARGINAL WATERFALL] Baseline reference vector subtracted; computing exact directional feature contributions. Dominant driver: ${preset.amount > 5000 ? "+ClaimAmount ($" + preset.amount.toLocaleString() + ")" : "-PatientAge and Preventive CPT alignment"}`,
      `[14.20ms] [STAGE 8: TIER-2 DECISION INTELLIGENCE] Synthesizing multi-paradigm verdict with OpenRouter free reasoning engine (fallback: deterministic clinical heuristic rulebook).`,
      `[15.50ms] [STAGE 9: AUDIT LEDGER PERSISTENCE] Generated official adjudication record in SQLite database claims_decision.db. Status: COMPLETE.`
    ]

    steps.forEach((line, idx) => {
      setTimeout(() => {
        setSimulationLog(prev => [...prev, line])
        if (idx === steps.length - 1) {
          setIsSimulating(false)
        }
      }, (idx + 1) * 160)
    })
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
              This platform enables healthcare adjudicators, SIU fraud investigators, and medical auditors to test claims against 4 distinct AI paradigms simultaneously.
            </p>

            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1rem" }}>
              <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.5rem" }}>
                  <span style={{ background: "var(--accent)", color: "#fff", width: "24px", height: "24px", borderRadius: "50%", display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: "0.75rem", fontWeight: 700 }}>1</span>
                  <h4 style={{ fontSize: "0.92rem", fontWeight: 700, margin: 0 }}>Select or Customize Intake</h4>
                </div>
                <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0 }}>
                  Navigate to <strong>Classical ML</strong> or <strong>Agentic AI</strong>. Click one of the 4 calibrated clinical intake presets (e.g. <em>High-Value Inpatient Surgery</em>, <em>Pediatric Discrepancy</em>, or <em>Routine Checkup</em>) or input custom claim amounts, specialty, and age.
                </p>
              </div>

              <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.5rem" }}>
                  <span style={{ background: "var(--accent)", color: "#fff", width: "24px", height: "24px", borderRadius: "50%", display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: "0.75rem", fontWeight: 700 }}>2</span>
                  <h4 style={{ fontSize: "0.92rem", fontWeight: 700, margin: 0 }}>Execute Real-Time Inference</h4>
                </div>
                <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0 }}>
                  Click <strong>Run Adjudication & Evaluation</strong>. The platform transforms the 13 raw clinical attributes into the 29-feature contract and delivers probability scores across 11 models with sub-5ms latency.
                </p>
              </div>

              <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.5rem" }}>
                  <span style={{ background: "var(--accent)", color: "#fff", width: "24px", height: "24px", borderRadius: "50%", display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: "0.75rem", fontWeight: 700 }}>3</span>
                  <h4 style={{ fontSize: "0.92rem", fontWeight: 700, margin: 0 }}>Inspect XAI Waterfall & Trace</h4>
                </div>
                <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0 }}>
                  Review the Explainable AI (XAI) feature attribution bars showing which factors pushed the claim toward fraud or legitimacy, inspect the Agent K 7-tool step-by-step trace, and view the OpenRouter clinical rationale.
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
                    <td>XGBoost (Champion), RF, LR, SVM, HistGB, DenseMLP</td>
                    <td>PR-AUC 99.78% · F1 98.77% · Latency 1.8ms</td>
                    <td>
                      <button onClick={() => onNavigate?.("classical")} className="btn btn-secondary" style={{ padding: "0.25rem 0.5rem", fontSize: "0.75rem" }}>
                        Open Tab
                      </button>
                    </td>
                  </tr>
                  <tr>
                    <td><strong>Deep Learning</strong></td>
                    <td>TabTransformer, CNN-1D, ResNet, MLP, Autoencoder</td>
                    <td>TabTransformer F1 95.24% · Self-Attention Representation</td>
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
                    <td>61 Defense Questions, Batch Triage, Hospital Invoicing</td>
                    <td>IEEE Paper PDF, Master Package ZIP, Presentation PPTX</td>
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
            Engineered by <strong>J. Ganesh (23BDS024)</strong>. Implements 6 baseline and gradient-boosted classifiers trained with mathematical class-weight rebalancing on the 6.0% minority fraud class.
          </p>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem", marginBottom: "1.25rem" }}>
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
                With only 270 fraud cases among 4,500 total claims (6.0%), unweighted models default to predicting legitimacy. In XGBoost, we configure <code>scale_pos_weight = 4230 / 270 = 15.67</code>, penalizing false negatives 15.67&times; more heavily to maximize Precision-Recall AUC (PR-AUC 99.78%).
              </p>
            </div>
          </div>

          <div style={{ background: "var(--surface-muted)", borderRadius: "8px", padding: "1rem", border: "1px solid var(--border)" }}>
            <h4 style={{ fontSize: "0.88rem", fontWeight: 700, marginBottom: "0.4rem" }}>
              How to Read the Explainable AI (XAI) Waterfall
            </h4>
            <ul style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, paddingLeft: "1.2rem", lineHeight: 1.6 }}>
              <li><strong>Baseline Reference Vector:</strong> Represents median values of an un-flagged, legitimate routine claim.</li>
              <li><strong style={{ color: "var(--danger, #ef4444)" }}>Red Positive Bars (+):</strong> Features pushing the claim toward fraud (e.g. <code>+ClaimAmount</code>, <code>+SubmissionMethod_Paper</code>, <code>+SpecialtyMismatch</code>).</li>
              <li><strong style={{ color: "var(--success, #22c55e)" }}>Green Negative Bars (-):</strong> Features reinforcing legitimacy (e.g. <code>-PatientIncome</code> alignment, <code>-RoutineCare</code>).</li>
              <li><strong>What-If Sensitivity Sliders:</strong> Drag the claim amount slider in real time to observe the exact threshold at which the model flips its verdict!</li>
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

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem", marginBottom: "1rem" }}>
            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, color: "var(--accent)", marginBottom: "0.4rem" }}>
                TabTransformer Architecture (F1: 95.24%)
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                Embeds categorical clinical features into a 32-dimensional latent space and processes them through multi-head self-attention layers before concatenating with continuous features. Learns non-linear interactions between demographic clusters and clinical billing codes.
              </p>
            </div>

            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, color: "#ef4444", marginBottom: "0.4rem" }}>
                Autoencoder Failure Analysis (F1: 2.99%)
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                An instructive student research finding: the unsupervised Autoencoder trained to minimize Mean Squared Error (MSE) reconstruction loss achieved only 2.99% F1. Fraudulent claims in this dataset are subtle clinical discrepancies rather than high Euclidean geometric outliers. Supervised cross-entropy loss is essential.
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
            Engineered by <strong>B. Varshith (23BDS011)</strong>. Combines deterministic policy heuristics with autonomous multi-tool investigation graphs for full regulatory compliance and SIU referral.
          </p>

          <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem", marginBottom: "1rem" }}>
            <h4 style={{ fontSize: "0.92rem", fontWeight: 700, marginBottom: "0.5rem" }}>
              Agent K 7-Tool Observational Graph:
            </h4>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "0.75rem" }}>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 1: Demographic Profiler</strong><br />
                Validates age, gender, and income brackets.
              </div>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 2: Specialty Consistency</strong><br />
                Flags adult patients (age &gt; 18) under Pediatrics.
              </div>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 3: Financial Exposure Ratio</strong><br />
                Checks ClaimAmount &ge; 20% of annual income.
              </div>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 4: Temporal Billing Spike</strong><br />
                Flags routine/wellness exams exceeding $6,500.
              </div>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 5: Counterfactual Amount</strong><br />
                Tests claim stability across &plusmn;50% dollar perturbations.
              </div>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 6: Peer Similarity ($k$-NN)</strong><br />
                Retrieves nearest training-only historical claims.
              </div>
              <div style={{ fontSize: "0.78rem", background: "var(--surface-muted)", padding: "0.6rem", borderRadius: "6px" }}>
                <strong>Tool 7: Reflection & Synthesis</strong><br />
                Produces the final consensus verdict and evidence chain.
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
            The Decision Model acts as a clinical adjudicator that ingests the patient profile, multi-model probability scores, and XAI feature contributions to formulate an official SIU recommendation.
          </p>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem", marginBottom: "1rem" }}>
            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, color: "var(--accent)", marginBottom: "0.4rem" }}>
                OpenRouter Free Cloud Reasoning
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                Queries free-tier reasoning models (such as <code>nvidia/nemotron-3.5-lightning:free</code> or <code>openrouter/free</code>) using structured JSON schema output with strict temperature control. Formulates natural-language clinical justifications and SIU next steps.
              </p>
            </div>

            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, color: "var(--accent)", marginBottom: "0.4rem" }}>
                0.5ms Deterministic Offline Failover
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                If external API keys hit rate limits (HTTP 429), encounter network timeouts, or when evaluating in an air-gapped clinical environment, the engine seamlessly switches to the embedded deterministic Rule-Based Expert Adjudicator with zero downtime.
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
            Available in the <strong>Research & Viva</strong> tab. Designed for enterprise claim operations to evaluate incoming portfolios and detect forged documentation.
          </p>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, marginBottom: "0.4rem" }}>
                1. 20-Claim Batch Adjudication
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                Evaluates a simulated daily intake portfolio in under 2 seconds. Computes the <em>Simulated Financial Fraud Exposure</em> ($ billed on escalated claims) and groups claims into high-risk, review, and auto-approval buckets.
              </p>
            </div>

            <div style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem" }}>
              <h4 style={{ fontSize: "0.92rem", fontWeight: 700, marginBottom: "0.4rem" }}>
                2. CMS-1500 / UB-04 Invoicing Cross-Check
              </h4>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0, lineHeight: 1.5 }}>
                100 paired synthetic hospital billing statement PDFs (CPT codes, attending physician NPI, hospital address, and itemized charges). Features bi-modal cross-validation and SHA-256 digital seals to detect PDF alteration.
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
                🔬 Interactive End-to-End Pipeline Simulator & Detailed Execution Logs
              </h3>
              <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: "0.2rem 0 0 0" }}>
                Trace the journey of a claim through all 9 operational stages in real time.
              </p>
            </div>
            <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
              <select
                value={selectedDemoPreset}
                onChange={e => setSelectedDemoPreset(e.target.value)}
                style={{ fontSize: "0.8rem", padding: "0.35rem 0.6rem" }}
              >
                <option value="surgery">Surgery ($24,500 - Fraud)</option>
                <option value="pediatric">Pediatric Adult ($8,719 - Fraud)</option>
                <option value="routine">Routine Child ($380 - Legit)</option>
              </select>
              <button
                onClick={runPipelineSimulation}
                disabled={isSimulating}
                className="btn btn-primary"
                style={{ fontSize: "0.8rem", padding: "0.35rem 0.75rem" }}
              >
                {isSimulating ? "Simulating..." : "▶ Run Step-by-Step Trace"}
              </button>
            </div>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem", marginBottom: "1rem" }}>
            <div>
              <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: "0.3rem" }}>
                Input: Raw 13-Field Clinical Intake
              </div>
              <pre style={{ background: "#0f172a", color: "#38bdf8", padding: "0.75rem", borderRadius: "6px", fontSize: "0.72rem", overflowX: "auto", maxHeight: "200px" }}>
                {JSON.stringify(DEMO_PRESETS[selectedDemoPreset].raw13, null, 2)}
              </pre>
            </div>

            <div>
              <div style={{ fontSize: "0.8rem", fontWeight: 600, marginBottom: "0.3rem" }}>
                Output: Frozen 29-Feature Contract (Sample Dims)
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
                {simulationLog.length > 0 ? `${simulationLog.length} / 10 stages completed` : "Click Run to start"}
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
                  &gt; Pipeline simulator ready. Select a clinical scenario above and click &ldquo;Run Step-by-Step Trace&rdquo; to visualize the microsecond-level execution flow across all four paradigms.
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
                q: "Q3: Why did TabTransformer outperform standard MLP?",
                a: "Standard Multi-Layer Perceptrons treat one-hot encoded categories as flat vectors without structural relationship. TabTransformer converts discrete variables into high-dimensional embeddings and applies multi-head self-attention, allowing the network to contextualize demographic indicators within clinical specialties."
              },
              {
                q: "Q4: What ensures the OpenRouter Decision Model does not hallucinate during defense?",
                a: "Strict prompt grounding and deterministic failover. The prompt strictly limits the LLM to evidence in the patient profile, model probabilities, and XAI attributions. If OpenRouter is slow, unreachable, or rate-limited, the system falls back to a deterministic 0.5ms Rule-Based Expert Adjudicator."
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
