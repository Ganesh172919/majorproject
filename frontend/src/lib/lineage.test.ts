import {describe,it,expect} from 'vitest'
import {lineageReference,verifyLineage} from './lineage'
function stable(value:any):string{return value===null||typeof value!=='object'?JSON.stringify(value):Array.isArray(value)?'['+value.map(stable).join(',')+']':'{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+stable(value[k])).join(',')+'}'}
async function signed(payload:any){const {content_sha256:_,...data}=payload;const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(stable(data)));return {...data,content_sha256:[...new Uint8Array(bytes)].map(n=>n.toString(16).padStart(2,'0')).join('')}}
const base=()=>({schema_version:'claim-lineage-v1',requested_claim_ref:'A',root_claim_ref:'A',current_claim_ref:'B',requested_is_current:false,
  snapshot_utc:'2026-12-04T12:00:00+00:00',model_calls:0,requires_human_review:true,scope:'Account-supplied references only',nodes:[
    {claim_ref:'A',replaces_claim_ref:null,current:false,amount_inr:'100.10',amount_change_inr:null,changed_fields:[],service_start:'2024-03-15',service_end:'2024-03-15',latest_case:null},
    {claim_ref:'B',replaces_claim_ref:'A',current:true,amount_inr:'100.20',amount_change_inr:'0.10',changed_fields:['amount_inr'],service_start:'2024-03-15',service_end:'2024-03-15',latest_case:{id:2,run_id:2,claim_ref:'B',status:'OPEN',version:1,resolution:null}}]})
describe('claim lineage verification',()=>{
  it('normalizes opaque references and binds exact decimal deltas and requested claim',async()=>{
    expect(lineageReference(' a:1 ')).toBe('A:1');expect(()=>lineageReference('Patient Name')).toThrow();expect(()=>lineageReference('../private')).toThrow()
    const report=await signed(base());expect(await verifyLineage(report,'a')).toBe(true);expect(await verifyLineage(report,'OTHER')).toBe(false)
    report.nodes[1].amount_inr='100.21';expect(await verifyLineage(report,'A')).toBe(false)
  })
  it('rejects coherently rehashed wrong deltas, forks, duplicate/current markers and foreign cases',async()=>{
    for(const mutate of [(r:any)=>r.nodes[1].amount_change_inr='0.11',(r:any)=>r.nodes[1].replaces_claim_ref='UNRELATED',
      (r:any)=>r.nodes[0].current=true,(r:any)=>r.nodes[1].claim_ref='A',(r:any)=>r.current_claim_ref='A',
      (r:any)=>r.nodes[1].latest_case.claim_ref='OTHER',(r:any)=>r.model_calls=1]){
      const report=base();mutate(report);expect(await verifyLineage(await signed(report),'A')).toBe(false)
    }
  })
  it('handles exact reductions and rejects missing proof or sub-paise amounts',async()=>{
    const report=base();report.nodes[1].amount_inr='90.00';report.nodes[1].amount_change_inr='-10.10'
    expect(await verifyLineage(await signed(report),'A')).toBe(true)
    report.nodes[1].amount_inr='90.001';expect(await verifyLineage(await signed(report),'A')).toBe(false)
    expect(await verifyLineage(base(),'A')).toBe(false)
  })
})
