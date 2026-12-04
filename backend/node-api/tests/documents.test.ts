import test from 'node:test'
import assert from 'node:assert/strict'
import { documentForm,documentSlot } from '../src/routes/documents.js'
import { InflightGate } from '../src/shared/concurrency.js'
import { EventEmitter } from 'node:events'

async function body(options:Record<string,string>={},file=new File(['%PDF-1.4\nfixture'],'fake.pdf',{type:'application/pdf'})){
  const form=new FormData();form.set('file',file);for(const [key,value] of Object.entries(options))form.set(key,value)
  const request=new Request('http://127.0.0.1',{method:'POST',body:form})
  return {bytes:Buffer.from(await request.arrayBuffer()),type:request.headers.get('content-type')!}
}
test('document proxy preserves bytes and source INR without model-unit conversion',async()=>{
  const source=await body({expected_amount_inr:'83000.01',document_currency:'INR',claim_reference:'doc-1',remember_fingerprint:'true'})
  const parsed=await documentForm(source.bytes,source.type)
  assert.equal(parsed.get('expected_amount_inr'),'83000.01');assert.equal(parsed.get('claim_reference'),'DOC-1')
  assert.equal(await (parsed.get('file') as File).text(),'%PDF-1.4\nfixture')
})
test('document proxy rejects unsupported signatures, cloud flags and leaked model fields',async()=>{
  for(const options of [{allow_cloud_vlm:'true'},{ClaimStatus:'Denied'},{expected_amount_inr:'1e3'},{remember_fingerprint:'yes'},{claim_reference:'private reference'}]){
    const source=await body(options);await assert.rejects(documentForm(source.bytes,source.type))
  }
  const source=await body({},new File(['not an image'],'image.png',{type:'image/png'}))
  await assert.rejects(documentForm(source.bytes,source.type),/signature/)
})
test('document proxy rejects repeated multipart fields and size overflow',async()=>{
  const form=new FormData();form.append('file',new File(['%PDF-x'],'x.pdf'));form.append('remember_fingerprint','true');form.append('remember_fingerprint','false')
  const request=new Request('http://127.0.0.1',{method:'POST',body:form})
  await assert.rejects(documentForm(Buffer.from(await request.arrayBuffer()),request.headers.get('content-type')!),/repeated/)
  const large=await body({},new File([new Uint8Array(10*1024*1024+1)],'large.pdf'))
  await assert.rejects(documentForm(large.bytes,large.type),/10 MB/)
})
test('disconnect after parsing holds its document permit until actual processing ends',async()=>{
  const gate=new InflightGate(1,0,0),response:any=Object.assign(new EventEmitter(),{locals:{},destroyed:false})
  const middleware=documentSlot(gate,((_req:any,_res:any,next:any)=>next()) as any)
  await middleware({aborted:false} as any,response,()=>{})
  assert.equal(gate.active,1);response.destroyed=true;response.emit('close')
  assert.equal(gate.active,1);await assert.rejects(gate.acquire(0))
  response.locals.documentRelease();assert.equal(gate.active,0)
})
test('malformed or interrupted upload bodies release their permit without starting work',async()=>{
  for(const interrupted of [false,true]){
    const gate=new InflightGate(1,0,0),response:any=Object.assign(new EventEmitter(),{locals:{},destroyed:interrupted})
    const middleware=documentSlot(gate,((_req:any,_res:any,next:any)=>next(interrupted?undefined:new Error('bad multipart'))) as any)
    let called=0;await middleware({aborted:interrupted} as any,response,()=>{called++})
    assert.equal(gate.active,0);assert.equal(called,interrupted?0:1)
  }
})
