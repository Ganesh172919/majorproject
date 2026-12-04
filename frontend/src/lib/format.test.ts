import { describe, expect, it } from 'vitest'
import { compactMoney, formatDate, formatDateTime, formatFixed, formatMoney, formatPercent, formatTime, parseMoney } from './format'
import { displayEnum } from './enums'
import states from '../../../Approch-1/knowledge/india/states.json'

describe('Indian presentation boundaries', () => {
  it('parses Indian/Western commas and paise without accepting malformed grouping or nonfinite values', () => {
    for (const value of ['₹1,50,000.25', '150,000.25', '150000.25']) expect(parseMoney(value)).toBe(150000.25)
    for (const value of ['', '-1', '1,2,3', '12,34', '1e5', 'Infinity', '₹', '1.2.3']) expect(parseMoney(value)).toBeNull()
    expect(parseMoney(0)).toBe(0)
    expect(parseMoney(Infinity)).toBeNull()
    expect(formatMoney(150000.25)).toBe('₹1,50,000.25')
    expect(formatMoney(NaN)).toBe('—')
    expect(compactMoney(150000)).toBe('₹1.5 lakh')
    expect(compactMoney(25000000)).toBe('₹2.5 crore')
    expect(formatFixed(123456.5, 1)).toBe('1,23,456.5')
    expect(formatPercent(.125, 1)).toBe('12.5%')
  })
  it('uses IST and interprets legacy SQLite timestamps as UTC', () => {
    expect(formatDate('2024-02-29')).toBe('29/02/2024')
    expect(formatDate('2024-02-30')).toBe('—')
    expect(formatDateTime('2026-12-01 20:00:00')).toBe('02/12/2026 · 01:30:00 IST')
    expect(formatTime('2026-12-01T18:30:00Z')).toBe('00:00:00 IST')
    expect(formatDate('not-a-date')).toBe('—')
  })
  it('changes labels while preserving unknown wire values and current state codes', () => {
    expect(displayEnum('Orthopedics')).toBe('Orthopaedics')
    expect(displayEnum('Inpatient')).toBe('Inpatient (IPD)')
    expect(displayEnum('FutureWireValue')).toBe('FutureWireValue')
    expect(new Set(states.map(state => state.code)).size).toBe(36)
    expect(states.find(state => state.name === 'Telangana')?.code).toBe('IN-TS')
    expect(states.find(state => state.name === 'Odisha')?.code).toBe('IN-OD')
  })
})
