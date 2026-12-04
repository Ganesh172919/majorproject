/** Portal-backed authentication. Standalone storage is a loopback-only development fallback. */
import { Router, type NextFunction, type Request, type Response } from 'express'
import crypto from 'node:crypto'
import { readFile, writeFile, rename, mkdir, unlink } from 'node:fs/promises'
import os from 'node:os'
import path from 'node:path'
import { promisify } from 'node:util'
import { AuthCache } from '../shared/authCache.js'
import { fallbackEnabled, demoEnabled, sessionSecret, integer } from '../shared/config.js'
import { upstreamFetch } from '../shared/upstream.js'
import { BusyError } from '../shared/concurrency.js'
import { loginLimit, registerLimit } from '../shared/rateLimits.js'
import { requestToUnits, responseToInr } from '../shared/currency.js'

const router = Router()
const storePath = process.env.AUTH_FALLBACK_STORE_PATH ?? path.join(os.tmpdir(), 'iiitdwd_fraud_node_auth.json')
const scrypt = promisify(crypto.scrypt)
const tokenTtl = 12 * 60 * 60 * 1000
interface User { id?: number; username: string; email: string; full_name: string; role: string; [key: string]: unknown }
interface StoredUser extends User { password_hash: string; created_at: string }
export interface SavedEvaluationItem {
  id: string; username: string; paradigm: string; model_name: string; prediction: string; fraud_score: number;
  claim_amount: number; patient_age: number; provider_specialty: string; claim_type: string;
  details?: Record<string, unknown>; created_at: string
}
interface Store {
  users: StoredUser[]; evaluations: SavedEvaluationItem[];
  chats: Array<{ id: string; username: string; target_scope: string; user_message: string; responses: Record<string, unknown>; created_at: string }>
}
export const authCache = new AuthCache<User>(integer('AUTH_CACHE_TTL_SECONDS', 30, 3600) * 1000, 5000)
class AccountUnavailable extends Error {}
export function isLoopback(address: string | undefined) {
  return !!address && (address === '127.0.0.1' || address === '::1' || address === '::ffff:127.0.0.1')
}
const canFallback = (req: Request) => fallbackEnabled && isLoopback(req.socket.remoteAddress)
const cookieHeader = (req: Request) => req.headers.cookie ?? ''
export function parseCookies(header: string) {
  const result: Record<string, string> = {}
  for (const part of header.split(';')) {
    const index = part.indexOf('=')
    if (index < 1) continue
    try { result[part.slice(0, index).trim()] = decodeURIComponent(part.slice(index + 1).trim()) } catch { /* malformed cookie is unauthenticated */ }
  }
  return result
}
function publicUser(user: User): User {
  return Object.fromEntries(['id','username','email','full_name','role','created_at','last_login','preferred_locale'].filter(key => user[key] !== undefined).map(key => [key, user[key]])) as User
}
async function loadStore(): Promise<Store> {
  try {
    const value = JSON.parse(await readFile(storePath, 'utf8'))
    if (!Array.isArray(value.users) || !Array.isArray(value.evaluations) || !Array.isArray(value.chats)) throw new Error('Invalid fallback store')
    return value
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') return { users: [], evaluations: [], chats: [] }
    throw error
  }
}
let storeWrites: Promise<unknown> = Promise.resolve()
async function mutateStore<T>(mutate: (store: Store) => Promise<T> | T): Promise<T> {
  const operation = storeWrites.then(async () => {
    const store = await loadStore()
    const result = await mutate(store)
    await mkdir(path.dirname(storePath), { recursive: true })
    const temporary = `${storePath}.${crypto.randomUUID()}.tmp`
    try {
      await writeFile(temporary, JSON.stringify(store), { flag: 'wx', mode: 0o600 })
      for (let attempt = 0; ; attempt++) {
        try { await rename(temporary, storePath); break } catch (error) {
          if ((error as NodeJS.ErrnoException).code !== 'EPERM' || attempt >= 10) throw error
          await new Promise(resolve => setTimeout(resolve, 50))
        }
      }
    } finally { await unlink(temporary).catch(() => undefined) }
    return result
  })
  storeWrites = operation.catch(() => undefined)
  return operation
}
async function hashPassword(password: string, salt = crypto.randomBytes(16).toString('hex')) {
  const key = await scrypt(password, salt, 64) as Buffer
  return `${salt}:${key.toString('hex')}`
}
async function verifyPassword(password: string, encoded: string) {
  const [salt, expected] = encoded.split(':')
  if (!salt || !/^[0-9a-f]{128}$/i.test(expected ?? '')) return false
  const given = await scrypt(password, salt, 64) as Buffer
  return crypto.timingSafeEqual(given, Buffer.from(expected, 'hex'))
}
function signToken(username: string) {
  const payload = Buffer.from(JSON.stringify({ u: username, ts: Date.now() })).toString('base64url')
  return `node.${payload}.${crypto.createHmac('sha256', sessionSecret).update(payload).digest('base64url')}`
}
function verifyToken(token: string | undefined) {
  if (!token || token.length > 512) return null
  const [prefix, payload, signature, extra] = token.split('.')
  if (prefix !== 'node' || !payload || !signature || extra ||
      !/^[A-Za-z0-9_-]+$/.test(payload) || !/^[A-Za-z0-9_-]{43}$/.test(signature)) return null
  const expected = crypto.createHmac('sha256', sessionSecret).update(payload).digest('base64url')
  if (signature.length !== expected.length || !crypto.timingSafeEqual(Buffer.from(signature), Buffer.from(expected))) return null
  try {
    const value = JSON.parse(Buffer.from(payload, 'base64url').toString('utf8'))
    if (typeof value.ts !== 'number' || value.ts > Date.now() + 60_000 || Date.now() - value.ts > tokenTtl) return null
    return typeof value.u === 'string' ? value.u : null
  } catch { return null }
}
async function fallbackUser(req: Request) {
  if (!canFallback(req)) return null
  const cookies = parseCookies(cookieHeader(req))
  const username = verifyToken(cookies.node_hf_session ?? cookies.hf_session)
  if (!username) return null
  return (await loadStore()).users.find(user => user.username === username) ?? null
}
function setFallbackCookie(res: Response, user: User, req: Request) {
  res.cookie('node_hf_session', signToken(user.username), { httpOnly: true, sameSite: 'lax', secure: req.secure, maxAge: tokenTtl })
}
function forwardCookies(upstream: globalThis.Response, res: Response, req: Request) {
  const cookies = upstream.headers.getSetCookie().map(cookie => req.secure && !/;\s*Secure(?:;|$)/i.test(cookie) ? cookie + '; Secure' : cookie)
  if (cookies.length) res.setHeader('Set-Cookie', cookies)
}
async function portal(req: Request, route: string, method = 'GET') {
  return upstreamFetch('portal', route, {
    method, headers: { cookie: cookieHeader(req), 'content-type': 'application/json', 'user-agent': req.header('user-agent') ?? 'local-gateway',
      'x-forwarded-proto': req.secure ? 'https' : 'http' },
    ...(method === 'GET' ? {} : { body: JSON.stringify(req.body ?? {}) }), signal: AbortSignal.timeout(20_000),
  })
}
async function unifiedUser(req: Request) {
  const load = async () => {
    let response: globalThis.Response
    try { response = await portal(req, '/api/auth/me') } catch (error) {
      if (error instanceof BusyError) throw error
      throw new AccountUnavailable()
    }
    if (response.status >= 500) throw new AccountUnavailable()
    if (!response.ok) return null
    const result = await response.json() as { authenticated?: boolean; user?: User }
    return result.authenticated && result.user ? publicUser(result.user) : null
  }
  return cookieHeader(req) ? authCache.resolve(cookieHeader(req), load) : load()
}
function unavailable(res: Response, error?: unknown) {
  if (error instanceof BusyError) {
    res.setHeader('Retry-After', '1').status(503).json({ error_code: 'BUSY', retry_after_s: 1, error: error.message })
  } else res.status(503).json({ error_code: 'ACCOUNT_SERVICE_UNAVAILABLE', error: 'The account service is unavailable. Retry shortly.' })
}
export async function requireAuth(req: Request, res: Response, next: NextFunction) {
  let failure: unknown
  try {
    const user = await unifiedUser(req)
    if (user) { res.locals.user = user; next(); return }
  } catch (error) { failure = error }
  try {
    const user = await fallbackUser(req)
    if (user) { res.locals.user = publicUser(user); res.locals.authSource = 'node-fallback'; next(); return }
  } catch (error) { failure = error }
  if (failure) { unavailable(res, failure); return }
  res.status(401).json({ detail: 'Sign in to run the models. Every portal evaluation belongs to your account.' })
}

