/**
 * User authentication & personal saved-history routes for Node API (:3000).
 *
 * Strategy:
 *   1. Primary proxy to the Unified FastAPI Hub (:8001), forwarding `hf_session`
 *      cookies so React (:5173) and Port 8001 share the exact SQLite account & history.
 *   2. Standalone Node fallback store (os.tmpdir()/iiitdwd_node_auth.json + scrypt)
 *      when :8001 is temporarily offline, plus merged client-saved ML/DL/Agentic runs.
 */

import { Router, type NextFunction, type Request, type Response } from "express"
import crypto from "crypto"
import fs from "fs"
import os from "os"
import path from "path"

const router = Router()

const UNIFIED_URL = process.env.UNIFIED_WEBAPP_URL ?? "http://127.0.0.1:8001"
const FALLBACK_STORE_PATH = path.join(os.tmpdir(), "iiitdwd_fraud_node_auth.json")
const FALLBACK_SECRET = process.env.SESSION_SECRET ?? "iiitdwd-miniproject2-dev-secret"

interface StoredUser {
  id: number
  username: string
  email: string
  full_name: string
  role: string
  password_hash: string
  created_at: string
}

export interface SavedEvaluationItem {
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

interface FallbackStore {
  users: StoredUser[]
  evaluations: SavedEvaluationItem[]
  chats: Array<{
    id: string
    username: string
    target_scope: string
    user_message: string
    responses: Record<string, unknown>
    created_at: string
  }>
}

function loadStore(): FallbackStore {
  try {
    if (fs.existsSync(FALLBACK_STORE_PATH)) {
      const parsed = JSON.parse(fs.readFileSync(FALLBACK_STORE_PATH, "utf-8"))
      return {
        users: Array.isArray(parsed.users) ? parsed.users : [],
        evaluations: Array.isArray(parsed.evaluations) ? parsed.evaluations : [],
        chats: Array.isArray(parsed.chats) ? parsed.chats : [],
      }
    }
  } catch {
    // ignore corrupt fallback file
  }
  return { users: [], evaluations: [], chats: [] }
}

function saveStore(store: FallbackStore): void {
  try {
    fs.writeFileSync(FALLBACK_STORE_PATH, JSON.stringify(store, null, 2), "utf-8")
  } catch {
    // ignore disk write issues in read-only sandboxes
  }
}

function hashPassword(password: string, salt?: string): string {
  const s = salt ?? crypto.randomBytes(16).toString("hex")
  const derived = crypto.scryptSync(password, s, 64).toString("hex")
  return `${s}:${derived}`
}

function verifyPassword(password: string, storedHash: string): boolean {
  const [salt, keyHex] = storedHash.split(":")
  if (!salt || !keyHex) return false
  const derived = crypto.scryptSync(password, salt, 64).toString("hex")
  return crypto.timingSafeEqual(Buffer.from(keyHex, "hex"), Buffer.from(derived, "hex"))
}

function parseCookies(cookieHeader: string | undefined): Record<string, string> {
  const out: Record<string, string> = {}
  if (!cookieHeader) return out
  for (const part of cookieHeader.split(";")) {
    const idx = part.indexOf("=")
    if (idx > 0) {
      const k = part.slice(0, idx).trim()
      const v = part.slice(idx + 1).trim()
      out[k] = decodeURIComponent(v)
    }
  }
  return out
}

// Fallback tokens expire after the same 12 hours as portal sessions.
const FALLBACK_TOKEN_TTL_MS = 12 * 60 * 60 * 1000

function signFallbackToken(username: string): string {
  const payload = Buffer.from(JSON.stringify({ u: username, ts: Date.now() })).toString("base64url")
  const sig = crypto.createHmac("sha256", FALLBACK_SECRET).update(payload).digest("base64url")
  return `node.${payload}.${sig}`
}

function verifyFallbackToken(token: string | undefined): string | null {
  if (!token || !token.startsWith("node.")) return null
  const parts = token.split(".")
  if (parts.length !== 3) return null
  const [, payload, sig] = parts
  const expected = crypto.createHmac("sha256", FALLBACK_SECRET).update(payload).digest("base64url")
  const given = Buffer.from(sig)
  const wanted = Buffer.from(expected)
  // Constant-time comparison so the signature cannot be guessed byte by byte.
  if (given.length !== wanted.length || !crypto.timingSafeEqual(given, wanted)) return null
  try {
    const parsed = JSON.parse(Buffer.from(payload, "base64url").toString("utf-8"))
    if (typeof parsed.ts !== "number" || Date.now() - parsed.ts > FALLBACK_TOKEN_TTL_MS) return null
    return typeof parsed.u === "string" ? parsed.u : null
  } catch {
    return null
  }
}

function sanitizeUser(u: StoredUser) {
  return {
    id: u.id,
    username: u.username,
    email: u.email,
    full_name: u.full_name,
    role: u.role,
    created_at: u.created_at,
  }
}

function forwardSetCookies(upstream: globalThis.Response, res: Response): void {
  const headersAny = upstream.headers as unknown as { getSetCookie?: () => string[] }
  const cookies = headersAny.getSetCookie?.()
  if (cookies && cookies.length > 0) {
    res.setHeader("Set-Cookie", cookies)
    return
  }
  const single = upstream.headers.get("set-cookie")
  if (single) {
    res.setHeader("Set-Cookie", single)
  }
}

async function resolveFallbackUser(req: Request): Promise<StoredUser | null> {
  const cookies = parseCookies(req.headers.cookie)
  const uname = verifyFallbackToken(cookies["node_hf_session"] ?? cookies["hf_session"])
  if (!uname) return null
  const store = loadStore()
  return store.users.find((u) => u.username === uname) ?? null
}

async function resolveUnifiedUser(req: Request): Promise<{ username: string; email: string; full_name: string; role: string } | null> {
  try {
    const res = await fetch(`${UNIFIED_URL}/api/auth/me`, {
      headers: { cookie: req.headers.cookie ?? "" },
      signal: AbortSignal.timeout(2500),
    })
    if (res.ok) {
      const data = (await res.json()) as { authenticated?: boolean; user?: any }
      if (data.authenticated && data.user) return data.user
    }
  } catch {
    // unified offline
  }
  const fb = await resolveFallbackUser(req)
  return fb ? sanitizeUser(fb) : null
}

export function recordNodeChatExchange(
  username: string,
  targetScope: string,
  userMessage: string,
  responses: Record<string, unknown>,
): void {
  const store = loadStore()
  store.chats.unshift({
    id: crypto.randomUUID(),
    username,
    target_scope: targetScope,
    user_message: userMessage,
    responses,
    created_at: new Date().toISOString(),
  })
  store.chats = store.chats.slice(0, 100)
  saveStore(store)
}

/**
 * Express guard for model-running routes. A request passes when the portal
 * (:8001) recognises its `hf_session` cookie or when it carries a valid,
 * unexpired Node fallback token. The user is attached as `res.locals.user`.
 */
export async function requireAuth(req: Request, res: Response, next: NextFunction): Promise<void> {
  const user = await resolveUnifiedUser(req)
  if (!user) {
    res.status(401).json({ detail: "Sign in to run the models. Every evaluation is saved to your account." })
    return
  }
  res.locals.user = user
  next()
}

// ─── POST /api/auth/demo (localhost demo reviewer, proxied to :8001 with node fallback) ──
router.post("/auth/demo", async (req: Request, res: Response) => {
  try {
    const upstream = await fetch(`${UNIFIED_URL}/api/auth/demo`, {
      method: "POST",
      headers: { cookie: req.headers.cookie ?? "" },
      signal: AbortSignal.timeout(4000),
    })
    const data = await upstream.json()
    forwardSetCookies(upstream, res)
    if (upstream.ok) {
      res.status(upstream.status).json(data)
      return
    }
  } catch {
    // fallback below
  }
  const store = loadStore()
  let demoUser = store.users.find(u => u.username === "ganesh" || u.username === "dev_auditor")
  if (!demoUser) {
    demoUser = {
      id: 4,
      username: "dev_auditor",
      email: "qa-audit@system.local",
      full_name: "Test Automation Auditor",
      role: "Quality Assurance & Compliance",
      password_hash: hashPassword("dev_auditor_pass"),
      created_at: new Date().toISOString()
    }
    store.users.push(demoUser)
    saveStore(store)
  }
  const token = signFallbackToken(demoUser.username)
  res.cookie("node_hf_session", token, { httpOnly: true, sameSite: "lax", maxAge: FALLBACK_TOKEN_TTL_MS })
  res.json({ success: true, user: sanitizeUser(demoUser), demo: true })
})

// ─── POST /api/auth/register ───────────────────────────────────────────────
router.post("/auth/register", async (req: Request, res: Response) => {
  const body = req.body ?? {}
  const full_name = String(body.full_name ?? "")
  const username = String(body.username ?? "")
  const email = String(body.email ?? "")
  const role = String(body.role ?? "Fraud Analyst")
  const password = String(body.password ?? "")
  const signIn = body.sign_in !== false
  if (!username.trim() || !email.trim() || !password) {
    res.status(400).json({ detail: "Username, email, and password are required." })
    return
  }

  try {
    const upstream = await fetch(`${UNIFIED_URL}/api/auth/register`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        cookie: req.headers.cookie ?? "",
      },
      body: JSON.stringify({
        full_name: full_name.trim() || username.trim(),
        username: username.trim(),
        email: email.trim(),
        role,
        password,
        sign_in: signIn,
      }),
      signal: AbortSignal.timeout(4000),
    })
    const data = await upstream.json()
    forwardSetCookies(upstream, res)
    res.status(upstream.status).json(data)
    return
  } catch {
    // Standalone Node fallback
  }

