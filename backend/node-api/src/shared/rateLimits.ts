import { rateLimit, ipKeyGenerator } from 'express-rate-limit'
import type { Request, Response } from 'express'
import { integer } from './config.js'

function make(name: string, variable: string, maximum: number, windowMs = 60_000, user = false) {
  return rateLimit({
    windowMs, limit: integer(variable, maximum), standardHeaders: 'draft-8', legacyHeaders: false, identifier: name,
    keyGenerator: (request: Request, response: Response) => user && response.locals.user
      ? `user:${response.locals.user.id ?? response.locals.user.username}` : ipKeyGenerator(request.ip ?? request.socket.remoteAddress ?? '127.0.0.1'),
    handler: (request: Request, response: Response) => {
      const reset = (request as Request & { rateLimit?: { resetTime?: Date } }).rateLimit?.resetTime?.getTime() ?? Date.now() + windowMs
      const retry = Math.max(1, Math.ceil((reset - Date.now()) / 1000))
      response.setHeader('Retry-After', String(retry))
      response.status(429).json({ error_code: 'RATE_LIMITED', retry_after_s: retry, error: 'Request limit reached. Retry after the stated delay.' })
    },
  })
}
export const globalLimit = make('global', 'RATE_LIMIT_GLOBAL_PER_MINUTE', 300)
export const inferenceLimit = make('inference', 'RATE_LIMIT_INFERENCE_PER_MINUTE', 60, 60_000, true)
export const decisionLimit = make('decision-chat', 'RATE_LIMIT_DECISION_PER_MINUTE', 6, 60_000, true)
export const batchLimit = make('batch', 'RATE_LIMIT_BATCH_PER_MINUTE', 4, 60_000, true)
export const loginLimit = make('login', 'RATE_LIMIT_LOGIN_PER_MINUTE', 10)
export const registerLimit = make('register', 'RATE_LIMIT_REGISTER_PER_HOUR', 5, 3_600_000)
