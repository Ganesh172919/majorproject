/** Latin digits and Indian grouping are deliberate in every UI language. */
const money = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 })
export function formatMoney(value: number | null | undefined) { return typeof value === 'number' && Number.isFinite(value) ? money.format(value) : '—' }
export function formatNumber(value: number, options: Intl.NumberFormatOptions = {}) { return Number.isFinite(value) ? new Intl.NumberFormat('en-IN', options).format(value) : '—' }
export function formatPercent(value: number, digits = 2) { return Number.isFinite(value) ? new Intl.NumberFormat('en-IN', { style: 'percent', minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value) : '—' }
export function formatPercentPoints(value: number, digits = 2) { return formatPercent(value / 100, digits) }
export function formatFixed(value: number, digits = 2) { return formatNumber(value, { minimumFractionDigits: digits, maximumFractionDigits: digits }) }
export function compactMoney(value: number, units = { lakh: 'lakh', crore: 'crore' }) {
  if (!Number.isFinite(value)) return '—'
  const scale = Math.abs(value) >= 1e7 ? 1e7 : Math.abs(value) >= 1e5 ? 1e5 : 1
  return scale === 1 ? formatMoney(value) : `₹${formatNumber(value / scale, { maximumFractionDigits: 2 })} ${scale === 1e7 ? units.crore : units.lakh}`
}
export function parseMoney(input: string | number): number | null {
  if (typeof input === 'number') return Number.isFinite(input) && input >= 0 ? input : null
  const value = input.trim().replace(/^₹\s*/, '')
  if (!/^(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3})(?:\.\d*)?$/.test(value)) return null
  const number = Number(value.replaceAll(',', ''))
  return Number.isFinite(number) ? number : null
}
function timestamp(value: string | number | Date) {
  if (value instanceof Date) return value
  if (typeof value === 'number') return new Date(value)
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    const date = new Date(value + 'T00:00:00Z')
    return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value ? date : new Date(NaN)
  }
  // Legacy SQLite datetime('now') strings are UTC even without a suffix.
  const iso = value.replace(' ', 'T')
  return new Date(/(?:Z|[+-]\d\d:\d\d)$/i.test(iso) ? iso : iso + 'Z')
}
export function formatDate(value: string | number | Date, locale = 'en-IN') {
  const date = timestamp(value)
  return Number.isFinite(date.getTime()) ? new Intl.DateTimeFormat(locale + '-u-nu-latn', { timeZone: 'Asia/Kolkata', day: '2-digit', month: '2-digit', year: 'numeric' }).format(date) : '—'
}
export function formatTime(value: string | number | Date, locale = 'en-IN') {
  const date = timestamp(value)
  return Number.isFinite(date.getTime()) ? new Intl.DateTimeFormat(locale + '-u-nu-latn', { timeZone: 'Asia/Kolkata', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }).format(date) + ' IST' : '—'
}
export function formatDateTime(value: string | number | Date, locale = 'en-IN') { return formatDate(value, locale) + ' · ' + formatTime(value, locale) }
export function modelClaimToInr<T extends Record<string, any>>(input: T, rate: number): T {
  const result = { ...input }
  for (const field of ['ClaimAmount', 'PatientIncome', 'claim_amount', 'patient_income']) if (Object.hasOwn(result, field)) {
    const value = Math.round(Number(result[field]) * rate * 100) / 100
    ;(result as Record<string, any>)[field] = typeof input[field] === 'string' ? String(value) : value
  }
  return result
}