  const store = loadStore()
  const normUser = username.trim().toLowerCase()
  const normEmail = email.trim().toLowerCase()
  if (store.users.some((u) => u.username.toLowerCase() === normUser || u.email.toLowerCase() === normEmail)) {
    res.status(409).json({ detail: "An account with this username or email already exists." })
    return
  }

  const created: StoredUser = {
    id: store.users.reduce((max, u) => Math.max(max, u.id), 0) + 1,
    username: username.trim(),
    email: email.trim(),
    full_name: full_name.trim() || username.trim(),
    role: String(role || "Fraud Analyst"),
    password_hash: hashPassword(String(password)),
    created_at: new Date().toISOString(),
  }
  store.users.push(created)
  saveStore(store)

  if (signIn) {
    const token = signFallbackToken(created.username)
    res.cookie("node_hf_session", token, { httpOnly: true, sameSite: "lax", maxAge: FALLBACK_TOKEN_TTL_MS })
  }
  res.json({ success: true, user: sanitizeUser(created), store: "node-fallback" })
})

// ─── POST /api/auth/login ──────────────────────────────────────────────────
router.post("/auth/login", async (req: Request, res: Response) => {
  const identifier = String(req.body?.identifier ?? "")
  const password = String(req.body?.password ?? "")
  if (!identifier.trim() || !password) {
    res.status(400).json({ detail: "Username/email and password are required." })
    return
  }

  try {
    const upstream = await fetch(`${UNIFIED_URL}/api/auth/login`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        cookie: req.headers.cookie ?? "",
      },
      body: JSON.stringify({ identifier: identifier.trim(), password }),
      signal: AbortSignal.timeout(4000),
    })
    const data = await upstream.json()
    forwardSetCookies(upstream, res)
    res.status(upstream.status).json(data)
    return
  } catch {
    // Standalone Node fallback
  }

  const store = loadStore()
  const needle = identifier.trim().toLowerCase()
  const user = store.users.find((u) => u.username.toLowerCase() === needle || u.email.toLowerCase() === needle)
  if (!user || !verifyPassword(String(password), user.password_hash)) {
    res.status(401).json({ detail: "Invalid credentials." })
    return
  }

  const token = signFallbackToken(user.username)
  res.cookie("node_hf_session", token, { httpOnly: true, sameSite: "lax", maxAge: FALLBACK_TOKEN_TTL_MS })
  res.json({ success: true, user: sanitizeUser(user), store: "node-fallback" })
})

