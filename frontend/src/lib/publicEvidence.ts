export interface PublicSource {
  id: string; publisher: string; title: string; url: string; publication_date?: string
  retrieved_utc: string; source_last_updated?: string; reuse: string
}
export interface PublicObservation {
  id: string; source_id: string; series: string; period: string; value: number
  unit: string; estimate: string; base_year?: string; aggregation_level: string; fraud_label_available: false
}
export interface PublicEvidence {
  schema_version: number; recorded_utc: string; data_class: string; observations_count: number
  claim_level_records: number; sources: PublicSource[]; observations: PublicObservation[]
  ppp_sensitivity: {reference_year: number; inr_per_international_dollar: number; source_last_updated: string; note: string}
  derived: Array<{id: string; value: number; unit: string; interpretation: string}>
  limitations: string[]
}
const trustedHosts = new Set(['api.worldbank.org', 'www.rbi.org.in', 'www.pib.gov.in', 'sansad.in'])
export function parsePublicEvidence(value: unknown): PublicEvidence {
  const data = value as PublicEvidence
  if (!data || data.schema_version !== 1 || data.claim_level_records !== 0 || !Array.isArray(data.sources)
      || !Array.isArray(data.observations) || data.observations.length !== data.observations_count
      || data.observations.length > 10000 || !Array.isArray(data.limitations) || !Array.isArray(data.derived)
      || !Number.isFinite(data.ppp_sensitivity?.inr_per_international_dollar) || data.ppp_sensitivity.inr_per_international_dollar <= 0) {
    throw new Error('Public evidence has an invalid or incompatible data contract.')
  }
  const ids = new Set(data.sources.map(source => source.id))
  if (ids.size !== data.sources.length || !data.sources.length) throw new Error('Public source registry is incomplete.')
  for (const source of data.sources) {
    const url = new URL(source.url)
    if (url.protocol !== 'https:' || !trustedHosts.has(url.hostname) || url.username || url.password) throw new Error('Unexpected public source link.')
  }
  const rowIds = new Set<string>()
  for (const row of data.observations) {
    if (rowIds.has(row.id) || !ids.has(row.source_id) || !Number.isFinite(row.value) || row.fraud_label_available !== false
        || row.aggregation_level !== 'National aggregate' || !row.period || !row.unit || !row.series) {
      throw new Error('An observation is missing provenance or incorrectly claims a fraud label.')
    }
    rowIds.add(row.id)
  }
  return data
}

export function filterPublicObservations(data: PublicEvidence, sourceId: string, query: string) {
  const term = query.trim().toLocaleLowerCase('en-IN')
  return data.observations.filter(row => (sourceId === 'all' || row.source_id === sourceId)
    && (!term || `${row.series} ${row.period} ${row.unit} ${row.estimate} ${row.base_year ?? ''}`.toLocaleLowerCase('en-IN').includes(term)))
}
