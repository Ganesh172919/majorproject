import { describe, expect, it } from 'vitest'
import { filterPublicObservations, parsePublicEvidence } from './publicEvidence'

const fixture = () => ({
  schema_version: 1, recorded_utc: '2026-12-02T15:00:00Z', data_class: 'Unit-test aggregate fixture',
  observations_count: 1, claim_level_records: 0,
  sources: [{ id: 'wb', publisher: 'World Bank', title: 'Fixture', url: 'https://api.worldbank.org/v2/', retrieved_utc: '', reuse: 'Fixture only' }],
  observations: [{ id: 'nni', source_id: 'wb', series: 'Per-capita national income', period: '2024-25', value: 192774,
    unit: 'INR per person per year', estimate: 'First revised', base_year: '2022-23', aggregation_level: 'National aggregate', fraud_label_available: false }],
  ppp_sensitivity: { reference_year: 2024, inr_per_international_dollar: 20.45, source_last_updated: '2026-11-11', note: '' }, derived: [], limitations: [],
})
describe('public data provenance boundary', () => {
  it('filters published observations without inventing missing patient fields', () => {
    const data = parsePublicEvidence(fixture())
    expect(filterPublicObservations(data, 'all', 'FIRST REVISED')).toHaveLength(1)
    expect(filterPublicObservations(data, 'other', '')).toHaveLength(0)
    expect(filterPublicObservations(data, 'all', 'fraud')).toHaveLength(0)
    expect(data.claim_level_records).toBe(0)
  })
  it('rejects unproven fraud labels, invalid provenance, unsafe source links and duplicate observations', () => {
    const labelled = fixture(); labelled.observations[0].fraud_label_available = true
    expect(() => parsePublicEvidence(labelled)).toThrow('fraud label')
    const unsafe = fixture(); unsafe.sources[0].url = 'javascript:alert(1)'
    expect(() => parsePublicEvidence(unsafe)).toThrow('source link')
    const duplicate = fixture(); duplicate.observations.push(duplicate.observations[0]); duplicate.observations_count = 2
    expect(() => parsePublicEvidence(duplicate)).toThrow('provenance')
  })
})
