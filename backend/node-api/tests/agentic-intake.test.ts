import assert from 'node:assert/strict'
import test from 'node:test'
import {missingAgenticFields} from '../src/agentic/predict.js'
test('Empty or source-aggregate context cannot acquire a demo patient',()=>{
  assert.equal(missingAgenticFields({}).length,6)
  assert.equal(missingAgenticFields({provider_age:62,scheme_total_usd:24000000,publication_date:'2025-11-20'}).length,6)
})
test('Both supported explicit field conventions remain valid',()=>{
  assert.deepEqual(missingAgenticFields({ClaimAmount:0,PatientAge:0,PatientIncome:0,ClaimType:'Routine',ProviderSpecialty:'Cardiology',ClaimSubmissionMethod:'Online'}),[])
  assert.deepEqual(missingAgenticFields({claim_amount:0,patient_age:0,patient_income:0,claim_type:'Routine',provider_specialty:'Cardiology',submission_method:'Online'}),[])
})
test('Null and empty required values remain missing instead of activating defaults',()=>{
  assert.equal(missingAgenticFields({ClaimAmount:null,PatientAge:'',PatientIncome:undefined}).length,6)
})
