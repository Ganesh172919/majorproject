import { InflightGate } from './concurrency.js'
import { integer } from './config.js'
import { requestContext } from './context.js'

type Service = 'ml' | 'portal' | 'agentic'
const defaults = { ml: 'http://127.0.0.1:8000', portal: 'http://127.0.0.1:8001', agentic: 'http://127.0.0.1:8020' }
const envs = { ml: ['ML_SERVICE_URLS', 'ML_SERVICE_URL'], portal: ['UNIFIED_WEBAPP_URLS', 'UNIFIED_WEBAPP_URL'], agentic: ['AGENTIC_SERVICE_URLS', 'AGENTIC_SERVICE_URL'] }
const bases = Object.fromEntries(Object.entries(defaults).map(([service, fallback]) => {
  const [pool, single] = envs[service as Service]
  const values = (process.env[pool] ?? process.env[single] ?? fallback).split(',').map(value => value.trim().replace(/\/$/, '')).filter(Boolean)
  if (!values.length) throw new Error(`${pool} must contain a local service URL`)
  for (const value of values) {
    const url = new URL(value)
    if (!['http:', 'https:'].includes(url.protocol) || !['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname) || url.username || url.password || url.search || url.hash || url.pathname !== '/') {
      throw new Error(`${pool} must contain loopback HTTP(S) origins without credentials or query strings`)
    }
  }
  return [service, values]
})) as Record<Service, string[]>
const roundRobin = { ml: 0, portal: 0, agentic: 0 }
export const upstreamGates = {
  ml: new InflightGate(integer('UPSTREAM_MAX_INFLIGHT_ML', 32)),
  portal: new InflightGate(integer('UPSTREAM_MAX_INFLIGHT_PORTAL', 32)),
  agentic: new InflightGate(32),
  llm: new InflightGate(integer('UPSTREAM_MAX_INFLIGHT_LLM', 8)),
}
export function upstreamUrl(service: Service, path: string) {
  const pool = bases[service]
  return pool[roundRobin[service]++ % pool.length] + path
}
export function upstreamOrigins(service: Service): readonly string[] { return [...bases[service]] }
export async function upstreamFetch(service: Service, path: string, init: RequestInit = {}, llm = false, origin?: string) {
  if (origin && !bases[service].includes(origin)) throw new Error('Origin is outside the configured loopback pool')
  const start = performance.now()
  const releaseLlm = llm ? await upstreamGates.llm.acquire() : undefined
  let releaseService: undefined | (() => void)
  try {
    releaseService = await upstreamGates[service].acquire(5000 - (performance.now() - start))
    const context = requestContext.getStore()
    const headers = new Headers(init.headers)
    if (context) {
      headers.set('x-request-id', context.requestId)
      headers.set('x-forwarded-for', context.ip)
      headers.set('accept-language', context.language)
    }
    const response = await fetch(origin ? origin + path : upstreamUrl(service, path), { ...init, headers })
    // Keep the permit through body consumption, not just arrival of headers.
    const maximum = 64 * 1024 * 1024
    if (Number(response.headers.get('content-length') ?? 0) > maximum) {
      await response.body?.cancel()
      throw new Error('Upstream response exceeds 64 MiB')
    }
    const chunks: Uint8Array[] = []
    const reader = response.body?.getReader()
    let bytes = 0
    if (reader) try {
      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        bytes += value.byteLength
        if (bytes > maximum) { await reader.cancel(); throw new Error('Upstream response exceeds 64 MiB') }
        chunks.push(value)
      }
    } finally { reader.releaseLock() }
    const body = Buffer.concat(chunks, bytes)
    return new Response([204, 205, 304].includes(response.status) ? null : body, { status: response.status, headers: response.headers })
  } finally {
    releaseService?.(); releaseLlm?.()
  }
}
