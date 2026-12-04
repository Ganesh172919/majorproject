import { apiFetch as fetch } from "../lib/api"
import { MajorResearchStudy } from '../components/MajorResearchStudy'
import { PublicationStudy } from '../components/PublicationStudy'
import { formatMoney, formatDate, formatPercentPoints } from "../lib/format"
import { usePlatformConfig } from "../lib/platform"
import React, { useState, useEffect, useRef } from "react"
import { useAuth } from "../lib/auth"
import { SignInRequired } from "../components/AuthPanel"
import { PublicDataPanel } from "../components/PublicDataPanel"

interface BatchClaim {
  claim_id?: number
  claim_reference?: string
  PatientAge: number
  PatientGender: string
  PatientIncome: number
  PatientMaritalStatus: string
  PatientEmploymentStatus: string
  ProviderSpecialty: string
  ClaimType: string
  ClaimSubmissionMethod: string
  ClaimAmount: number
  ClaimDate: string
  Cluster: number
  ground_truth?: string
  evaluated_score?: number
  evaluated_verdict?: string
}

interface BillData {
  claim_id: number | string
  claim_reference: string
  hospital_name: string
  patient_name: string
  admission_date: string
  discharge_date: string
  diagnosis_primary: string
  icd10_code: string
  line_items: Array<{
    cpt_code: string
    package_code?: string
    description: string
    quantity: number
    unit_price: number
    total: number
  }>
  total_billed: number
  tamper_hash: string
  is_flagged: boolean
  anomaly_notes: string[]
}

const VIVA_QUESTIONS = [
  {
    category: "1. Data Engineering & Imbalance Mitigation",
    q: "Why was ClaimStatus strictly excluded from all training and inference features?",
    a: "ClaimStatus (Approved, Denied or Pending) is a post-adjudication field. It is excluded from all feature vectors because it is unavailable at claim intake and risks target leakage. Identifiers and the outcome label are excluded too."
  },
  {
    category: "1. Data Engineering & Imbalance Mitigation",
    q: "What is the class imbalance ratio in the dataset, and how is it addressed across paradigms?",
    a: "The workbook has 270 fraud labels and 4,230 legitimate labels: 6% prevalence and approximately 15.7 legitimate rows per fraud row. Training scripts use class weighting where configured. Shared-benchmark model selection uses validation average precision; decision thresholds maximize validation F1. Test labels do not select thresholds."
  },
  {
    category: "1. Data Engineering & Imbalance Mitigation",
    q: "What is the frozen 29-feature transformation contract?",
    a: "The baseline vector contains three scaled numeric fields, 22 one-hot indicators, Cluster and three date components: 29 dimensions. The intake contract removes the unexplained Cluster field, leaving 28. Preprocessing is fitted only on training rows. Each experimental regime has its own frozen train-fitted artifact."
  },
  {
    category: "2. Approach 1: Classical Machine Learning & XAI",
    q: "Why does Random Forest / XGBoost achieve higher PR-AUC than linear baselines?",
    a: "Trees can recover amount/income thresholds efficiently. A post-hoc depth-two tree matches all 4,500 workbook labels using those two fields. This shortcut helps explain high internal scores; it does not establish clinical fraud detection or how the labels were generated. Amount- and income-removal experiments test this dependence."
  },
  {
    category: "2. Approach 1: Classical Machine Learning & XAI",
    q: "How is Explainable AI (XAI) computed in real-time without latency spikes?",
    a: "The original evaluator uses grouped feature-replacement sensitivity, which is neither SHAP nor a causal explanation. Claim Intelligence separately computes TreeSHAP for the served intake XGBoost model and reports its numerical additivity error. Latency depends on the model and workload and is measured in the execution log."
  },
  {
    category: "3. Approach 2: Deep Learning Architectures",
    q: "How does the Unsupervised Autoencoder detect fraudulent claims?",
    a: "The Autoencoder learns reconstruction on legitimate training claims and uses a fitted validation reconstruction threshold. Its error is an anomaly signal, not a calibrated fraud probability. The legacy held-out fraud F1 is only 0.0299, so the experiment reports its failure rather than treating unusual inputs as proven fraud."
  },
  {
    category: "3. Approach 2: Deep Learning Architectures",
    q: "Why was TabTransformer implemented alongside feedforward MLPs?",
    a: "This project's TabTransformer-inspired network projects each encoded scalar feature into a token, applies two attention layers, flattens the tokens and uses an MLP head. It consumes the frozen 29-feature vector. It is an experimental comparator, and does not establish superiority over the tree baselines."
  },
  {
    category: "4. Approach 3: Agentic AI & Reasoning Graph",
    q: "What is the architectural role of Agent K in the multi-agent ecosystem?",
    a: "Agent K follows a bounded tool graph: normalize the claim, score models, apply study rules, retrieve training-only neighbors, compare evidence and attach explanations. Conditional counterfactual checks probe disagreement or borderline cases. Its output routes a claim to human review; it does not adjudicate real insurance claims."
  },
  {
    category: "4. Approach 3: Agentic AI & Reasoning Graph",
    q: "Why are agent tools executed deterministically with SHA-256 audit trails?",
    a: "Recorded tool inputs, rule codes, model versions and measured timings make a run easier to inspect and reproduce. SQLite is an editable local database, not an immutable or independently notarized ledger. Hashes identify content; they do not certify authenticity, legal compliance or a correct fraud determination."
  },
  {
    category: "5. Production Deployment & Tier-2 Decision Intelligence",
    q: "What happens if OpenRouter API calls experience external network timeouts or rate limits?",
    a: "Bounded provider attempts can fall back to labelled local study rules. The response records provider attempts and the fallback reason. A local fallback is not a successful cloud inference or a calibrated clinical decision. Service availability and end-to-end latency still require measurement under load."
  },
  {
    category: "5. Production Deployment & Tier-2 Decision Intelligence",
    q: "How is user authentication enforced across the multi-service topology?",
    a: "The browser receives an opaque hf_session token in an HttpOnly cookie. The portal stores its SHA-256 digest and expiry in SQLite; passwords use PBKDF2-SHA256 with 600,000 iterations. The gateway validates sessions through the portal. Invalid sessions return 401; account-service failures must be distinguished from invalid credentials."
  }
]

