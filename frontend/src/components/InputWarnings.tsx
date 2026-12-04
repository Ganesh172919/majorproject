import type { InputWarning } from '../lib/platform'
import { formatDate, formatMoney, formatNumber } from '../lib/format'

const labels: Record<string, string> = { ClaimAmount: 'Claim amount', PatientIncome: 'Patient annual income', PatientAge: 'Patient age', ClaimDate: 'Claim date' }
export function InputWarnings({ warnings }: { warnings?: InputWarning[] }) {
  if (!warnings?.length) return null
  const display = (value: number | string | undefined, field: string) => value === undefined ? '—' : field === 'ClaimDate' ? formatDate(String(value)) : typeof value === 'number' ? formatNumber(value) : value
  return <aside className="input-warnings" role="status" aria-live="polite">
    <strong>Outside the training range</strong>
    <p>These inputs differ from the original training data. Treat the score cautiously and request human review.</p>
    <ul>{warnings.map((warning, i) => <li key={`${warning.field}-${i}`}>
      {labels[warning.field] ?? warning.field}: {warning.value_inr !== undefined
        ? `${formatMoney(warning.value_inr)}; training range ${formatMoney(warning.min_inr)}–${formatMoney(warning.max_inr)}`
        : `${display(warning.value, warning.field)}; training range ${display(warning.min, warning.field)}–${display(warning.max, warning.field)}`}
    </li>)}</ul>
  </aside>
}
