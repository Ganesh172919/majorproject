// Environment must load before route modules evaluate configuration.
import { loadedEnvFiles } from './env.js'
import express, { type ErrorRequestHandler } from 'express'
import cors from 'cors'
import helmet from 'helmet'
import compression from 'compression'
import path from 'node:path'
import { existsSync } from 'node:fs'
import { access, readFile } from 'node:fs/promises'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { randomUUID } from 'node:crypto'
import { createServer } from 'node:http'
import { createServer as createHttpsServer } from 'node:https'
import { healthRouter } from './routes/health.js'
import { configRouter } from './routes/config.js'
import agenticRouter from './agentic/predict.js'
import authRouter, { authCache, isLoopback } from './routes/auth.js'
import mlRouter, { warmMetricFiles } from './routes/ml.js'
import chatRouter from './routes/chat.js'
import preventionRouter from './routes/prevention.js'
import documentRouter from './routes/documents.js'
import { logger } from './shared/logger.js'
import { production, validateProductionSecret, integer } from './shared/config.js'
import { requestContext } from './shared/context.js'
import { globalLimit } from './shared/rateLimits.js'
import { BusyError } from './shared/concurrency.js'
import { upstreamGates } from './shared/upstream.js'
import { beginRequest, endRequest, httpMetrics } from './shared/httpMetrics.js'

