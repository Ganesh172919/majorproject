import states from '../../../Approch-1/knowledge/india/states.json'

export interface IndiaMetadata {
  claim_mode?: string; policy_type?: string; tpa_name?: string;
  hospital_network_status?: string; state_code?: string; pin_code?: string
}
export function IndiaClaimDetails({ id, value, onChange }: { id: string; value: IndiaMetadata; onChange: (value: IndiaMetadata) => void }) {
  const set = (field: keyof IndiaMetadata, next: string) => {
    const updated = { ...value }
    if (next) updated[field] = next
    else delete updated[field]
    onChange(updated)
  }
  const select = (field: keyof IndiaMetadata, label: string, options: string[]) => <div className="form-group">
    <label htmlFor={`${id}-${field}`} className="form-label">{label}</label>
    <select id={`${id}-${field}`} className="form-select" value={value[field] ?? ''} onChange={event => set(field, event.target.value)}>
      <option value="">Not specified</option>{options.map(option => <option key={option} value={option}>{option === 'Government scheme' ? 'Government scheme (for example PM-JAY)' : option}</option>)}
    </select>
  </div>
  return <>
    <p className="notice notice-info">Research demo on synthetic data. Do not enter real patient information.</p>
    <details className="india-details">
      <summary>Policy and hospital details (not used by the models)</summary>
      <p className="form-help">Optional administrative context. Do not enter ABHA, Aadhaar, policy numbers or patient identifiers. Previews do not automatically save these details.</p>
      <div className="form-grid">
        {select('claim_mode', 'Claim mode', ['Cashless', 'Reimbursement'])}
        {select('policy_type', 'Policy type', ['Individual', 'Family floater', 'Group', 'Government scheme'])}
        <div className="form-group"><label htmlFor={`${id}-tpa`} className="form-label">TPA name (optional)</label>
          <input id={`${id}-tpa`} className="form-input" maxLength={80} value={value.tpa_name ?? ''} onChange={event => set('tpa_name', event.target.value)} /></div>
        {select('hospital_network_status', 'Hospital network status', ['Network', 'Non-network'])}
        <div className="form-group"><label htmlFor={`${id}-state`} className="form-label">State or union territory</label>
          <select id={`${id}-state`} className="form-select" value={value.state_code ?? ''} onChange={event => set('state_code', event.target.value)}>
            <option value="">Not specified</option>{states.map(state => <option key={state.code} value={state.code}>{state.name}</option>)}
          </select></div>
        <div className="form-group"><label htmlFor={`${id}-pin`} className="form-label">PIN code (optional)</label>
          <input id={`${id}-pin`} className="form-input" inputMode="numeric" pattern="[1-9][0-9]{5}" maxLength={6} value={value.pin_code ?? ''} onChange={event => set('pin_code', event.target.value)} />
          <small>Six digits; first digit 1–9. This value is excluded from model inputs.</small></div>
      </div>
    </details>
  </>
}
