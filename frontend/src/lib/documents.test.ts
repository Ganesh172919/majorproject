import {describe,it,expect} from 'vitest'
import {fileDigest,verifyDocumentReport} from './documents'
const context={claim_reference:'DOC-1',remember_fingerprint:false,document_currency:'INR',expected_amount_inr:'1000.00'}
async function packet(){
  const sha=await fileDigest(new Blob(['test-only document bytes']))
  const body={schema_version:'document-review-v1',sha256:sha,request_context:context,requires_human_review:true,model_score:null,cloud_calls:0}
  const canonical=JSON.stringify(body)
  return {...body,proof:{algorithm:'SHA-256',canonical_payload:canonical,sha256:await fileDigest(new Blob([canonical]))}}
}
describe('local document evidence binding',()=>{
  it('accepts only the matching file and exact declared request context',async()=>{
    const data=await packet();expect(await verifyDocumentReport(data,data.sha256,context)).toBe(true)
    expect(await verifyDocumentReport(data,'0'.repeat(64),context)).toBe(false)
    expect(await verifyDocumentReport(data,data.sha256,{...context,expected_amount_inr:'1000.01'})).toBe(false)
    expect(await verifyDocumentReport(data,data.sha256,{...context,remember_fingerprint:true})).toBe(false)
  })
  it('rejects modified content, missing human review and invented model scores',async()=>{
    for(const change of [{cloud_calls:1},{model_score:.9},{requires_human_review:false},{request_context:{...context,document_currency:'unknown'}}]){
      const data=await packet();expect(await verifyDocumentReport({...data,...change},data.sha256,context)).toBe(false)
    }
  })
})
