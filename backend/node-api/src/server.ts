// Must be the first import: route modules read process.env when they load.
import { loadedEnvFiles } from './env.js'
import express from 'express'
import type { ErrorRequestHandler } from 'express'
import cors from 'cors'
import { healthRouter } from './routes/health.js'
import agenticRouter from './agentic/predict.js'
import authRouter from './routes/auth.js'
import mlRouter from './routes/ml.js'
import chatRouter from './routes/chat.js'
import { randomUUID } from 'node:crypto'
import { logger } from './shared/logger.js'

const app = express()
const port = Number(process.env.PORT ?? 3000)

app.use((request, response, next) => {
  const requestId = request.header('x-request-id') || randomUUID()
  const startedAt = performance.now()
  response.setHeader('x-request-id', requestId)
  response.on('finish', () => {
    logger.info('http.request.completed', {
      request_id: requestId,
      method: request.method,
      path: request.path,
      status: response.statusCode,
      duration_ms: Math.round(performance.now() - startedAt),
    })
  })
  next()
})

// Credentialed CORS only for the local dashboard origins (not every origin).
const allowedOrigins = new Set(['http://127.0.0.1:5173', 'http://localhost:5173', 'http://127.0.0.1:4173', 'http://localhost:4173'])
app.use(cors({ origin: (origin, done) => done(null, !origin || allowedOrigins.has(origin)), credentials: true }))
app.use(express.json({ limit: '1mb' }))
app.use('/api/health', healthRouter)
app.use('/api', authRouter)
app.use('/api', mlRouter)
app.use('/api/chat', chatRouter)
app.use('/agentic', agenticRouter)

const requestError: ErrorRequestHandler = (error, _request, response, _next) => {
  const status = error.status === 400 ? 400 : error.status === 413 ? 413 : 500
  response.status(status).json({ error: status === 400 ? 'Request body must be valid JSON' : status === 413 ? 'Request body is too large' : 'The local gateway could not process this request' })
}
app.use(requestError)

app.listen(port, '127.0.0.1', () => {
  logger.info('server.started', {
    address: `http://127.0.0.1:${port}`,
    environment_files: loadedEnvFiles.length ? loadedEnvFiles.join(', ') : 'none',
    routes: '/api/health,/api/auth/*,/api/claims/my-history,/api/dl/predict,/api/results/dl/all,/api/results/ml,/api/chat,/agentic/predict',
  })
})
