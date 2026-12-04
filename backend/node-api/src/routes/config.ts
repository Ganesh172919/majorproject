import { Router } from 'express'
import { demoEnabled } from '../shared/config.js'
import { inrPerModelUnit, supportedLocales, trainingRanges } from '../shared/currency.js'

const publicPortalUrl = process.env.PUBLIC_PORTAL_URL ?? 'http://127.0.0.1:8001'
const parsed = new URL(publicPortalUrl)
if (!['http:', 'https:'].includes(parsed.protocol) || parsed.username || parsed.password || parsed.search || parsed.hash) {
  throw new Error('PUBLIC_PORTAL_URL must be an HTTP(S) URL without credentials, query or fragment')
}
export const configRouter = Router()
configRouter.get('/', (req, res) => {
  const local = ['127.0.0.1', '::1', '::ffff:127.0.0.1'].includes(req.socket.remoteAddress ?? '')
  res.setHeader('Cache-Control', 'private, max-age=300')
  res.json({ currency: 'INR', inr_per_model_unit: inrPerModelUnit, training_ranges: trainingRanges(),
    default_locale: 'en-IN', supported_locales: supportedLocales, timezone: 'Asia/Kolkata',
    portal_url: publicPortalUrl, demo_login_available: demoEnabled && local })
})
