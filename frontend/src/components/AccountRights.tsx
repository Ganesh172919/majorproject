import { useEffect, useState, type FormEvent } from 'react'
import { apiFetch } from '../lib/api'
import { refreshAuth, markSignedOut, useAuth } from '../lib/auth'
import { usePrivacyNotice } from '../lib/privacy'

export function AccountRights() {
  const { user } = useAuth()
  const notice = usePrivacyNotice()
  const [cloud, setCloud] = useState(false)
  const [ready, setReady] = useState(false)
  const [name, setName] = useState(user?.full_name ?? '')
  const [email, setEmail] = useState(user?.email ?? '')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    void apiFetch('/api/me/consents', { signal: controller.signal }).then(async response => {
      if (response.ok) { setCloud(Boolean((await response.json()).choices.cloud_summary)); setReady(true) }
    }).catch(() => undefined)
    return () => controller.abort()
  }, [user?.id])
  const run = async (action: () => Promise<void>) => {
    setBusy(true); setMessage('')
    try { await action() } catch (error) { setMessage(error instanceof Error ? error.message : 'Account operation failed') }
    finally { setBusy(false) }
  }
  const checked = async (response: Response) => {
    const data = await response.json()
    if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : data.error ?? 'Account operation failed')
    return data
  }
  const updateCloud = (granted: boolean) => void run(async () => {
    await checked(await apiFetch('/api/me/consents/cloud', { method: 'PUT', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ granted, notice_version: notice?.version }) }))
    setCloud(granted); setMessage(granted ? 'Optional cloud-summary consent granted.' : 'Cloud consent withdrawn. Subsequent requests use local processing.')
  })
  const correct = (event: FormEvent) => {
    event.preventDefault(); void run(async () => {
      await checked(await apiFetch('/api/me', { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ full_name: name, email }) }))
      await refreshAuth(); setMessage('Profile corrected.')
    })
  }
  const erase = (event: FormEvent) => {
    event.preventDefault(); void run(async () => {
      const data = await checked(await apiFetch('/api/me', { method: 'DELETE', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ password }) }))
      setPassword(''); window.alert(`Active account records erased. Receipt: ${data.erasure_receipt}`); markSignedOut()
    })
  }
  return <section className="card account-rights">
    <h3>Privacy and account controls</h3>
    <p><a href="/?tab=privacy">Privacy notice (draft)</a> · <a href="/api/me/export" download>Download my data (JSON)</a></p>
    {message && <p role="status">{message}</p>}
    <label><input type="checkbox" checked={cloud} disabled={busy || !ready || !notice} onChange={event => updateCloud(event.target.checked)} /> Allow optional de-identified cloud evidence summaries</label>
    <p>Uncheck to withdraw. Local inference remains available. Raw document images are never sent.</p>
    <form onSubmit={correct} className="form-grid">
      <label>Full name<input className="form-input" value={name} minLength={2} maxLength={120} required onChange={event => setName(event.target.value)} /></label>
      <label>Email<input className="form-input" type="email" value={email} maxLength={160} required onChange={event => setEmail(event.target.value)} /></label>
      <button className="btn-secondary" type="submit" disabled={busy}>Save profile correction</button>
    </form>
    <details><summary>Erase my account and active records</summary>
      <p>This removes your active sessions, owned claims, evaluations, chats and consent records. Synthetic benchmarks stay. Backups require operator handling.</p>
      <form onSubmit={erase}>
        <label>Confirm your password<input className="form-input" type="password" autoComplete="current-password" required maxLength={128} value={password} onChange={event => setPassword(event.target.value)} /></label>
        <button className="btn-secondary" type="submit" disabled={busy || !password}>Erase my account</button>
      </form>
    </details>
  </section>
}
