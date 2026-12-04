import { ConsentFields } from "../components/ConsentFields"
import { AccountRights } from "../components/AccountRights"
import { emptyConsent } from "../lib/privacy"
import { apiFetch as fetch, apiErrorMessage } from "../lib/api"
import { formatMoney, formatPercentPoints, formatDateTime } from "../lib/format"
import React, { useState, useEffect } from "react"
import { refreshAuth, signOut as authSignOut, useAuth } from "../lib/auth"

interface UserProfile {
  id?: number
  username: string
  email: string
  full_name: string
  role: string
  created_at?: string
}

interface SavedEvaluation {
  id: string
  username: string
  paradigm: string
  model_name: string
  prediction: string
  fraud_score: number
  claim_amount: number
  patient_age: number
  provider_specialty: string
  claim_type: string
  details?: Record<string, unknown>
  created_at: string
}

interface SavedChat {
  target_scope?: string
  user_message?: string
  responses?: Record<string, { title?: string; answer?: string }>
  created_at?: string
}

type HistoryCursor = { claim?: number; chat?: number }

interface HistoryData {
  next_before_id?: number | null
  next_before_chat_id?: number | null
  user?: UserProfile
  claims_count?: number
  claims?: Array<{
    id?: number
    claim_reference?: string
    claim_amount?: number
    created_at?: string
    verdict?: string
    evaluations?: Array<{ model_name: string; fraud_probability: number }>
    agentic_audit?: { agentic_verdict?: string; agentic_risk_pct?: number; agentic_risk_score?: number }
  }>
  node_evaluations?: SavedEvaluation[]
  node_chats?: SavedChat[]
  chat_answers?: SavedChat[]
}

