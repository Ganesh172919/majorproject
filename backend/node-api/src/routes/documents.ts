/** Private, bounded local document inspection. No multipart dependency or cloud upload. */
import { Router,raw,type RequestHandler } from 'express'
import { requireAuth } from './auth.js'
import { inferenceLimit } from '../shared/rateLimits.js'
import { InflightGate } from '../shared/concurrency.js'
import { upstreamFetch } from '../shared/upstream.js'

const router=Router(),slots=new InflightGate(2,0,0)
const maximum=10*1024*1024

export async function documentForm(body:Buffer,contentType:string):Promise<FormData> {
  if(!/^multipart\/form-data\s*;/i.test(contentType))throw new Error('Use a multipart document upload')
  const incoming=await new Request('http://127.0.0.1/',{method:'POST',headers:{'Content-Type':contentType},body:Uint8Array.from(body)}).formData()
  const allowed=new Set(['file','claim_reference','remember_fingerprint','document_currency','expected_amount_inr'])
  const seen=new Set<string>()
  for(const [key] of incoming){if(!allowed.has(key)||seen.has(key))throw new Error('Unknown or repeated document field');seen.add(key)}
  const file=incoming.get('file')
  if(!(file instanceof File)||file.size===0)throw new Error('Choose one nonempty PDF, PNG or JPEG file')
  if(file.size>maximum)throw Object.assign(new Error('Document must be at most 10 MB'),{status:413})
  const bytes=new Uint8Array(await file.slice(0,8).arrayBuffer())
  const pdf=String.fromCharCode(...bytes.slice(0,5))==='%PDF-'
  const png=[137,80,78,71,13,10,26,10].every((value,index)=>bytes[index]===value)
  const jpeg=bytes[0]===255&&bytes[1]===216&&bytes[2]===255
  if(!pdf&&!png&&!jpeg)throw new Error('Upload a PDF, PNG or JPEG with a matching file signature')
  const ref=incoming.get('claim_reference')??'',remember=incoming.get('remember_fingerprint')??'false'
  const currency=incoming.get('document_currency')??'unknown',expected=incoming.get('expected_amount_inr')??''
  if([ref,remember,currency,expected].some(value=>typeof value!=='string'))throw new Error('Document options must be text fields')
  if(ref&&(!/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,59}$/.test(String(ref))))throw new Error('Use an opaque document reference of at most 60 characters')
  if(!['true','false'].includes(String(remember))||!['unknown','INR'].includes(String(currency)))throw new Error('Invalid document options')
  if(expected&&(!/^(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?$/.test(String(expected))||Number(expected)>1e9))throw new Error('Expected amount must use INR digits with at most two decimals')
  const output=new FormData()
  const name=(file.name.split(/[\\/]/).pop()??'document').replace(/[^A-Za-z0-9_.-]/g,'_').slice(0,100)||'document'
  output.set('file',file,name);output.set('remember_fingerprint',String(remember));output.set('document_currency',String(currency))
  if(ref)output.set('claim_reference',String(ref).toUpperCase())
  if(expected)output.set('expected_amount_inr',String(expected))
  return output
}

router.use((_req,res,next)=>{res.setHeader('Cache-Control','private, no-store');next()})
export function documentSlot(gate:InflightGate,parse:RequestHandler=raw({type:()=>true,limit:'11mb',inflate:false})):RequestHandler{
  return async(req,res,next)=>{
  try{
    const release=await gate.acquire(0)
    res.locals.documentRelease=release
    res.once('finish',release)
    res.once('close',()=>{if(!res.locals.documentProcessing)release()})
    parse(req,res,error=>{
      if(error){release();next(error);return}
      if(res.destroyed||req.aborted){release();return}
      res.locals.documentProcessing=true;next()
    })
  }catch(error){next(error)}
  }
}
router.post('/inspect',requireAuth,inferenceLimit,documentSlot(slots),async(req,res,next)=>{
  try{
    let form:FormData
    try{form=await documentForm(req.body,String(req.headers['content-type']??''))}
    catch(error:any){res.status(error?.status===413?413:400).json({error:error instanceof Error?error.message:'Invalid document upload'});return}
    const response=await upstreamFetch('portal','/api/documents/inspect',{method:'POST',headers:{cookie:req.headers.cookie??''},body:form,signal:AbortSignal.timeout(45_000)})
    res.status(response.status).json(await response.json())
  }catch(error){next(error)}finally{res.locals.documentRelease?.()}
})
export default router
