import {describe,it,expect} from 'vitest'
import {buildIntake,emptyIntake,fictionalIntake,intakeLineTotal,verifyIntakeReceipt} from './intake'
function basic(){return {...emptyIntake(),claim_ref:'c1',member_ref:'m1',provider_ref:'p1',service_start:'2024-03-15',service_end:'2024-03-15',claim_type:'Outpatient',amount_inr:'0.30',declared_inr:true}}
describe('source-bound operational intake',()=>{
  it('requires an explicit currency declaration and never invents model context',()=>{
    expect(()=>buildIntake({...basic(),declared_inr:false})).toThrow(/Confirm/)
    const row=buildIntake(basic());expect(row.amount_inr).toBe('0.30');expect(row.claim_ref).toBe('C1');expect(row.model_context).toBeNull()
    expect(row.claimed_items).toEqual([]);expect(row.invoice_total_inr).toBeNull()
  })
  it('checks exact calendar dates, ordering, reference shape and paired policy dates',()=>{
    for(const value of [{service_start:'2024-02-30'},{service_end:'2024-03-14'},{coverage_start:'2024-01-01'},
      {claim_ref:'Patient Name'},{provider_ref:'../private'}])expect(()=>buildIntake({...basic(),...value})).toThrow()
    expect(buildIntake({...basic(),service_start:'2024-02-29'}).service_start).toBe('2024-02-29')
  })
  it('rejects grouped, sub-paise, negative, nonfinite or oversized amounts',()=>{
    for(const amount_inr of ['1,000','0.001','-1','NaN','Infinity','1000000000.01'])expect(()=>buildIntake({...basic(),amount_inr})).toThrow()
    expect(buildIntake({...basic(),amount_inr:'1000000000.00'}).amount_inr).toBe('1000000000.00')
  })
  it('keeps exact line arithmetic separate from the supplied claim amount',()=>{
    const row=buildIntake({...basic(),lines:[{service_code:'s1',quantity:'3',unit_price_inr:'0.10',discount_inr:'',tax_inr:''}]})
    expect(intakeLineTotal(row)).toBe('0.30');expect(row.claimed_items[0].tax_inr).toBe('0.00')
    const mismatch=buildIntake({...fictionalIntake()});expect(intakeLineTotal(mismatch)).toBe('800000.00');expect(mismatch.amount_inr).toBe('830000.00')
    const huge=buildIntake({...basic(),lines:[{service_code:'S',quantity:'10000',unit_price_inr:'1000000000',discount_inr:'0',tax_inr:'0'}]})
    expect(intakeLineTotal(huge)).toBe('10000000000000.00')
  })
  it('requires every selected model-context field, and excludes raw identity/outcome keys',()=>{
    expect(()=>buildIntake({...basic(),model_enabled:true})).toThrow(/age/)
    const draft={...fictionalIntake(),PatientID:'PRIVATE',ClaimStatus:'Approved'}
    const claim=buildIntake(draft);expect(Object.keys(claim.model_context!)).toHaveLength(7)
    expect(JSON.stringify(claim)).not.toContain('PRIVATE');expect(JSON.stringify(claim)).not.toContain('ClaimStatus')
    expect(()=>buildIntake({...draft,gender:''})).toThrow(/gender/)
  })
  it('rejects invalid quantities and line discounts without silently repairing them',()=>{
    for(const changes of [{quantity:'0'},{quantity:'1.5'},{quantity:'10001'},{discount_inr:'1.01'}])
      expect(()=>buildIntake({...basic(),lines:[{service_code:'S',quantity:'1',unit_price_inr:'1.00',discount_inr:'0',tax_inr:'0',...changes}]})).toThrow()
  })
  it('binds a returned saved case to the exact normalized submitted evidence',()=>{
    const claim=buildIntake(basic()),response:any={id:1,records:[claim],report:{method_version:'prepayment-review-v1',records:[{claim_ref:'C1',amount_inr:'0.30',requires_human_review:true}]}}
    expect(verifyIntakeReceipt(response,claim)).toBe(true)
    expect(verifyIntakeReceipt({...response,id:-1},claim)).toBe(false);expect(verifyIntakeReceipt({report:{method_version:'prepayment-review-v1'}},claim)).toBe(false)
    response.records=[{...claim,member_ref:'OTHER'}];expect(verifyIntakeReceipt(response,claim)).toBe(false)
    response.records=[claim];response.report.records[0].amount_inr='0.31';expect(verifyIntakeReceipt(response,claim)).toBe(false)
  })
})
