import { Router } from 'express'
import { upstreamFetch, upstreamOrigins } from '../shared/upstream.js'
export const healthRouter = Router()
const live = () => ({ status: 'ok', service: 'node-api', timestamp: new Date().toISOString() })
healthRouter.get('/', (_req, res) => res.json(live()))
healthRouter.get('/live', (_req, res) => res.json(live()))
let cached: { at: number; status: number; body: unknown } | undefined
let pending: Promise<void> | undefined
healthRouter.get('/ready', async (_req, res) => {
  if (!cached || Date.now() - cached.at >= 5000) {
    if (!pending) pending = (async () => {
      const checks = await Promise.all(([
        ['ml', '/health/ready'], ['portal', '/api/health'], ['agentic', '/health'],
      ] as const).map(async ([name, route]) => {
        const poolChecks = await Promise.all(upstreamOrigins(name).map(async origin => {
          try {
            const response = await upstreamFetch(name, route, { signal: AbortSignal.timeout(2000) }, false, origin)
            const data = await response.json() as Record<string, unknown>
            return response.ok && (name === 'ml' ? data.status === 'ready' : name === 'portal' ? data.database_connected === true && data.status === 'online' : data.status === 'healthy')
          } catch { return false }
        }))
        return [name, poolChecks.every(Boolean)] as const
      }))
      const ready = checks.every(([, value]) => value)
      cached = { at: Date.now(), status: ready ? 200 : 503, body: { status: ready ? 'ready' : 'unavailable', services: Object.fromEntries(checks) } }
    })().finally(() => { pending = undefined })
    await pending
  }
  res.setHeader('Cache-Control', 'no-store')
  res.status(cached!.status).json(cached!.body)
})
