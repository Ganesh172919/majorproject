import { useEffect } from 'react'
import { usePrivacyNotice, type ConsentValues } from '../lib/privacy'

export function ConsentFields({ value, onChange }: { value: ConsentValues; onChange: (value: ConsentValues) => void }) {
  const notice = usePrivacyNotice()
  useEffect(() => { if (notice) onChange({ ...value, notice_version: notice.version }) }, [notice?.version])
  return <fieldset className="consent-fields">
    <legend>Privacy choices</legend>
    <p>Research demo: use synthetic information only. <a href="/?tab=privacy">Read the privacy notice (draft)</a>.</p>
    {!notice && <p role="status">The notice must load before registration is available.</p>}
    <label><input type="checkbox" required disabled={!notice} checked={value.consent_account} onChange={event => onChange({ ...value, consent_account: event.target.checked })} /> I consent to account processing and saved evaluation history.</label>
    <label><input type="checkbox" disabled={!notice} checked={value.consent_cloud} onChange={event => onChange({ ...value, consent_cloud: event.target.checked })} /> Optional: allow de-identified evidence summaries to cloud LLM providers, potentially outside India.</label>
    <label><input type="checkbox" required disabled={!notice} checked={value.adult_confirmed} onChange={event => onChange({ ...value, adult_confirmed: event.target.checked })} /> I am 18 or older.</label>
    {notice && <small>Notice version: {notice.version}. Optional cloud consent can be withdrawn from your profile.</small>}
  </fieldset>
}
