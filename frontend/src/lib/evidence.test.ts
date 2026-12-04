import {describe,it,expect} from 'vitest'
import {verifyEvidenceProof} from './evidence'

async function fixture() {
  const payload={schema_version:'major-evidence-agent-v1',status:'verified',engine:'local fixture',
    recommendation:{requires_human_review:true,route:'MANUAL_REVIEW',score:.4},reasoning:[{id:'MODEL',summary:'Fixture'}],
    evidence:{assessment:{decision_score:.4}},trace:[],verification:{critical_evidence_valid:true},budget:{tool_calls:1},limitations:[]}
  const canonical=JSON.stringify(payload)
  const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical))
  return {...payload,proof:{algorithm:'SHA-256',canonical_payload:canonical,
    sha256:[...new Uint8Array(hash)].map(b=>b.toString(16).padStart(2,'0')).join('')}}
}
describe('major-project investigation content integrity',()=>{
  it('accepts a matching model-unit payload with separate gateway presentation',async()=>{
    expect(await verifyEvidenceProof({...await fixture(),presentation:{amount_currency:'INR',inr_per_model_unit:83}})).toBe(true)
  })
  it('rejects changed evidence, recommendations and reasoning',async()=>{
    for (const change of [(d:any)=>{d.evidence.assessment.decision_score=.9},(d:any)=>{d.recommendation.route='ROUTINE_REVIEW'},
                         (d:any)=>{d.reasoning[0].summary='Altered claim'}]) {
      const data=await fixture();change(data);expect(await verifyEvidenceProof(data)).toBe(false)
    }
  })
  it('rejects a changed canonical payload or digest',async()=>{
    const data=await fixture();data.proof.canonical_payload+=' ';expect(await verifyEvidenceProof(data)).toBe(false)
    data.proof.sha256='0'.repeat(64);expect(await verifyEvidenceProof(data)).toBe(false)
  })
  it('rejects malformed schemas and automated eligibility decisions',async()=>{
    for (const data of [null,{}, {...await fixture(),schema_version:'unknown'},
      {...await fixture(),recommendation:{requires_human_review:false}}])expect(await verifyEvidenceProof(data)).toBe(false)
  })
})