router.post('/auth/login', loginLimit, async (req: Request, res: Response) => {
  try {
    const upstream = await portal(req, '/api/auth/login', 'POST')
    if (upstream.status < 500) {
      authCache.evict(cookieHeader(req)); forwardCookies(upstream, res, req)
      res.status(upstream.status).json(await upstream.json()); return
    }
  } catch (error) { if (error instanceof BusyError) { unavailable(res, error); return } }
  if (!canFallback(req)) { unavailable(res); return }
  const identifier = String(req.body?.identifier ?? '').trim().toLowerCase()
  const password = String(req.body?.password ?? '')
  const user = (await loadStore()).users.find(row => row.username.toLowerCase() === identifier || row.email.toLowerCase() === identifier)
  if (!user || !await verifyPassword(password, user.password_hash)) {
    // An unavailable portal must not be reported as a bad portal password.
    unavailable(res); return
  }
  setFallbackCookie(res, user, req)
  res.json({ success: true, user: publicUser(user), store: 'node-fallback' })
})
router.post('/auth/register', registerLimit, async (req: Request, res: Response) => {
  try {
    const upstream = await portal(req, '/api/auth/register', 'POST')
    if (upstream.status < 500) { forwardCookies(upstream, res, req); res.status(upstream.status).json(await upstream.json()); return }
  } catch (error) { if (error instanceof BusyError) { unavailable(res, error); return } }
  if (!canFallback(req)) { unavailable(res); return }
  const username = String(req.body?.username ?? '').trim().toLowerCase()
  const email = String(req.body?.email ?? '').trim().toLowerCase()
  const password = String(req.body?.password ?? '')
  const fullName = String(req.body?.full_name ?? '').trim()
  if (!/^[a-z0-9_]{3,60}$/.test(username) || email.length > 160 || !email.includes('@') || password.length < 8 || password.length > 128 || fullName.length < 2 || fullName.length > 120) {
    res.status(400).json({ error: 'Provide a valid username, email, full name and password of at least 8 characters.' }); return
  }
  const encoded = await hashPassword(password)
  const created = await mutateStore(store => {
    if (store.users.some(user => user.username === username || user.email === email)) return null
    const user: StoredUser = { id: Math.max(0, ...store.users.map(row => row.id ?? 0)) + 1, username, email, full_name: fullName,
      role: String(req.body?.role ?? 'Fraud Analyst').slice(0, 80), password_hash: encoded, created_at: new Date().toISOString() }
    store.users.push(user); return user
  })
  if (!created) { res.status(400).json({ error: 'An account with this username or email already exists.' }); return }
  if (req.body?.sign_in !== false) setFallbackCookie(res, created, req)
  res.json({ success: true, user: publicUser(created), store: 'node-fallback' })
})
router.post('/auth/demo', async (req: Request, res: Response) => {
  if (!demoEnabled || !isLoopback(req.socket.remoteAddress)) { res.status(403).json({ detail: 'Demo sign-in is disabled.' }); return }
  try {
    const upstream = await portal(req, '/api/auth/demo', 'POST')
    if (upstream.status < 500) { forwardCookies(upstream, res, req); res.status(upstream.status).json(await upstream.json()); return }
  } catch (error) { if (error instanceof BusyError) { unavailable(res, error); return } }
  if (!canFallback(req)) { unavailable(res); return }
  const encoded = await hashPassword(crypto.randomBytes(32).toString('hex'))
  const user = await mutateStore(store => {
    const existing = store.users.find(row => row.username === 'dev_auditor')
    if (existing) return existing
    const created: StoredUser = { id: Math.max(0, ...store.users.map(row => row.id ?? 0)) + 1, username: 'dev_auditor',
      full_name: 'Local Demo Reviewer', email: 'fixture@example.invalid', role: 'Demo Analyst', password_hash: encoded, created_at: new Date().toISOString() }
    store.users.push(created); return created
  })
  setFallbackCookie(res, user, req)
  res.json({ success: true, user: publicUser(user), demo: true, store: 'node-fallback' })
})
router.post('/auth/logout', async (req: Request, res: Response) => {
  authCache.evict(cookieHeader(req))
  let success = false
  try {
    const upstream = await portal(req, '/api/auth/logout', 'POST')
    success = upstream.ok; forwardCookies(upstream, res, req)
  } catch { /* The current browser cookie is still cleared. */ }
  res.clearCookie('node_hf_session'); res.clearCookie('hf_session')
  res.status(success ? 200 : 503).json(success ? { success: true } : { success: false, error_code: 'ACCOUNT_SERVICE_UNAVAILABLE', error: 'Browser signed out; server-side revocation could not be confirmed.' })
})
router.post('/auth/logout-others', requireAuth, async (req: Request, res: Response) => {
  try {
    const upstream = await portal(req, '/api/auth/logout-others', 'POST')
    if (upstream.ok) authCache.clear()
    res.status(upstream.status).json(await upstream.json())
  } catch (error) { unavailable(res, error) }
})
router.get('/auth/me', async (req: Request, res: Response) => {
  res.setHeader('Cache-Control', 'no-store')
  try {
    const user = await unifiedUser(req)
    if (user) { res.json({ authenticated: true, user, demo_login_available: demoEnabled && isLoopback(req.socket.remoteAddress) }); return }
  } catch (error) {
    const user = await fallbackUser(req)
    if (user) { res.json({ authenticated: true, user: publicUser(user), source: 'node-fallback' }); return }
    unavailable(res, error); return
  }
  const user = await fallbackUser(req)
  res.json({ authenticated: !!user, user: user ? publicUser(user) : null, demo_login_available: demoEnabled && isLoopback(req.socket.remoteAddress) })
})
router.get('/privacy/notice', async (req: Request, res: Response) => {
  try {
    const upstream = await portal(req, '/api/privacy/notice')
    res.setHeader('Cache-Control', 'no-store')
    res.status(upstream.status).json(await upstream.json())
  } catch (error) { unavailable(res, error) }
})
for (const [method, route] of [['get', '/me/consents'], ['get', '/me/export'], ['put', '/me/consents/cloud'], ['patch', '/me'], ['delete', '/me']] as const) {
  router[method](route, requireAuth, async (req: Request, res: Response) => {
    if (res.locals.authSource === 'node-fallback') {
      res.status(503).json({ error: 'Privacy controls require the account service; retry when it is available.' }); return
    }
    try {
      const upstream = await portal(req, '/api' + route, method.toUpperCase())
      forwardCookies(upstream, res, req)
      res.setHeader('Cache-Control', 'no-store')
      if (route === '/me/export') res.setHeader('Content-Disposition', 'attachment; filename="my-research-data.json"')
      if (upstream.ok && method !== 'get') authCache.clear()
      res.status(upstream.status).json(await upstream.json())
    } catch (error) { unavailable(res, error) }
  })
}
router.get('/claims/my-history', requireAuth, async (req: Request, res: Response) => {
  res.setHeader('Cache-Control', 'no-store')
  if (res.locals.authSource !== 'node-fallback') {
    const query = new URLSearchParams()
    for (const key of ['limit', 'before_id', 'before_chat_id']) if (typeof req.query[key] === 'string') query.set(key, req.query[key] as string)
    try {
      const upstream = await portal(req, `/api/claims/my-history?${query}`)
      const data = await upstream.json()
      res.status(upstream.status).json(upstream.ok ? responseToInr(data, 'history') : data); return
    } catch (error) { unavailable(res, error); return }
  }
  const store = await loadStore()
  const username = res.locals.user.username
  const count = Math.min(200, Math.max(1, Number(req.query.limit) || 50))
  const evaluations = store.evaluations.filter(row => row.username === username).slice(0, count)
  const chats = store.chats.filter(row => row.username === username).slice(0, count)
  res.json(responseToInr({ user: res.locals.user, claims: [], node_evaluations: evaluations, chat_answers: chats, next_before_id: null }, 'history'))
})
router.post('/auth/save-evaluation', requireAuth, async (req: Request, res: Response) => {
  if (!canFallback(req) || res.locals.authSource !== 'node-fallback') {
    res.status(409).json({ error_code: 'PREVIEW_NOT_PERSISTED', error: 'Use a portal evaluation to save measured model outputs. Single-model previews are not automatically saved.' }); return
  }
  const raw = req.body ?? {}
  if (!Number.isFinite(raw.fraud_score) || raw.fraud_score < 0 || raw.fraud_score > 1 || !Number.isFinite(raw.claim_amount)) {
    res.status(400).json({ error: 'A finite model score and amount are required.' }); return
  }
  const body = requestToUnits(raw)
  const username = res.locals.user.username
  const item: SavedEvaluationItem = { id: crypto.randomUUID(), username, paradigm: String(body.paradigm ?? 'Preview').slice(0, 40),
    model_name: String(body.model_name ?? 'Unverified client preview').slice(0, 80), prediction: String(body.prediction ?? 'Unverified').slice(0, 40),
    fraud_score: body.fraud_score, claim_amount: body.claim_amount, patient_age: Number(body.patient_age) || 0,
    provider_specialty: String(body.provider_specialty ?? '').slice(0, 80), claim_type: String(body.claim_type ?? '').slice(0, 40), created_at: new Date().toISOString() }
  await mutateStore(store => {
    store.evaluations.unshift(item)
    let seen = 0
    store.evaluations = store.evaluations.filter(row => row.username !== username || ++seen <= 200)
  })
  res.json(responseToInr({ success: true, saved: item, evidence_source: 'client_supplied_preview' }, 'save_preview'))
})
export async function recordNodeChatExchange(username: string, target: string, message: string, responses: Record<string, unknown>) {
  if (!fallbackEnabled) return
  await mutateStore(store => {
    store.chats.unshift({ id: crypto.randomUUID(), username, target_scope: target.slice(0, 40), user_message: message.slice(0, 2000), responses, created_at: new Date().toISOString() })
    let seen = 0
    store.chats = store.chats.filter(row => row.username !== username || ++seen <= 100)
  })
}
export default router
