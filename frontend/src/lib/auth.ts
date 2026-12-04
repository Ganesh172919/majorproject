import type { ConsentValues } from "./privacy"
import { apiFetch as fetch } from "./api"
/**
 * Shared sign-in state for the dashboard.
 *
 * Sessions live in an HttpOnly cookie set by the research portal (:8001) and
 * forwarded by the Node gateway, so the browser never sees the token. This
 * module only remembers *who* is signed in, and lets any page refresh that
 * after a 401 response.
 */
import { useSyncExternalStore } from "react"

export interface AuthUser {
  id?: number
  username: string
  full_name?: string
  role?: string
  email?: string
}

interface AuthState {
  user: AuthUser | null
  demoAvailable: boolean
  checked: boolean
}

let state: AuthState = { user: null, demoAvailable: false, checked: false }
const listeners = new Set<() => void>()

function setState(next: Partial<AuthState>) {
  state = { ...state, ...next }
  listeners.forEach((listener) => listener())
}

export function useAuth(): AuthState {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener)
      return () => listeners.delete(listener)
    },
    () => state,
  )
}

async function readError(response: Response, fallback: string): Promise<string> {
  try {
    const data = await response.json()
    if (typeof data?.detail === "string") return data.detail
    if (typeof data?.error === "string") return data.error
  } catch {
    // non-JSON error body
  }
  return fallback
}

export async function refreshAuth(): Promise<void> {
  try {
    const response = await fetch("/api/auth/me", { credentials: "include" })
    const data = await response.json()
    setState({ user: data?.authenticated ? data.user : null, demoAvailable: Boolean(data?.demo_login_available), checked: true })
  } catch {
    setState({ user: null, checked: true })
  }
}

export async function signIn(identifier: string, password: string): Promise<void> {
  const response = await fetch("/api/auth/login", {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ identifier, password }),
  })
  if (!response.ok) throw new Error(await readError(response, "Sign in failed"))
  setState({ user: (await response.json()).user })
}

export async function register(fields: { full_name: string; username: string; email: string; password: string; role: string } & ConsentValues): Promise<AuthUser> {
  const response = await fetch("/api/auth/register", {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...fields, sign_in: false }),
  })
  if (!response.ok) throw new Error(await readError(response, "Account creation failed"))
  return (await response.json()).user
}

export async function demoSignIn(): Promise<void> {
  const response = await fetch("/api/auth/demo", { method: "POST", credentials: "include" })
  if (!response.ok) throw new Error(await readError(response, "Demo sign-in failed"))
  setState({ user: (await response.json()).user })
}

export async function signOut(): Promise<void> {
  await fetch("/api/auth/logout", { method: "POST", credentials: "include" }).catch(() => undefined)
  setState({ user: null })
}

/** Call after any 401 so the header and gated forms update immediately. */
export function markSignedOut(): void {
  setState({ user: null })
}
