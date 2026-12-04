/** Operational INR evidence deliberately bypasses the legacy model-unit mapper. */
import { Router } from 'express'
import { requireAuth } from './auth.js'
import { upstreamFetch } from '../shared/upstream.js'
import { batchLimit,inferenceLimit } from '../shared/rateLimits.js'
import { inrPerModelUnit,inputWarnings,unitsToInr } from '../shared/currency.js'

const router=Router()
const id=(value:unknown)=>typeof value==='string'&&/^[1-9][0-9]{0,9}$/.test(value)
const ref=(value:unknown)=>typeof value==='string'&&/^[A-Z0-9][A-Z0-9_.:-]{0,63}$/.test(value)
export function preventionPresentation(data:any){
  const claim=data?.context?.model_claim
  return {amount_currency:'INR',inr_per_model_unit:inrPerModelUnit,
    input_warnings:claim?inputWarnings({...claim,ClaimAmount:unitsToInr(claim.ClaimAmount),PatientIncome:unitsToInr(claim.PatientIncome)}):[]}
}

router.use((_req,res,next)=>{res.setHeader('Cache-Control','private, no-store');next()})
router.use(requireAuth)
router.get('/claims/:claimRef/lineage',inferenceLimit,async(req,res)=>{
  if(!ref(req.params.claimRef)||Object.keys(req.query).length){res.status(400).json({error:'Invalid lineage reference'});return}
  const upstream=await upstreamFetch('portal',`/api/prevention/claims/${req.params.claimRef}/lineage`,{
    headers:{cookie:req.headers.cookie??''},signal:AbortSignal.timeout(20_000)})
  res.status(upstream.status).json(await upstream.json())
})
router.get('/queue',inferenceLimit,async(req,res)=>{
  const allowed=new Set(['status','priority','q','page','limit'])
  if(Object.entries(req.query).some(([key,value])=>!allowed.has(key)||typeof value!=='string')){
    res.status(400).json({error:'Invalid queue query'});return
  }
  const query=new URLSearchParams(req.query as Record<string,string>)
  const upstream=await upstreamFetch('portal','/api/prevention/queue?'+query,{headers:{cookie:req.headers.cookie??''},signal:AbortSignal.timeout(20_000)})
  res.status(upstream.status).json(await upstream.json())
})
for(const [method,path] of [['post','/screen'],['post','/runs'],['get','/runs'],['get','/runs/:runId'],['get','/reviews/:reviewId'],['post','/reviews/:reviewId'],['post','/reviews/:reviewId/notes']] as const){
  router[method](path,method==='post'&&(path==='/screen'||path==='/runs')?batchLimit:inferenceLimit,async(req,res)=>{
    if((req.params.runId&&!id(req.params.runId))||(req.params.reviewId&&!id(req.params.reviewId))){res.status(400).json({error:'Invalid review reference'});return}
    const upstream=await upstreamFetch('portal','/api/prevention'+req.path,{method:method.toUpperCase(),
      headers:{'content-type':'application/json',cookie:req.headers.cookie??''},
      ...(method==='post'?{body:JSON.stringify(req.body)}:{}),signal:AbortSignal.timeout(20_000)})
    res.status(upstream.status).json(await upstream.json())
  })
}
router.post('/runs/:runId/claims/:claimRef/investigate',inferenceLimit,async(req,res)=>{
  if(!id(req.params.runId)||!ref(req.params.claimRef)){res.status(400).json({error:'Invalid review reference'});return}
  const upstream=await upstreamFetch('agentic','/agentic/prevention/investigate',{method:'POST',
    headers:{'content-type':'application/json',cookie:req.headers.cookie??''},
    body:JSON.stringify({run_id:Number(req.params.runId),claim_ref:req.params.claimRef}),signal:AbortSignal.timeout(22_000)})
  const data=await upstream.json()
  if(upstream.ok)data.presentation=preventionPresentation(data)
  res.status(upstream.status).json(data)
})
export default router
