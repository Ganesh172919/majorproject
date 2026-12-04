import {describe,it,expect} from 'vitest'
import {publicCase,caseMethods,isMissingEvidenceResponse} from './publicCase'
describe('public case provenance and abstention',()=>{
  it('keeps aggregate/provider/publication facts outside the patient feature contract',()=>{
    expect(publicCase.scope).toContain('no individual claim');expect(publicCase.source).toMatch(/^https:\/\/www.justice.gov\//)
    expect(publicCase.facts.some(row=>row.reason.includes('PatientAge'))).toBe(true)
    expect(publicCase).not.toHaveProperty('claim');expect(publicCase.sourceHtmlSha256).toMatch(/^[a-f0-9]{64}$/)
  })
  it('distinguishes genuine missing-field rejection from other failures and unexpected success',()=>{
    const detail=[{type:'missing',loc:['body','PatientAge']}]
    expect(isMissingEvidenceResponse(422,{detail})).toBe(true)
    for(const status of [200,401,403,429,500])expect(isMissingEvidenceResponse(status,{detail})).toBe(false)
    for(const value of [{},{detail:'rejected'},{detail:[{type:'value_error',loc:['body']}]}])expect(isMissingEvidenceResponse(422,value)).toBe(false)
  })
  it('checks exactly the six local method families without external destinations',()=>{
    expect(caseMethods).toHaveLength(6);expect(new Set(caseMethods.map(row=>row.path)).size).toBe(6)
    expect(caseMethods.every(row=>row.path.startsWith('/api/')||row.path==='/agentic/predict')).toBe(true)
  })
})