export function ResearchPage() {
  const { portal_url: portalUrl } = usePlatformConfig()
  const [subTab, setSubTab] = useState<"deliverables" | "viva" | "logbook" | "batch" | "billing" | "public-data">("deliverables")
  const [searchViva, setSearchViva] = useState("")
  const [expandedQ, setExpandedQ] = useState<number | null>(null)
  
  // Batch triage state
  const [batchClaims, setBatchClaims] = useState<BatchClaim[]>([])
  const [batchLoading, setBatchLoading] = useState(false)
  const [batchEvaluating, setBatchEvaluating] = useState(false)
  const [batchResults, setBatchResults] = useState<any[] | null>(null)
  const [batchError, setBatchError] = useState<string | null>(null)

  // Billing state
  const [selectedBillId, setSelectedBillId] = useState<string | number>("BENCH-1001")
  const [billData, setBillData] = useState<BillData | null>(null)
  const [billVerifyResult, setBillVerifyResult] = useState<any | null>(null)
  const [billLoading, setBillLoading] = useState(false)
  const [billChoices, setBillChoices] = useState<Array<{id: number; claim_reference: string; claim_amount: number; ground_truth_label: number}>>([])
  const [billError, setBillError] = useState<string | null>(null)
  const billRequest = useRef(0)

  const { user } = useAuth()

  // Load sample portfolio
  const loadPortfolio = async () => {
    setBatchLoading(true)
    setBatchError(null)
    try {
      const res = await fetch("/api/batch/sample-portfolio")
      const data = await res.json()
      if (Array.isArray(data)) {
        setBatchClaims(data)
      } else {
        setBatchError("Unable to load portfolio format.")
      }
    } catch {
      setBatchError("Failed to fetch sample portfolio from backend gateway.")
    } finally {
      setBatchLoading(false)
    }
  }

  // Evaluate batch claims
  const handleBatchEvaluate = async () => {
    if (!batchClaims.length) return
    setBatchEvaluating(true)
    setBatchError(null)
    try {
      const res = await fetch("/api/batch/evaluate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ claims: batchClaims })
      })
      const data = await res.json()
      if (res.ok && (data?.adjudicated_claims || data?.results)) {
        setBatchResults(data.adjudicated_claims || data.results)
      } else {
        setBatchError(data?.error ?? "Batch evaluation was not completed.")
      }
    } catch {
      setBatchError("Network error during batch evaluation.")
    } finally {
      setBatchEvaluating(false)
    }
  }

  // Load sample bill
  const loadBill = async (id: string | number) => {
    const sequence = ++billRequest.current
    setBillLoading(true)
    setBillError(null)
    setBillData(null)
    setBillVerifyResult(null)
    setSelectedBillId(id)
    try {
      const [res, verifyRes] = await Promise.all([
        fetch(`/api/benchmark/bills/${encodeURIComponent(id)}`),
        fetch(`/api/benchmark/bills/${encodeURIComponent(id)}/verify`),
      ])
      if (!res.ok || !verifyRes.ok) throw new Error('Billing record or verification is unavailable.')
      const [data, verification] = await Promise.all([res.json(), verifyRes.json()])
      if (sequence !== billRequest.current) return
      setBillData(data)
      setBillVerifyResult(verification)
    } catch {
      if (sequence === billRequest.current) setBillError('Unable to load this billing record and its document checks.')
    } finally {
      if (sequence === billRequest.current) setBillLoading(false)
    }
  }

  useEffect(() => {
    if (subTab === "batch" && batchClaims.length === 0) {
      loadPortfolio()
    }
    if (subTab === "billing" && !billData) {
      loadBill("BENCH-1001")
      fetch('/api/benchmark/all').then(async response => {
        if (!response.ok) throw new Error('Benchmark catalog unavailable')
        const rows = await response.json()
        if (!Array.isArray(rows)) throw new Error('Invalid benchmark catalog')
        setBillChoices(rows)
      }).catch(() => setBillError('Unable to load the benchmark catalog.'))
    }
  }, [subTab])

  const filteredViva = VIVA_QUESTIONS.filter(
    item =>
      item.q.toLowerCase().includes(searchViva.toLowerCase()) ||
      item.a.toLowerCase().includes(searchViva.toLowerCase()) ||
      item.category.toLowerCase().includes(searchViva.toLowerCase())
  )

  return (
    <div>
      <div className="section-heading">
        <div className="section-heading-icon">📚</div>
        <div>
          <h2>Academic Research, IEEE Deliverables & Technical Defense</h2>
          <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginTop: "0.2rem" }}>
            IIIT Dharwad · B.Tech Major Project · Department of Data Science & Artificial Intelligence
          </div>
        </div>
      </div>

      <p className="page-description">
        Internal research manuscript, viva questions, engineering milestones, batch triage and synthetic billing-document checks. Publication, clinical validity and regulatory compliance are not established.
      </p>

      {/* Sub-tab navigation */}
      <MajorResearchStudy />
      <PublicationStudy />
      <div className="inner-tabs" style={{ marginBottom: "1.5rem" }}>
        <button className={`inner-tab ${subTab === "public-data" ? "active" : ""}`} onClick={() => setSubTab("public-data")}>Public Data &amp; Validation</button>
        <button
          className={`inner-tab ${subTab === "deliverables" ? "active" : ""}`}
          onClick={() => setSubTab("deliverables")}
        >
          📄 IEEE Paper & Downloads
        </button>
        <button
          className={`inner-tab ${subTab === "viva" ? "active" : ""}`}
          onClick={() => setSubTab("viva")}
        >
          🎓 Viva-Voce Defense ({VIVA_QUESTIONS.length} Q&amp;A)
        </button>
        <button
          className={`inner-tab ${subTab === "logbook" ? "active" : ""}`}
          onClick={() => setSubTab("logbook")}
        >
          📅 Project Logbook & Team
        </button>
        <button
          className={`inner-tab ${subTab === "batch" ? "active" : ""}`}
          onClick={() => setSubTab("batch")}
        >
          ⚡ Live Batch Portfolio Triage
        </button>
        <button
          className={`inner-tab ${subTab === "billing" ? "active" : ""}`}
          onClick={() => setSubTab("billing")}
        >
          🏥 Hospital Invoicing & Audit
        </button>
      </div>

      {/* ── SubTab 1: Deliverables & IEEE Paper ─────────────────────────── */}
      {subTab === "public-data" && <PublicDataPanel />}
      {subTab === "deliverables" && (
        <div>
          <div className="grid-2col" style={{ marginBottom: "1.5rem" }}>
            <div className="card">
              <h3 style={{ fontSize: "1.1rem", marginBottom: "0.75rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
                <span>📄</span> Research manuscript (IEEE-style layout)
              </h3>
              <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", lineHeight: "1.5", marginBottom: "1rem" }}>
            IEEE-style methods manuscript on matched routing policies and explanation-integrity stress tests. Reports eight policies, fifteen controlled fault families and retained blind spots, with a synchronized editable Word companion. Broader model experiments remain in the project report.
              </p>
              <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
                <a
                  href={`${portalUrl}/?workspace=library&doc=paper`}
                  className="btn-primary"
                  style={{ textDecoration: "none", display: "inline-flex", alignItems: "center", gap: "0.5rem" }}
                >
                  <span>📄</span> Read IEEE Paper
                </a>
                <a
                  href={`${portalUrl}/?workspace=library&doc=latex`}
                  className="btn-secondary"
                  style={{ textDecoration: "none", display: "inline-flex", alignItems: "center", gap: "0.5rem" }}
                >
                  <span>📝</span> View LaTeX Source
                </a>
              </div>
            </div>

            <div className="card">
              <h3 style={{ fontSize: "1.1rem", marginBottom: "0.75rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
                <span>📦</span> Complete Academic Submission Package
              </h3>
              <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", lineHeight: "1.5", marginBottom: "1rem" }}>
            Submission archive with shareable project source, model checkpoints, measured reports and reproduction tools. Private claim records are excluded. See its manifest for the exact inventory and exclusions.
              </p>
              <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
                <a
                  href="/api/package/zip"
                  download="Submission_Package.zip"
                  className="btn-primary"
                  style={{ textDecoration: "none", display: "inline-flex", alignItems: "center", gap: "0.5rem", background: "var(--primary)" }}
                >
                  <span>📦</span> Download Submission ZIP
                </a>
                <a
                  href={`${portalUrl}/?workspace=library&doc=report`}
                  className="btn-secondary"
                  style={{ textDecoration: "none", display: "inline-flex", alignItems: "center", gap: "0.5rem" }}
                >
                  <span>📘</span> Read Project Report
                </a>
                <a
                  href={`${portalUrl}/?workspace=library&doc=presentation`}
                  className="btn-secondary"
                  style={{ textDecoration: "none", display: "inline-flex", alignItems: "center", gap: "0.5rem" }}
                >
                  <span>📊</span> View Slides
                </a>
              </div>
            </div>
          </div>

          {/* Academic Team Information Card */}
          <div className="card" style={{ marginBottom: "1.5rem" }}>
            <h3 style={{ fontSize: "1.05rem", marginBottom: "1rem" }}>🎓 Research Authorship & Institutional Affiliation</h3>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "1rem" }}>
              <div style={{ padding: "0.75rem", background: "var(--surface-muted)", borderRadius: "var(--radius-sm)", border: "1px solid var(--border)" }}>
                <div style={{ fontWeight: 600, color: "var(--text-primary)" }}>J. Ganesh (23BDS024)</div>
                <div style={{ fontSize: "0.8rem", color: "var(--accent)", marginTop: "0.2rem" }}>Approach 1 Lead (Classical ML & XAI)</div>
                <div style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginTop: "0.25rem" }}>Feature contract, six tabular classifiers, XAI and manuscript</div>
              </div>

              <div style={{ padding: "0.75rem", background: "var(--surface-muted)", borderRadius: "var(--radius-sm)", border: "1px solid var(--border)" }}>
                <div style={{ fontWeight: 600, color: "var(--text-primary)" }}>M. Jagadeshwar (23BDS033)</div>
                <div style={{ fontSize: "0.8rem", color: "var(--accent)", marginTop: "0.2rem" }}>Approach 2 & Full-Stack Lead</div>
                <div style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginTop: "0.25rem" }}>Five PyTorch architectures, Node.js gateway and React interface</div>
              </div>

              <div style={{ padding: "0.75rem", background: "var(--surface-muted)", borderRadius: "var(--radius-sm)", border: "1px solid var(--border)" }}>
                <div style={{ fontWeight: 600, color: "var(--text-primary)" }}>B. Varshith (23BDS011)</div>
                <div style={{ fontSize: "0.8rem", color: "var(--accent)", marginTop: "0.2rem" }}>Approach 3 Lead (Agentic AI)</div>
                <div style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginTop: "0.25rem" }}>Independent agent chain, Agent K workflow and audit traces</div>
              </div>
            </div>

            <div style={{ marginTop: "1rem", paddingTop: "0.75rem", borderTop: "1px solid var(--border)", fontSize: "0.8rem", color: "var(--text-secondary)" }}>
              <strong>Faculty Advisor:</strong> Prof. Ramesh Athe (<code>ramesh@iiitdwd.ac.in</code>) · Department of Data Science and Artificial Intelligence (DSAI), Indian Institute of Information Technology (IIIT) Dharwad, Karnataka, India.
            </div>
          </div>
        </div>
      )}

      {/* ── SubTab 2: Viva-Voce Technical Defense ───────────────────────── */}
      {subTab === "viva" && (
        <div>
          <div className="card" style={{ marginBottom: "1rem" }}>
            <div style={{ display: "flex", gap: "1rem", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
              <div>
                <h3 style={{ fontSize: "1.05rem" }}>Technical Examiner Question Bank</h3>
                <div style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                  {VIVA_QUESTIONS.length} questions grounded in the current code and measured evidence.
                </div>
              </div>
              <input
                type="text"
                placeholder="🔍 Search questions or keywords..."
                value={searchViva}
                onChange={e => setSearchViva(e.target.value)}
                className="form-input"
                style={{ maxWidth: "300px" }}
              />
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            {filteredViva.map((item, idx) => {
              const isOpen = expandedQ === idx
              return (
                <button
                  type="button" aria-expanded={isOpen}
                  key={idx}
                  className="card viva-card"
                  style={{
                    cursor: "pointer",
                    borderLeft: isOpen ? "4px solid var(--accent)" : "4px solid transparent",
                    transition: "all 0.15s ease"
                  }}
                  onClick={() => setExpandedQ(isOpen ? null : idx)}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "1rem" }}>
                    <div>
                      <span style={{ fontSize: "0.72rem", fontWeight: 700, color: "var(--accent)", textTransform: "uppercase" }}>
                        {item.category}
                      </span>
                      <h4 style={{ fontSize: "0.92rem", fontWeight: 600, color: "var(--text-primary)", marginTop: "0.2rem" }}>
                        Q{idx + 1}: {item.q}
                      </h4>
                    </div>
                    <span style={{ fontSize: "1.1rem", color: "var(--text-muted)" }}>{isOpen ? "▲" : "▼"}</span>
                  </div>

                  {isOpen && (
                    <div style={{ marginTop: "0.75rem", paddingTop: "0.75rem", borderTop: "1px solid var(--border)", fontSize: "0.85rem", color: "var(--text-secondary)", lineHeight: "1.6" }}>
                      <strong>Examiner-Ready Answer:</strong> {item.a}
                    </div>
                  )}
                </button>
              )
            })}
          </div>
        </div>
      )}

      {/* ── SubTab 3: Weekly Engineering Logbook ────────────────────────── */}
      {subTab === "logbook" && (
        <div className="card">
          <h3 style={{ fontSize: "1.1rem", marginBottom: "0.5rem" }}>📅 Weekly Engineering Milestones (Weeks 1 to 12)</h3>
          <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginBottom: "1.25rem" }}>
            Proposed teaching and logbook sequence. Dates, hours and individual contributions require confirmation from the students and adviser; this display is not an attendance or completion record.
          </p>

          <div style={{ borderLeft: "2px solid var(--border-strong)", paddingLeft: "1.25rem", marginLeft: "0.5rem" }}>
            <div style={{ marginBottom: "1.5rem", position: "relative" }}>
              <div style={{ position: "absolute", left: "-1.65rem", top: "0.2rem", width: "10px", height: "10px", borderRadius: "50%", background: "var(--accent)" }} />
              <div style={{ fontWeight: 700, fontSize: "0.9rem" }}>Weeks 1–3 (Sept 2026): Data Ingestion & Leakage Elimination</div>
              <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)", marginTop: "0.25rem" }}>
                Identified class imbalance (~15.7:1); strictly removed <code>ClaimStatus</code> to eliminate target leakage; established frozen 29-feature contract with scikit-learn ColumnTransformer.
              </div>
            </div>

            <div style={{ marginBottom: "1.5rem", position: "relative" }}>
              <div style={{ position: "absolute", left: "-1.65rem", top: "0.2rem", width: "10px", height: "10px", borderRadius: "50%", background: "var(--accent)" }} />
              <div style={{ fontWeight: 700, fontSize: "0.9rem" }}>Weeks 4–6 (Oct 2026): Approach 1 Classical ML & Local XAI</div>
              <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)", marginTop: "0.25rem" }}>
                Six tabular classifiers (Random Forest, XGBoost, histogram gradient boosting, SVM, Logistic Regression and DenseMLP); measured feature sensitivity explanations. Timing depends on operation and host load.
              </div>
            </div>

            <div style={{ marginBottom: "1.5rem", position: "relative" }}>
              <div style={{ position: "absolute", left: "-1.65rem", top: "0.2rem", width: "10px", height: "10px", borderRadius: "50%", background: "var(--accent)" }} />
              <div style={{ fontWeight: 700, fontSize: "0.9rem" }}>Weeks 7–9 (Late Oct 2026): Approach 2 Deep Learning & PyTorch</div>
              <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)", marginTop: "0.25rem" }}>
                Implemented 5 PyTorch comparators (MLP, ResidualMLP, CNN1D, TabTransformer-inspired network and Autoencoder). The Autoencoder uses a fitted reconstruction threshold and is not a calibrated fraud classifier.
              </div>
            </div>

            <div style={{ marginBottom: "1rem", position: "relative" }}>
              <div style={{ position: "absolute", left: "-1.65rem", top: "0.2rem", width: "10px", height: "10px", borderRadius: "50%", background: "var(--accent)" }} />
              <div style={{ fontWeight: 700, fontSize: "0.9rem" }}>Weeks 10–12 (Nov 2026): Approach 3 Agentic AI, Tier-2 LLM & Master Package</div>
              <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)", marginTop: "0.25rem" }}>
                Independent six-stage rule pipeline and Agent K seven-tool investigation with counterfactual sensitivity; optional structured cloud evidence with labelled local review; portable submission archive with an external checksum and manifest.
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ── SubTab 4: Live Batch Portfolio Triage ────────────────────────── */}
      {subTab === "batch" && (
        <div>
          <div className="card" style={{ marginBottom: "1rem" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
              <div>
                <h3 style={{ fontSize: "1.05rem" }}>Study Portfolio Triage (20 Benchmark Claims)</h3>
                <div style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
                  Synthetic benchmark inputs and uncalibrated scores support human review. No output approves payment or establishes fraud.
                </div>
              </div>
              <div style={{ display: "flex", gap: "0.5rem" }}>
                <button className="btn-secondary" onClick={loadPortfolio} disabled={batchLoading}>
                  {batchLoading ? "Reloading..." : "🔄 Refresh Portfolio"}
                </button>
                <button
                  className="btn-primary"
                  onClick={handleBatchEvaluate}
                  disabled={batchEvaluating || batchClaims.length === 0 || !user}
                >
                  {batchEvaluating ? <><span className="spinner" /> Evaluating...</> : user ? "⚡ Evaluate Portfolio" : "🔒 Sign in to Evaluate"}
                </button>
              </div>
            </div>

            {batchError && (
              <div className="notice notice-error" style={{ marginTop: "1rem" }}>
                <span>⚠️</span><span>{batchError}</span>
              </div>
            )}
            {!user && <div style={{ marginTop: "1rem" }}><SignInRequired action="run batch portfolio evaluation" /></div>}
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Ref ID</th>
                  <th>Claim Type</th>
                  <th>Specialty</th>
                  <th>Amount</th>
                  <th>Patient Age</th>
                  <th>Income</th>
                  <th>Submission</th>
                  <th>Benchmark Truth</th>
                  {batchResults && <th>Evaluated Risk</th>}
                  {batchResults && <th>Verdict</th>}
                </tr>
              </thead>
              <tbody>
                {batchClaims.map((claim, idx) => {
                  const evalResult = batchResults ? batchResults[idx] : null
                  const score = typeof evalResult?.consensus_risk_pct === "number"
                    ? evalResult.consensus_risk_pct
                    : typeof evalResult?.fraud_score === "number"
                    ? evalResult.fraud_score * 100
                    : typeof evalResult?.risk_score === "number"
                    ? evalResult.risk_score * 100
                    : null
                  const isHighRisk = score !== null && score >= 50
                  const policyCode = evalResult?.verdict
                  const verdictText = score === null ? "Unavailable"
                    : policyCode === "APPROVED" ? "Routine human review"
                    : policyCode === "ESCALATED_TO_SIU" ? "Specialist human review"
                    : "Manual human review"
                  return (
                    <tr key={idx}>
                      <td style={{ fontWeight: 600 }}>{claim.claim_reference ?? `CLM-${claim.claim_id ?? idx + 1}`}</td>
                      <td>{claim.ClaimType}</td>
                      <td>{claim.ProviderSpecialty}</td>
                      <td>{formatMoney(claim.ClaimAmount)}</td>
                      <td>{claim.PatientAge}y</td>
                      <td>{formatMoney(claim.PatientIncome)}</td>
                      <td>{claim.ClaimSubmissionMethod}</td>
                      <td>
                        <span className={`badge ${claim.ground_truth === "Fraud" ? "badge-fraud" : "badge-legit"}`}>
                          {claim.ground_truth ?? "Unknown"}
                        </span>
                      </td>
                      {batchResults && (
                        <td>
                          {score !== null ? (
                            <span style={{ fontWeight: 700, color: isHighRisk ? "var(--danger)" : "var(--success)" }}>
                              {formatPercentPoints(score, 1)}
                            </span>
                          ) : "—"}
                        </td>
                      )}
                      {batchResults && (
                        <td>
                          <span title={policyCode ? `Study policy code: ${policyCode}` : undefined} className={`badge ${isHighRisk ? "badge-fraud" : "badge-legit"}`}>
                            {verdictText}
                          </span>
                        </td>
                      )}
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── SubTab 5: Hospital Invoicing & Audit ─────────────────────────── */}
      {subTab === "billing" && (
        <div>
          <div className="card" style={{ marginBottom: "1rem" }}>
            <h3 style={{ fontSize: "1.05rem", marginBottom: "0.5rem" }}>🏥 Hospital bill and claim form comparison</h3>
            <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginBottom: "1rem" }}>
              Synthetic demonstration documents. Line items and INR PDFs are illustrative allocations of the tabular total. Verification checks the unchanged archived source PDF. A checksum identifies file bytes; it does not prove authenticity or clinical validity.
            </p>
            {billError && <p role="alert">{billError}</p>}
            <label htmlFor="benchmark-bill">Benchmark bill</label>
            <select id="benchmark-bill" className="form-select" value={selectedBillId} onChange={event => void loadBill(event.target.value)}>
              {billChoices.map(sample => <option key={sample.id} value={sample.claim_reference}>{sample.claim_reference} · {formatMoney(sample.claim_amount)}</option>)}
            </select>

            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
              <span style={{ fontSize: "0.85rem", fontWeight: 600 }}>Select Benchmark Bill:</span>
              {billChoices.slice(0, 8).map(sample => (
                <button
                  key={sample.id}
                  onClick={() => loadBill(sample.claim_reference)}
                  className={`inner-tab ${selectedBillId === sample.claim_reference ? "active" : ""}`}
                  style={{
                    padding: "0.35rem 0.65rem",
                    fontSize: "0.8rem",
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "0.35rem"
                  }}
                >
                  <span style={{ fontWeight: 600 }}>{sample.claim_reference}</span>
                  <span style={{
                    fontSize: "0.68rem",
                    padding: "0.1rem 0.35rem",
                    borderRadius: "4px",
                    background: "var(--bg-raised)",
                    color: "var(--text-secondary)",
                    fontWeight: 600
                  }}>
                    {sample.ground_truth_label === 1 ? 'Fraud benchmark label' : 'Legitimate benchmark label'}
                  </span>
                  <span style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>{formatMoney(sample.claim_amount)}</span>
                </button>
              ))}
            </div>
          </div>

          {billData ? (
            <div className="predict-layout">
              <div className="card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", borderBottom: "1px solid var(--border)", paddingBottom: "0.75rem", marginBottom: "0.75rem" }}>
                  <div>
                    <h4 style={{ fontSize: "1.05rem", fontWeight: 700 }}>{billData.hospital_name}</h4>
                    <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "0.2rem" }}>
                      Patient: <strong style={{ color: "var(--text)" }}>{billData.patient_name}</strong> · Primary ICD-10: <code>{billData.icd10_code}</code> ({billData.diagnosis_primary})
                    </div>
                  </div>
                  <div style={{ textAlign: "right", display: "flex", flexDirection: "column", alignItems: "flex-end", gap: "0.4rem" }}>
                    <div style={{ fontSize: "1.2rem", fontWeight: 700, color: "var(--accent)" }}>
                      {formatMoney(billData.total_billed)}
                    </div>
                    <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                      <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                        Claim Ref: <code>{billData.claim_reference}</code>
                      </span>
                      <a
                        href={`/api/benchmark/bills/${encodeURIComponent(selectedBillId)}/pdf`}
                        className="btn btn-secondary"
                        style={{ fontSize: "0.75rem", padding: "0.25rem 0.6rem" }}
                      >
                        📄 Download INR bill
                      </a>
                    </div>
                  </div>
                </div>

                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Procedure / package code</th>
                        <th>Description</th>
                        <th>Qty</th>
                        <th>Unit Price</th>
                        <th>Line Total</th>
                      </tr>
                    </thead>
                    <tbody>
                      {billData.line_items?.map((item, i) => (
                        <tr key={i}>
                          <td><code>{item.package_code ?? item.cpt_code}</code></td>
                          <td>{item.description}</td>
                          <td>{item.quantity}</td>
                          <td>{formatMoney(item.unit_price)}</td>
                          <td style={{ fontWeight: 600 }}>{formatMoney(item.total)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div style={{ marginTop: "1rem", fontSize: "0.75rem", color: "var(--text-muted)", wordBreak: "break-all" }}>
                  <strong>Archived source PDF SHA-256:</strong> <code>{billData.tamper_hash}</code>
                </div>
              </div>

              {/* Verification Panel */}
              <div className="result-panel">
                <div className="result-verdict">
                  <div className="verdict-icon">
                    🔎
                  </div>
                  <div>
                    <div className="verdict-label">Document-to-claim comparison</div>
                    <div className="verdict-value">
                      {!billVerifyResult?.verified ? 'Not verified' : billVerifyResult.discrepancies_count > 0 ? 'Discrepancies found' : 'Parsed fields consistent'}
                    </div>
                  </div>
                </div>

                <div className="result-meta">
                  <div className="result-meta-row">
                    <span className="result-meta-key">Study consistency score</span>
                    <span className="result-meta-value">
                      {typeof billVerifyResult?.integrity_score === 'number' ? `${billVerifyResult.integrity_score} / 100` : 'Unavailable'}
                    </span>
                  </div>
                  <div className="result-meta-row">
                    <span className="result-meta-key">Measured field discrepancies</span>
                    <span className="result-meta-value">
                      {billVerifyResult?.verified ? billVerifyResult.discrepancies_count : 'Unavailable'}
                    </span>
                  </div>
                  <div className="result-meta-row">
                    <span className="result-meta-key">Arithmetic, duplicates and coding</span>
                    <span className="result-meta-value">
                      Not assessed by this endpoint
                    </span>
                  </div>
                </div>

                {billVerifyResult?.discrepancies?.length > 0 && (
                  <div style={{ marginTop: "1rem" }}>
                    <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "var(--danger)", marginBottom: "0.4rem" }}>
                      Measured document discrepancies:
                    </div>
                    <ul style={{ fontSize: "0.8rem", color: "var(--text-secondary)", paddingLeft: "1.2rem", margin: 0 }}>
                      {billVerifyResult.discrepancies.map((finding: {description?: string; field?: string}, i: number) => (
                        <li key={i}>{finding.field}: {finding.description || 'Extraction unavailable'}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="card placeholder-center">
              <div className="placeholder-icon">🏥</div>
              <div className="placeholder-title">Select a benchmark bill</div>
              <div className="placeholder-text">Click any bill above to inspect clinical line items and arithmetic verification.</div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
