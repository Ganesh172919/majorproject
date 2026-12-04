import { describe,it,expect } from 'vitest'
import { parsePreventionImport,preventionDemo,preventionCsvTemplate,verifyPreventionProof } from './prevention'

describe('operational claim imports',()=>{
  it('preserves decimal strings, handles CRLF/quoted fields and explicit claim line quantities',()=>{
    const source=preventionCsvTemplate+'C1,M1,P1,"INV-001",S1,2024-03-01,2024-03-01,Outpatient,0.30,0.30,,,3,0.10\r\n'
    const [row]=parsePreventionImport(source)
    expect(row.amount_inr).toBe('0.30');expect(row.claimed_items).toEqual([{service_code:'S1',quantity:3,unit_price_inr:'0.10'}])
  })
  it('supports the explicitly fabricated multi-method example and JSON arrays/wrappers',()=>{
    expect(parsePreventionImport(JSON.stringify(preventionDemo()))).toHaveLength(12)
    expect(parsePreventionImport(JSON.stringify({records:preventionDemo()}))).toHaveLength(12)
  })
  it('does not invent an inpatient discharge date or silently reinterpret grouped money',()=>{
    const prefix='claim_ref,member_ref,provider_ref,service_start,claim_type,amount_inr\n'
    expect(()=>parsePreventionImport(prefix+'C1,M1,P1,2024-03-01,Inpatient,100')).toThrow(/service_end/)
    expect(()=>parsePreventionImport(prefix+'C1,M1,P1,2024-03-01,Outpatient,"1,00"')).toThrow(/grouping/)
    expect(parsePreventionImport(prefix+'C1,M1,P1,2024-03-01,Outpatient,100')[0].service_end).toBe('2024-03-01')
  })
  it('rejects outcome/ID feature columns, duplicate headers/references and malformed CSV',()=>{
    const prefix='claim_ref,member_ref,provider_ref,service_start,claim_type,amount_inr'
    for(const source of [prefix+',ClaimStatus\nC1,M1,P1,2024-03-01,Outpatient,100,Approved',
      prefix+',PatientID\nC1,M1,P1,2024-03-01,Outpatient,100,PERSON',
      prefix+',claim_ref\nC1,M1,P1,2024-03-01,Outpatient,100,C2',
      prefix+'\n"C1,M1',prefix+'\nC1,M1',
      JSON.stringify([{claim_ref:'a'},{claim_ref:'A'}]),'{}'])expect(()=>parsePreventionImport(source)).toThrow()
  })
  it('bounds input size and row count',()=>{
    expect(()=>parsePreventionImport(' '.repeat(512_001))).toThrow(/500 KB/)
    expect(()=>parsePreventionImport(JSON.stringify(Array.from({length:101},(_,i)=>({claim_ref:'C'+i}))))).toThrow(/100/)
  })
})

describe('agent content binding',()=>{
  it('rejects a response for another claim or lacking a content proof',async()=>{
    expect(await verifyPreventionProof({schema_version:'prevention-agent-v1'},1,'C1')).toBe(false)
    expect(await verifyPreventionProof({schema_version:'prevention-agent-v1',status:'verified',recommendation:{requires_human_review:true},context:{run_id:1,claim_ref:'C2'}},1,'C1')).toBe(false)
  })
})