export function AuthPage() {
  const { user: authUser, demoAvailable } = useAuth()
  const [currentUser, setCurrentUser] = useState<UserProfile | null>(null)
  const [mode, setMode] = useState<"login" | "register">("login")
  const [historyPages, setHistoryPages] = useState<HistoryCursor[]>([{}])
  const [historyLoading, setHistoryLoading] = useState(false)
  const [history, setHistory] = useState<HistoryData | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)

  // Login form state
  const [loginIdentifier, setLoginIdentifier] = useState("")
  const [loginPassword, setLoginPassword] = useState("")

  // Register form state
  const [regFullName, setRegFullName] = useState("")
  const [regUsername, setRegUsername] = useState("")
  const [regEmail, setRegEmail] = useState("")
  const [regRole, setRegRole] = useState("Fraud Analyst")
  const [regPassword, setRegPassword] = useState("")
  const [regConsent, setRegConsent] = useState(emptyConsent)

  // Sync with global auth state
  useEffect(() => {
    if (!authUser) {
      setCurrentUser(null)
      setHistory(null)
    } else {
      checkCurrentUser()
    }
  }, [authUser])

  const checkCurrentUser = async () => {
    try {
      const res = await fetch("/api/auth/me", { credentials: "include" })
      if (res.ok) {
        const data = await res.json()
        if (data.authenticated && data.user) {
          setCurrentUser(data.user)
          loadHistory()
        } else {
          setCurrentUser(null)
        }
      }
    } catch {
      setCurrentUser(null)
    }
  }

  const loadHistory = async (cursor: HistoryCursor = {}, pages: HistoryCursor[] = [{}]) => {
    setHistoryLoading(true)
    try {
      const query = new URLSearchParams({ limit: '50' })
      if (cursor.claim) query.set('before_id', String(cursor.claim))
      if (cursor.chat) query.set('before_chat_id', String(cursor.chat))
      const res = await fetch('/api/claims/my-history?' + query, { credentials: 'same-origin' })
      if (res.ok) {
        const data = await res.json()
        setHistory(data)
        setHistoryPages(pages)
      }
    } catch {
      setError('Saved history is temporarily unavailable.')
    } finally {
      setHistoryLoading(false)
    }
  }

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    setSuccess(null)
    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ identifier: loginIdentifier, password: loginPassword }),
      })
      const data = await res.json()
      if (!res.ok) {
        setError(apiErrorMessage(data, "Sign in failed. Check credentials."))
        return
      }
      setCurrentUser(data.user)
      setSuccess(`Signed in as ${data.user.full_name || data.user.username}`)
      setLoginPassword("")
      loadHistory()
      void refreshAuth()
    } catch {
      setError("Failed to connect to authentication service.")
    } finally {
      setLoading(false)
    }
  }

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    setSuccess(null)
    try {
      const res = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          full_name: regFullName,
          username: regUsername,
          email: regEmail,
          role: regRole,
          password: regPassword,
          ...regConsent,
        }),
      })
      const data = await res.json()
      if (!res.ok) {
        setError(apiErrorMessage(data, "Account creation failed."))
        return
      }
      setCurrentUser(data.user)
      setSuccess(`Account created! Welcome, ${data.user.full_name}`)
      setRegPassword("")
      loadHistory()
      void refreshAuth()
    } catch {
      setError("Failed to connect to registration service.")
    } finally {
      setLoading(false)
    }
  }

  const handleLogout = async () => {
    try {
      await authSignOut()
    } catch {
      // ignore
    }
    setCurrentUser(null)
    setHistory(null)
    setSuccess("You have been signed out.")
  }

  return (
    <div>
      <div className="section-heading">
        <div className="section-heading-icon">🔐</div>
        <div>
          <h2>User Authentication &amp; Saved Model Answers</h2>
          <p className="page-description" style={{ margin: 0 }}>
            Sign in to preserve your cross-paradigm fraud evaluations, XAI reasoning, and multi-model chat answers across sessions.
          </p>
        </div>
      </div>

      {error && (
        <div className="notice notice-error" style={{ marginBottom: "1.25rem", padding: "0.85rem 1.2rem", background: "rgba(239, 68, 68, 0.12)", border: "1px solid rgba(239, 68, 68, 0.3)", borderRadius: "var(--radius-sm)", color: "#fca5a5" }}>
          <span>⚠️ {error}</span>
        </div>
      )}

      {success && (
        <div className="notice notice-success" style={{ marginBottom: "1.25rem", padding: "0.85rem 1.2rem", background: "rgba(16, 185, 129, 0.12)", border: "1px solid rgba(16, 185, 129, 0.3)", borderRadius: "var(--radius-sm)", color: "#6ee7b7" }}>
          <span>✅ {success}</span>
        </div>
      )}

      {currentUser ? (
        <div style={{ display: "grid", gap: "1.5rem" }}>
          {/* User Profile Card */}
          <div className="card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
            <div>
              <div style={{ display: "flex", alignItems: "center", gap: "0.6rem", marginBottom: "0.3rem" }}>
                <span style={{ fontSize: "1.3rem" }}>👤</span>
                <h3 style={{ fontSize: "1.15rem", fontWeight: 700, margin: 0 }}>{currentUser.full_name || currentUser.username}</h3>
                <span className="model-badge badge-ml">{currentUser.role || "Investigator"}</span>
              </div>
              <p style={{ margin: 0, fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                Username: <code>{currentUser.username}</code> &bull; Email: <code>{currentUser.email}</code>
              </p>
            </div>
            <div style={{ display: "flex", gap: "0.6rem" }}>
              <button
                type="button"
                onClick={() => void loadHistory()}
                className="btn-primary"
                style={{ width: "auto", padding: "0.5rem 1rem", fontSize: "0.82rem" }}
              >
                🔄 Refresh History
              </button>
              <button
                id="auth-page-signout-btn"
                type="button"
                onClick={handleLogout}
                style={{
                  background: "rgba(239, 68, 68, 0.18)",
                  border: "1px solid rgba(239, 68, 68, 0.35)",
                  color: "#fca5a5",
                  padding: "0.5rem 1rem",
                  borderRadius: "var(--radius-sm)",
                  cursor: "pointer",
                  fontWeight: 600,
                  fontSize: "0.82rem",
                }}
              >
                🚪 Sign Out
              </button>
            </div>
          </div>

          <AccountRights />
          <div className="history-pagination">
            <button className="btn-secondary" disabled={historyLoading || historyPages.length <= 1} onClick={() => {
              const pages = historyPages.slice(0, -1); void loadHistory(pages[pages.length - 1], pages)
            }}>Newer history</button>
            <span>Page {historyPages.length}; up to 50 claims and 50 chats per page</span>
            <button className="btn-secondary" disabled={historyLoading || !(history?.next_before_id || history?.next_before_chat_id)} onClick={() => {
              const next = { claim: history?.next_before_id ?? 1, chat: history?.next_before_chat_id ?? 1 }
              void loadHistory(next, [...historyPages, next])
            }}>Older history</button>
          </div>
          {/* Saved History Content */}
          <div className="card">
            <h3 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
              Saved Fraud Evaluations ({(history?.node_evaluations?.length ?? 0) + (history?.claims?.length ?? 0)})
            </h3>
            {(!history?.node_evaluations || history.node_evaluations.length === 0) &&
             (!history?.claims || history.claims.length === 0) ? (
              <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", fontStyle: "italic" }}>
                No saved claim evaluations. Evaluations submitted through the research portal are stored here. Single-model previews are not automatically saved.
              </p>
            ) : (
              <div style={{ display: "grid", gap: "0.75rem" }}>
                {(history.claims || []).map((claim, index) => (
                  <article key={`portal-${claim.id ?? index}`} className="card">
                    <strong>{claim.claim_reference || `Saved claim ${index + 1}`}</strong>
                    <p>{formatMoney(claim.claim_amount)} · Study route: {claim.verdict || 'Not recorded'}</p>
                    <ul>{(claim.evaluations || []).map(evaluation => <li key={evaluation.model_name}>{evaluation.model_name}: {formatPercentPoints((evaluation.fraud_probability * 100), 1)} model score</li>)}</ul>
                  </article>
                ))}
                {(history.node_evaluations || []).map((ev) => (
                  <div
                    key={ev.id}
                    style={{
                      background: "var(--bg-raised)",
                      border: "1px solid var(--border)",
                      borderRadius: "var(--radius-sm)",
                      padding: "0.85rem 1.1rem",
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      flexWrap: "wrap",
                      gap: "0.5rem",
                    }}
                  >
                    <div>
                      <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.25rem" }}>
                        <strong>{ev.model_name}</strong>
                        <span className={`model-badge ${ev.prediction === "Fraud" ? "badge-ai" : "badge-dl"}`}>
                          {ev.prediction} ({formatPercentPoints((ev.fraud_score * 100), 1)})
                        </span>
                        <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>{ev.paradigm}</span>
                      </div>
                      <div style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                        Amount: {formatMoney(ev.claim_amount)} &bull; Age: {ev.patient_age} &bull; Specialty: {ev.provider_specialty} &bull; Type: {ev.claim_type}
                      </div>
                    </div>
                    <div style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>
                      {formatDateTime(ev.created_at)}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* Saved Multi-Model Chat Exchanges */}
            <h3 style={{ fontSize: "1.05rem", fontWeight: 700, marginTop: "1.5rem", marginBottom: "0.75rem" }}>
              Saved Multi-Model Q&amp;A Answers ({(history?.chat_answers || history?.node_chats || []).length})
            </h3>
            {(!history?.chat_answers || history.chat_answers.length === 0) &&
             (!history?.node_chats || history.node_chats.length === 0) ? (
              <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", fontStyle: "italic" }}>
                No multi-model chat answers saved yet. Use the bottom right chat icon or &quot;Talk with All Models&quot; to ask questions.
              </p>
            ) : (
              <div style={{ display: "grid", gap: "0.75rem" }}>
                {(history.chat_answers || history.node_chats || []).map((chat, idx) => (
                  <div
                    key={idx}
                    style={{
                      background: "var(--bg-raised)",
                      border: "1px solid var(--border)",
                      borderRadius: "var(--radius-sm)",
                      padding: "0.85rem 1.1rem",
                    }}
                  >
                    <div style={{ fontWeight: 600, fontSize: "0.85rem", marginBottom: "0.4rem", color: "var(--accent)" }}>
                      Q: {chat.user_message}
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "0.5rem" }}>
                      {Object.entries(chat.responses || {}).map(([key, val]) => (
                        <div
                          key={key}
                          style={{
                            background: "var(--bg-card)",
                            border: "1px solid var(--border)",
                            borderRadius: "var(--radius-sm)",
                            padding: "0.6rem 0.8rem",
                            fontSize: "0.78rem",
                          }}
                        >
                          <div style={{ fontWeight: 700, marginBottom: "0.2rem" }}>{val.title || key}</div>
                          <div style={{ color: "var(--text-secondary)", lineHeight: 1.5 }}>{val.answer}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : (
        /* Auth Form Card */
        <div style={{ maxWidth: "480px", margin: "0 auto" }}>
          <div className="card">
            <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1.5rem" }}>
              <button
                type="button"
                onClick={() => setMode("login")}
                className={`nav-tab ${mode === "login" ? "active" : ""}`}
                style={{ flex: 1, textAlign: "center" }}
              >
                Sign In
              </button>
              <button
                type="button"
                onClick={() => setMode("register")}
                className={`nav-tab ${mode === "register" ? "active" : ""}`}
                style={{ flex: 1, textAlign: "center" }}
              >
                Create Account
              </button>
            </div>

            {mode === "login" ? (
              <form onSubmit={handleLogin} style={{ display: "grid", gap: "1rem" }}>
                <div className="form-group">
                  <label className="form-label" htmlFor="login-id">Username or Email</label>
                  <input
                    id="login-id"
                    type="text"
                    required
                    className="form-input"
                    value={loginIdentifier}
                    onChange={(e) => setLoginIdentifier(e.target.value)}
                    placeholder="e.g. ganesh or researcher@iiitdwd.ac.in"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label" htmlFor="login-pwd">Password</label>
                  <input
                    id="login-pwd"
                    type="password"
                    required
                    className="form-input"
                    value={loginPassword}
                    onChange={(e) => setLoginPassword(e.target.value)}
                    placeholder="••••••••"
                  />
                </div>
                <button className="btn-primary" type="submit" disabled={loading}>
                  {loading ? "Signing In…" : "🔑 Sign In"}
                </button>
                <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", textAlign: "center" }}>
                  {demoAvailable && <>Default research demo: <code>ganesh</code> / <code>iiitdwd2026</code></>}
                </div>
              </form>
            ) : (
              <form onSubmit={handleRegister} style={{ display: "grid", gap: "1rem" }}>
                <div className="form-group">
                  <label className="form-label" htmlFor="reg-name">Full Name</label>
                  <input
                    id="reg-name"
                    type="text"
                    required
                    className="form-input"
                    value={regFullName}
                    onChange={(e) => setRegFullName(e.target.value)}
                    placeholder="e.g. J. Ganesh"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label" htmlFor="reg-user">Username</label>
                  <input
                    id="reg-user"
                    type="text"
                    required
                    className="form-input"
                    value={regUsername}
                    onChange={(e) => setRegUsername(e.target.value)}
                    placeholder="e.g. ganesh23"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label" htmlFor="reg-email">Email Address</label>
                  <input
                    id="reg-email"
                    type="email"
                    required
                    className="form-input"
                    value={regEmail}
                    onChange={(e) => setRegEmail(e.target.value)}
                    placeholder="e.g. 23bds024@iiitdwd.ac.in"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label" htmlFor="reg-role">Role</label>
                  <select
                    id="reg-role"
                    className="form-select"
                    value={regRole}
                    onChange={(e) => setRegRole(e.target.value)}
                  >
                    <option value="Fraud Analyst">Fraud Analyst</option>
                    <option value="SIU Investigator">SIU Investigator</option>
                    <option value="Academic Researcher">Academic Researcher</option>
                    <option value="Adjudication Officer">Adjudication Officer</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label" htmlFor="reg-pwd">Password</label>
                  <input
                    id="reg-pwd"
                    type="password"
                    required
                    className="form-input"
                    value={regPassword}
                    onChange={(e) => setRegPassword(e.target.value)}
                    placeholder="At least 8 characters"
                  />
                </div>
                <ConsentFields value={regConsent} onChange={setRegConsent} />
                <button className="btn-primary" type="submit" disabled={loading || !regConsent.consent_account || !regConsent.adult_confirmed || !regConsent.notice_version}>
                  {loading ? "Creating Account…" : "✨ Create Account"}
                </button>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
