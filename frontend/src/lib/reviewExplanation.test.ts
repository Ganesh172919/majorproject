import { describe,it,expect } from 'vitest'
import { explanationClaim,verifyBoundExplanation } from './reviewExplanation'

const input={ClaimAmount:83000,PatientIncome:5395000,PatientAge:45,PatientGender:'F',PatientMaritalStatus:'Married',
  PatientEmploymentStatus:'Employed',ProviderSpecialty:'Cardiology',ClaimType:'Routine',ClaimSubmissionMethod:'Online',ClaimDate:'2024-03-15'}
async function sha(text:string){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text)))].map(b=>b.toString(16).padStart(2,'0')).join('')}
async function packet(claim=input){
  const canonical=JSON.stringify({...claim,ClaimAmount:claim.ClaimAmount/83,PatientIncome:claim.PatientIncome/83})
  const digest=await sha(canonical)
  const body={schema_version:'major-evidence-agent-v1',status:'verified',engine:'test-only digest fixture',
    recommendation:{requires_human_review:true},reasoning:[],evidence:{claim_sha256:digest},trace:[],verification:{},budget:{},limitations:[]}
  const payload=JSON.stringify(body)
  return {...body,proof:{algorithm:'SHA-256',canonical_payload:payload,sha256:await sha(payload)},
    request_binding:{canonical_claim:canonical,claim_sha256:digest},presentation:{inr_per_model_unit:83}}
}

describe('claim-bound review explanations',()=>{
  it('strips all operational references and outcomes from the ten-field explanation input',()=>{
    const result=explanationClaim({...input,ClaimID:'private',ProviderID:'private',ClaimStatus:'Denied',Cluster:1})
    expect(Object.keys(result)).toHaveLength(10);expect(result).not.toHaveProperty('ClaimID');expect(result).not.toHaveProperty('ClaimStatus');expect(result).not.toHaveProperty('Cluster')
  })
  it('requires a complete context instead of guessing demographic values',()=>{
    const {PatientAge:_,...missing}=input;expect(()=>explanationClaim(missing)).toThrow('All ten')
  })
  it('accepts a content-valid packet for the exact submitted INR context',async()=>{
    expect(await verifyBoundExplanation(await packet(),input,83)).toBe(true)
  })
  it('rejects an otherwise valid result for another amount, income, date or person context',async()=>{
    const data=await packet()
    for(const change of [{ClaimAmount:83001},{PatientIncome:5395001},{ClaimDate:'2024-03-16'},{PatientAge:46}])
      expect(await verifyBoundExplanation(data,{...input,...change},83)).toBe(false)
  })
  it('rejects modified evidence, binding text, digest and presentation mapping',async()=>{
    for(const mutate of [(d:any)=>{d.evidence.claim_sha256='0'.repeat(64)},(d:any)=>{d.request_binding.canonical_claim='{}'},
      (d:any)=>{d.request_binding.claim_sha256='0'.repeat(64)},(d:any)=>{d.presentation.inr_per_model_unit=84},(d:any)=>{delete d.request_binding}]){
      const data:any=await packet();mutate(data);expect(await verifyBoundExplanation(data,input,83)).toBe(false)
    }
  })
  it('rejects a coherently hashed explanation for a different claim',async()=>{
    expect(await verifyBoundExplanation(await packet({...input,PatientAge:46}),input,83)).toBe(false)
  })
})