// ─── POST /api/auth/logout ─────────────────────────────────────────────────
router.post("/auth/logout", async (req: Request, res: Response) => {
  try {
    const upstream = await fetch(`${UNIFIED_URL}/api/auth/logout`, {
      method: "POST",
      headers: { cookie: req.headers.cookie ?? "" },
      signal: AbortSignal.timeout(2500),
    })
    forwardSetCookies(upstream, res)
  } catch {
    // ignore offline upstream
  }
  res.clearCookie("node_hf_session")
  res.clearCookie("hf_session")
  res.json({ success: true })
})

// ─── GET /api/auth/me ──────────────────────────────────────────────────────
router.get("/auth/me", async (req: Request, res: Response) => {
  try {
    const upstream = await fetch(`${UNIFIED_URL}/api/auth/me`, {
      headers: { cookie: req.headers.cookie ?? "" },
      signal: AbortSignal.timeout(2500),
    })
    if (upstream.ok) {
      const data = await upstream.json()
      res.json(data)
      return
    }
  } catch {
    // fallback below
  }

  const fb = await resolveFallbackUser(req)
  if (fb) {
    res.json({ authenticated: true, user: sanitizeUser(fb) })
    return
  }
  res.json({ authenticated: false, user: null })
})

// ─── POST /api/auth/save-evaluation ────────────────────────────────────────
router.post("/auth/save-evaluation", async (req: Request, res: Response) => {
  const user = await resolveUnifiedUser(req)
  if (!user) {
    res.status(401).json({ detail: "Sign in to save personal model answers." })
    return
  }

  const body = req.body ?? {}
  const store = loadStore()
  const item: SavedEvaluationItem = {
    id: crypto.randomUUID(),
    username: user.username,
    paradigm: String(body.paradigm ?? "ML/DL/Agentic"),
    model_name: String(body.model_name ?? "Ensemble"),
    prediction: String(body.prediction ?? "Unknown"),
    fraud_score: Number(body.fraud_score ?? 0),
    claim_amount: Number(body.claim_amount ?? 0),
    patient_age: Number(body.patient_age ?? 0),
    provider_specialty: String(body.provider_specialty ?? "General Practice"),
    claim_type: String(body.claim_type ?? "Routine"),
    details: typeof body.details === "object" && body.details ? body.details : undefined,
    created_at: new Date().toISOString(),
  }
  store.evaluations.unshift(item)
  store.evaluations = store.evaluations.slice(0, 200)
  saveStore(store)
  res.json({ success: true, saved: item })
})

