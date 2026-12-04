export function integer(name: string, fallback: number, maximum = 1_000_000) {
  const value = Number(process.env[name] ?? fallback)
  if (!Number.isInteger(value) || value < 1 || value > maximum) throw new Error(`${name} must be an integer from 1 to ${maximum}`)
  return value
}
export const production = process.env.NODE_ENV === 'production'
export const fallbackEnabled = (process.env.AUTH_FALLBACK_MODE ?? (production ? 'off' : 'on')) === 'on'
export const demoEnabled = /^(true|1|yes)$/i.test(process.env.ENABLE_DEMO_LOGIN ?? (production ? 'false' : 'true'))
export const sessionSecret = process.env.SESSION_SECRET ?? 'iiitdwd-miniproject2-dev-secret'
export function validateProductionSecret() {
  if (production && (sessionSecret.length < 32 || /^(iiitdwd-miniproject2-dev-secret|change[-_ ]?me|placeholder)/i.test(sessionSecret))) {
    throw new Error('Production requires a private SESSION_SECRET of at least 32 characters')
  }
}
