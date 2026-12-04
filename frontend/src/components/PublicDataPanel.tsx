import { useEffect, useState } from 'react'
import { apiFetch } from '../lib/api'
import { formatDateTime, formatFixed, formatMoney } from '../lib/format'
import { filterPublicObservations, parsePublicEvidence, type PublicEvidence } from '../lib/publicEvidence'

type Sensitivity = { status: string; new_patient_records_generated: number; ppp_reference: {value: number; source_last_updated: string}; synthetic_cohort_sensitivity: {rates: Record<string, {cases: number; mean_pairwise_agreement: number; fleiss_kappa: number | null; out_of_training_range: {claim_amount: {count: number; total: number}; patient_income: {count: number; total: number}}}>} }

export function PublicDataPanel() {
  const [data, setData] = useState<PublicEvidence | null>(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  const [sourceId, setSourceId] = useState('all')
  const [query, setQuery] = useState('')
  const [sensitivity, setSensitivity] = useState<Sensitivity | null>(null)
  useEffect(() => {
    let current = true
    void apiFetch('/data/public_sensitivity.json').then(async response => {
      if (!response.ok) return
      const value = await response.json() as Sensitivity
      const rows = Object.entries(value.synthetic_cohort_sensitivity?.rates ?? {})
      const valid = rows.length === 2 && rows.every(([rate, row]) => Number.isFinite(Number(rate)) && Number(rate) > 0
        && row.cases === 50 && Number.isFinite(row.mean_pairwise_agreement) && row.mean_pairwise_agreement >= 0 && row.mean_pairwise_agreement <= 1
        && (row.fleiss_kappa === null || Number.isFinite(row.fleiss_kappa))
        && [row.out_of_training_range.claim_amount, row.out_of_training_range.patient_income].every(count => count.total === 50 && Number.isInteger(count.count) && count.count >= 0 && count.count <= 50))
      if (current && value.status === 'completed_with_data_limits' && value.new_patient_records_generated === 0 && valid) setSensitivity(value)
    }).catch(() => { /* Source observations remain available if this separate report cannot load. */ })
    return () => { current = false }
  }, [])
  useEffect(() => {
    let current = true
    setError(''); setData(null)
    void apiFetch('/data/public_evidence.json').then(async response => {
      if (!response.ok) throw new Error('Public evidence is currently unavailable.')
      const parsed = parsePublicEvidence(await response.json())
      if (current) setData(parsed)
    }).catch(() => { if (current) setError('The published data could not be loaded or verified. Please retry.') })
    return () => { current = false }
  }, [attempt])
  if (error) return <div className="card" role="alert"><p>{error}</p><button className="btn-secondary" onClick={() => setAttempt(value => value + 1)}>Retry public data</button></div>
  if (!data) return <p role="status">Loading published public observations…</p>
  const rows = filterPublicObservations(data, sourceId, query)
  return <section aria-labelledby="public-data-title" className="public-data-panel">
    <div className="card">
      <h3 id="public-data-title">Public Data &amp; Validation</h3>
      <p>Published national observations from World Bank, RBI/NSO, the Health Ministry and Parliament. These are real source values, with no generated patient records.</p>
      <div className="public-data-metrics">
        <div><strong>{data.observations_count}</strong><span>Published observations</span></div>
        <div><strong>{data.sources.length}</strong><span>Official sources</span></div>
        <div><strong>0</strong><span>Labelled claim-level records</span></div>
      </div>
      <p className="public-data-note"><strong>Accuracy boundary:</strong> these totals contain no independently verified fraud labels or complete individual claim inputs. They cannot measure fraud precision, recall, F1 or real-world calibration. Paid, repudiated and outstanding claims are settlement outcomes, not fraud labels.</p>
      <p>Snapshot: {formatDateTime(data.recorded_utc)}. A public-source snapshot is kept locally so this page works offline.</p>
      <a className="btn-secondary" href="/data/published_observations.csv" download="india-published-observations.csv">Download published observations (CSV)</a>
    </div>
    <div className="card public-data-context">
      <h3>Currency and income context</h3>
      <p>World Bank GDP PPP, {data.ppp_sensitivity.reference_year}: <strong>{formatFixed(data.ppp_sensitivity.inr_per_international_dollar, 6)} INR per international dollar</strong>, from the WDI update of {data.ppp_sensitivity.source_last_updated}.</p>
      <p>{data.ppp_sensitivity.note}</p>
      {data.derived.map(row => <p key={row.id}><strong>{formatMoney(row.value)}</strong> {row.unit.replace('INR ', '')}. {row.interpretation}</p>)}
      <p>RBI per-capita national income is a national-accounts measure, not a patient's income. The two 2022–23 observations use different base years. Revised and provisional estimates are identified in the table.</p>
    </div>
    {sensitivity && sensitivity.ppp_reference.value === data.ppp_sensitivity.inr_per_international_dollar && sensitivity.ppp_reference.source_last_updated === data.ppp_sensitivity.source_last_updated && <div className="card"><h3>Existing synthetic cases: currency sensitivity</h3>
      <p>This separate check rescored the same 50 existing synthetic cases with eleven frozen models and the standalone rule chain. It generated no new patient records and did not retrain the served models. Agreement measures consistency, not accuracy.</p>
      <div className="public-data-table" role="region" aria-label="Synthetic cohort currency sensitivity" tabIndex={0}><table><thead><tr><th scope="col">Factor</th><th scope="col">Pairwise agreement</th><th scope="col">Fleiss' kappa</th><th scope="col">Claim amount outside training</th><th scope="col">Income outside training</th></tr></thead><tbody>
        {Object.entries(sensitivity.synthetic_cohort_sensitivity.rates).map(([rate, row]) => <tr key={rate}><th scope="row">{formatFixed(Number(rate), 6)} {Number(rate) === 83 ? '(demo mapping)' : '(GDP PPP sensitivity)'}</th><td>{formatFixed(row.mean_pairwise_agreement * 100, 2)}%</td><td>{row.fleiss_kappa === null ? 'Undefined' : formatFixed(row.fleiss_kappa, 4)}</td><td>{row.out_of_training_range.claim_amount.count}/{row.cases}</td><td>{row.out_of_training_range.patient_income.count}/{row.cases}</td></tr>)}
      </tbody></table></div>
      <p>The lower agreement and out-of-range inputs do not validate PPP for individual claims. The website continues to use the configured factor of 83.</p>
    </div>}
    <div className="card">
      <div className="public-data-filters">
        <label>Source<select value={sourceId} onChange={event => setSourceId(event.target.value)}><option value="all">All official sources</option>{data.sources.map(source => <option key={source.id} value={source.id}>{source.publisher}</option>)}</select></label>
        <label>Search observations<input type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder="Series, year or estimate" /></label>
      </div>
      <p role="status">Showing {rows.length} of {data.observations_count} published observations.</p>
      <div className="public-data-table" role="region" aria-label="Published public observations" tabIndex={0}>
        <table><thead><tr><th scope="col">Observation</th><th scope="col">Period</th><th scope="col">Published value</th><th scope="col">Unit</th><th scope="col">Source / estimate</th></tr></thead>
          <tbody>{rows.map(row => <tr key={row.id}><th scope="row">{row.series}</th><td>{row.period}{row.base_year && <small>Base {row.base_year}</small>}</td><td>{formatFixed(row.value, row.unit.includes('international') ? 6 : Number.isInteger(row.value) ? 0 : 2)}</td><td>{row.unit}</td><td><a href={data.sources.find(source => source.id === row.source_id)!.url} target="_blank" rel="noopener noreferrer">{data.sources.find(source => source.id === row.source_id)!.publisher}</a><small>{row.estimate}</small></td></tr>)}</tbody>
        </table>
        {!rows.length && <p>No observations match these filters.</p>}
      </div>
    </div>
    <div className="card"><h3>Provenance and permitted use</h3>{data.sources.map(source => <article key={source.id} className="public-data-source"><h4>{source.publisher}</h4><a href={source.url} target="_blank" rel="noopener noreferrer">{source.title}</a><p>{source.reuse}</p></article>)}<ul>{data.limitations.map(note => <li key={note}>{note}</li>)}</ul></div>
  </section>
}
