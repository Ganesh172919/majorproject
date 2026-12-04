import { ConsentFields } from "./ConsentFields"
import { emptyConsent } from "../lib/privacy"
import { useState } from "react"
import { demoSignIn, register, signIn, signOut, useAuth } from "../lib/auth"
import projectMark from "../../../Approch-1/webapp/static/project-mark.svg"

const EMPTY_ACCOUNT = { full_name: "", username: "", email: "", password: "", role: "Healthcare Fraud Analyst" }

export function AuthPanel({ compact, onNavigateAuth }: { compact?: boolean; onNavigateAuth?: () => void } = {}) {
  const { user, demoAvailable, checked } = useAuth()
  const [mode, setMode] = useState<"login" | "register">("login")
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [login, setLogin] = useState({ identifier: "", password: "" })
  const [account, setAccount] = useState(EMPTY_ACCOUNT)
  const [consent, setConsent] = useState(emptyConsent)

  const run = async (action: () => Promise<void>) => {
    setBusy(true)
    setError(null)
    setMessage(null)
    try {
      await action()
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed")
    } finally {
      setBusy(false)
    }
  }

  const chooseMode = (next: "login" | "register") => {
    setMode(next)
    setError(null)
    setMessage(null)
  }

  if (user) {
    return (
      <div className="auth-bar">
        <span className="auth-user" title={user.role}>{user.full_name || user.username}</span>
        <button type="button" className="auth-btn" onClick={() => void signOut()}>Sign out</button>
      </div>
    )
  }

  if (compact) {
    return (
      <div className="auth-bar">
        <button
          type="button"
          className="auth-btn"
          id="header-sign-in-btn"
          onClick={() => {
            if (onNavigateAuth) {
              onNavigateAuth()
            } else {
              const url = new URL(window.location.href)
              url.searchParams.set("tab", "auth")
              window.location.href = url.toString()
            }
          }}
        >
          Sign In
        </button>
      </div>
    )
  }

  return (
    <main className="auth-entry" aria-labelledby="auth-title">
      <section className="auth-dialog">
        <div className="auth-brand">
          <img src={projectMark} alt="" width="44" height="44" />
          <div>
            <h1 id="auth-title">Claim Fraud Lab</h1>
            <p>Sign in to evaluate claims and view your saved answers.</p>
          </div>
        </div>
        {!checked ? <p role="status">Checking session…</p> : (
          <>
            <div className="auth-tabs">
              <button type="button" disabled={busy} className={mode === "login" ? "active" : ""} onClick={() => chooseMode("login")}>Sign in</button>
              <button type="button" disabled={busy} className={mode === "register" ? "active" : ""} onClick={() => chooseMode("register")}>Create account</button>
            </div>
            {error && <p className="notice notice-error" role="alert">{error}</p>}
            {message && <p className="notice notice-info" role="status">{message}</p>}
            {mode === "login" ? (
              <form onSubmit={(event) => { event.preventDefault(); void run(() => signIn(login.identifier, login.password)) }}>
                <label className="form-label" htmlFor="auth-identifier">Username or email</label>
                <input id="auth-identifier" className="form-input" autoComplete="username" required maxLength={160} value={login.identifier}
                  onChange={(event) => setLogin({ ...login, identifier: event.target.value })} />
                <label className="form-label" htmlFor="auth-password">Password</label>
                <input id="auth-password" className="form-input" type="password" autoComplete="current-password" required maxLength={128} value={login.password}
                  onChange={(event) => setLogin({ ...login, password: event.target.value })} />
                <button className="btn-primary" type="submit" disabled={busy}>Sign in to account</button>
                {demoAvailable && (
                  <button className="auth-btn" type="button" disabled={busy} onClick={() => void run(demoSignIn)}>One-click demo reviewer (localhost)</button>
                )}
              </form>
            ) : (
              <form onSubmit={(event) => {
                event.preventDefault()
                void run(async () => {
                  const created = await register({ ...account, ...consent })
                  setLogin({ identifier: created.username, password: "" })
                  setAccount(EMPTY_ACCOUNT)
                  setMode("login")
                  setMessage("Account created. Sign in with your new password.")
                })
              }}>
                {([
                  ["full_name", "Full name", "text", "name", 2, 120],
                  ["username", "Username", "text", "username", 3, 60],
                  ["email", "Email", "email", "email", 5, 160],
                  ["role", "Role / title", "text", "organization-title", 0, 80],
                  ["password", "Password (min 8 characters)", "password", "new-password", 8, 128],
                ] as const).map(([key, label, type, autoComplete, minLength, maxLength]) => (
                  <div key={key}>
                    <label className="form-label" htmlFor={`auth-register-${key}`}>{label}</label>
                    <input id={`auth-register-${key}`} className="form-input" type={type} autoComplete={autoComplete}
                      required={key !== "role"} minLength={minLength} maxLength={maxLength}
                      value={account[key]} onChange={(event) => setAccount({ ...account, [key]: event.target.value })} />
                  </div>
                ))}
                <ConsentFields value={consent} onChange={setConsent} />
                <button className="btn-primary" type="submit" disabled={busy || !consent.consent_account || !consent.adult_confirmed || !consent.notice_version}>Create account</button>
              </form>
            )}
          </>
        )}
      </section>
    </main>
  )
}

/** Inline notice for pages whose session expires while a request is running. */
export function SignInRequired({ action }: { action: string }) {
  return <div className="notice notice-info">Sign in to {action}. Saved portal evaluations belong to your account.</div>
}