export function createApp() {
  validateProductionSecret()
  const app = express()
  app.disable('x-powered-by')
  app.set('trust proxy', false)
  // Simple query parsing avoids the unused qs.stringify advisory path. Request
  // inflation is disabled below to close the pinned parser's compressed-body path.
  app.set('query parser', 'simple')
  app.use((request, response, next) => {
    const incoming = request.header('x-request-id') ?? ''
    const requestId = /^[A-Za-z0-9-]{1,64}$/.test(incoming) ? incoming : randomUUID()
    const started = performance.now()
    response.setHeader('x-request-id', requestId)
    beginRequest()
    let recorded = false
    const finished = () => {
      if (recorded) return
      recorded = true
      const pattern = request.route?.path
      const route = response.locals.routePattern ?? (pattern ? `${response.locals.routePrefix ?? ''}${String(pattern) === '/' ? '' : String(pattern)}` : '[unmatched]')
      const duration = performance.now() - started
      const status = response.writableFinished ? response.statusCode : 499
      const busy = status === 503 && response.getHeader('Retry-After') === '1'
      endRequest(route, status, duration, busy)
      logger.info('http.request.completed', { request_id: requestId, method: request.method, route, status, duration_ms: Math.round(duration) })
    }
    response.on('finish', finished); response.on('close', finished)
    requestContext.run({ requestId, ip: (request.socket.remoteAddress ?? '127.0.0.1').replace(/^::ffff:/, ''), language: String(request.header('accept-language') ?? 'en-IN').slice(0, 200) }, next)
  })
  app.use(helmet({ contentSecurityPolicy: { directives: {
    defaultSrc: ["'self'"], scriptSrc: ["'self'"], styleSrc: ["'self'"], fontSrc: ["'self'"],
    connectSrc: ["'self'"], imgSrc: ["'self'", 'data:', 'blob:'], objectSrc: ["'none'"],
    baseUri: ["'self'"], frameAncestors: ["'none'"], formAction: ["'self'"], upgradeInsecureRequests: null,
  } }, strictTransportSecurity: false }))
  app.use(compression())
  const origins = new Set((process.env.CORS_ALLOWED_ORIGINS ?? 'http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:4173,http://localhost:4173').split(',').map(value => value.trim()).filter(Boolean))
  app.use(cors({ origin: (origin, done) => done(null, !origin || origins.has(origin)), credentials: true }))
  app.use(globalLimit)
  app.use(express.json({ limit: '1mb', inflate: false, strict: true }))
  app.use('/api', (_req, res, next) => { res.locals.routePrefix = '/api'; next() })
  app.use('/agentic', (_req, res, next) => { res.locals.routePrefix = '/agentic'; next() })
  app.get('/api/metrics', (req, res) => {
    res.locals.routePattern = '/api/metrics'
    if (!isLoopback(req.socket.remoteAddress)) { res.status(403).json({ error: 'Metrics are available on loopback only' }); return }
    res.setHeader('Cache-Control', 'no-store')
    res.json({ ...httpMetrics(), upstreams: Object.fromEntries(Object.entries(upstreamGates).map(([name, gate]) => [name, { active: gate.active, queued: gate.queued, peak: gate.peak, maximum: gate.limit }])),
      auth_cache: { entries: authCache.size, hits: authCache.hits, misses: authCache.misses } })
  })
  app.use('/api/health', (_req, res, next) => { res.locals.routePrefix = '/api/health'; next() }, healthRouter)
  app.use('/api/config', (_req, res, next) => { res.locals.routePrefix = '/api/config'; next() }, configRouter)
  app.use('/api', authRouter)
  app.use('/api', mlRouter)
  app.use('/api/prevention', preventionRouter)
  app.use('/api/documents', documentRouter)
  app.use('/api/chat', (_req, res, next) => { res.locals.routePrefix = '/api/chat'; next() }, chatRouter)
  app.use('/agentic', agenticRouter)
  app.use(['/api', '/agentic'], (_req, res) => res.status(404).json({ error_code: 'NOT_FOUND', error: 'Unknown API route' }))

  const dist = path.resolve(process.env.FRONTEND_DIST_DIR ?? path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../frontend/dist'))
  const index = path.join(dist, 'index.html')
  if (production && !existsSync(index)) throw new Error('Build frontend/dist before starting the production gateway')
  if (existsSync(index)) {
    app.use('/assets', (_req, res, next) => { res.locals.routePattern = '/assets/*'; next() }, express.static(path.join(dist, 'assets'), { maxAge: '1y', immutable: true, index: false }))
    app.use((_req, res, next) => { res.locals.routePattern = '[static]'; next() }, express.static(dist, { index: false, maxAge: 0, setHeaders: response => response.setHeader('Cache-Control', 'no-cache') }))
    app.use((req, res, next) => {
      if (req.method === 'GET' && req.accepts('html')) { res.locals.routePattern = '[spa]'; res.setHeader('Cache-Control', 'no-cache'); res.sendFile(index) }
      else next()
    })
  }
  app.use((_req, res) => res.status(404).json({ error_code: 'NOT_FOUND', error: 'Route unavailable' }))
  const requestError: ErrorRequestHandler = (error, _request, response, _next) => {
    if (response.headersSent) return
    if (error instanceof BusyError) {
      response.setHeader('Retry-After', '1').status(503).json({ error_code: 'BUSY', retry_after_s: 1, error: error.message }); return
    }
    const status = [400, 413, 415, 422].includes(error.status) ? error.status : 502
    logger.warn('http.request.failed', { error_type: error.name ?? 'Error', status })
    response.status(status).json({ error_code: error.error_code ?? (status === 413 ? 'BODY_TOO_LARGE' : status === 415 ? 'UNSUPPORTED_ENCODING' : status === 400 ? 'INVALID_JSON' : 'SERVICE_UNAVAILABLE'),
      error: status === 422 && error.error_code === 'INVALID_MONEY_VALUE' ? 'Money fields must contain finite JSON numbers.' : status === 413 ? 'Request body is too large' : status === 415 ? 'Compressed request bodies are not accepted' : status === 400 ? 'Request body must be valid JSON' : 'The local service could not complete this request' })
  }
  app.use(requestError)
  return app
}
export async function startServer() {
  logger.info('metrics.startup_loaded', await warmMetricFiles())
  const host = process.env.GATEWAY_HOST ?? '127.0.0.1'
  const port = integer('PORT', 3000, 65535)
  const certPath = process.env.TLS_CERT_PATH?.trim()
  const keyPath = process.env.TLS_KEY_PATH?.trim()
  if (Boolean(certPath) !== Boolean(keyPath)) throw new Error('TLS_CERT_PATH and TLS_KEY_PATH must both be configured')
  const app = createApp()
  const server = certPath && keyPath ? createHttpsServer({ cert: await readFile(certPath), key: await readFile(keyPath) }, app) : createServer(app)
  server.headersTimeout = 10_000; server.requestTimeout = 60_000; server.keepAliveTimeout = 5000
  await new Promise<void>((resolve, reject) => { server.once('error', reject); server.listen(port, host, resolve) })
  logger.info('server.started', { address: `${certPath ? 'https' : 'http'}://${host}:${port}`, production, environment_file_count: loadedEnvFiles.length })
  let closing = false
  const stop = () => {
    if (closing) return
    closing = true
    const deadline = setTimeout(() => { server.closeAllConnections(); process.exit(0) }, 10_000)
    deadline.unref()
    server.close(() => { clearTimeout(deadline); process.exit(0) })
  }
  for (const signal of ['SIGINT', 'SIGTERM', ...(process.platform === 'win32' ? ['SIGBREAK'] : [])]) process.once(signal, stop)
  if (process.env.PLATFORM_SHUTDOWN_FILE) {
    let checking = false
    const timer = setInterval(async () => {
      if (checking || closing) return
      checking = true
      try { await access(process.env.PLATFORM_SHUTDOWN_FILE!); clearInterval(timer); stop() }
      catch { /* The supervisor creates the private control file only at shutdown. */ }
      finally { checking = false }
    }, 200)
    timer.unref()
  }
  return server
}
if (process.argv[1] && pathToFileURL(path.resolve(process.argv[1])).href === import.meta.url) {
  startServer().catch(error => { logger.error('server.start_failed', { error_type: error.name, reason: error.message }); process.exitCode = 1 })
}