// ─── GET /api/claims/my-history ────────────────────────────────────────────
router.get("/claims/my-history", async (req: Request, res: Response) => {
  let unifiedData: any = null
  try {
    const upstream = await fetch(`${UNIFIED_URL}/api/claims/my-history`, {
      headers: { cookie: req.headers.cookie ?? "" },
      signal: AbortSignal.timeout(3500),
    })
    if (upstream.ok) {
      unifiedData = await upstream.json()
    } else if (upstream.status === 401) {
      const fb = await resolveFallbackUser(req)
      if (!fb) {
        res.status(401).json({ detail: "Authentication required." })
        return
      }
    }
  } catch {
    // unified offline
  }

  const store = loadStore()
  if (unifiedData?.user) {
    const localEvals = store.evaluations.filter((e) => e.username === unifiedData.user.username)
    const localChats = store.chats.filter((c) => c.username === unifiedData.user.username)
    res.json({
      ...unifiedData,
      node_evaluations: localEvals,
      node_chats: localChats,
    })
    return
  }

  const fb = await resolveFallbackUser(req)
  if (!fb) {
    res.status(401).json({ detail: "Please sign in first to view saved evaluations." })
    return
  }
  const userEvals = store.evaluations.filter((e) => e.username === fb.username)
  const userChats = store.chats.filter((c) => c.username === fb.username)
  res.json({
    user: sanitizeUser(fb),
    claims_count: userEvals.length,
    claims: [],
    chat_answers: userChats.map((c) => ({
      target_scope: c.target_scope,
      user_message: c.user_message,
      responses: c.responses,
      created_at: c.created_at,
    })),
    node_evaluations: userEvals,
    node_chats: userChats,
  })
})

export default router
