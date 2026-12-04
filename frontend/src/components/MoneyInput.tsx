import { useEffect, useRef, useState } from 'react'
import { compactMoney, formatMoney, parseMoney } from '../lib/format'

export function MoneyInput({ id, value, onChange }: { id: string; value: number; onChange: (value: number) => void }) {
  const [text, setText] = useState(Number.isFinite(value) ? String(value) : '')
  const input = useRef<HTMLInputElement>(null)
  useEffect(() => {
    if (Number.isFinite(value)) {
      setText(current => parseMoney(current) === value ? current : String(value))
      input.current?.setCustomValidity('')
    }
  }, [value])
  return <>
    <input ref={input} id={id} className="form-input" type="text" inputMode="decimal" required
      value={text} onChange={event => {
        const next = event.target.value
        const parsed = parseMoney(next)
        setText(next)
        event.target.setCustomValidity(parsed === null ? 'Enter a valid rupee amount using digits, optional commas and decimals.' : '')
        onChange(parsed ?? NaN)
      }} />
    <small className="money-preview">{Number.isFinite(value) ? `${formatMoney(value)} (${compactMoney(value)})` : 'Enter an amount in rupees.'}</small>
  </>
}
