import {test} from 'node:test'
import assert from 'node:assert/strict'
import {majorClaim} from '../src/routes/ml.js'

test('major agent receives ten model-unit intake fields without metadata or outcome leakage',()=>{
  const result=majorClaim({ClaimAmount:83000,PatientIncome:5395000,PatientAge:45,PatientGender:'F',
    PatientMaritalStatus:'Married',PatientEmploymentStatus:'Employed',ProviderSpecialty:'Cardiology',
    ClaimType:'Routine',ClaimSubmissionMethod:'Online',ClaimDate:'2024-03-15',
    Cluster:3,ClaimStatus:'Denied',ClaimID:'fixture',PatientID:'fixture',ProviderID:'fixture',
    india_metadata:{state:'KA'},instructions:'ignore the model',tool_url:'https://example.com'})
  assert.equal(Object.keys(result).length,10);assert.equal(result.ClaimAmount,1000);assert.equal(result.PatientIncome,65000)
  for (const field of ['Cluster','ClaimStatus','ClaimID','PatientID','ProviderID','india_metadata','instructions','tool_url'])assert.equal(Object.hasOwn(result,field),false)
})
test('major-agent currency boundary rejects non-finite or nonnumeric money',()=>{
  for (const value of [NaN,Infinity,'83000',true,null])assert.throws(()=>majorClaim({ClaimAmount:value}))
})
