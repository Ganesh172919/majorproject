/** Exact lineage binding and paise deltas; content consistency is not source identity. */
export type LineageCase={id:number;run_id:number;claim_ref:string;status:string;version:number;resolution:string|null}
export type LineageNode={claim_ref:string;replaces_claim_ref:string|null;current:boolean;amount_inr:string;amount_change_inr:string|null;
  changed_fields:string[];service_start:string;service_end:string;latest_case:LineageCase|null}
export type ClaimLineage={schema_version:'claim-lineage-v1';requested_claim_ref:string;root_claim_ref:string;current_claim_ref:string;
  requested_is_current:boolean;nodes:LineageNode[];snapshot_utc:string;model_calls:0;requires_human_review:true;scope:string;content_sha256:string}
const reference=/^[A-Z0-9][A-Z0-9_.:-]{0,63}$/
export function lineageReference(value:string):string{
  const result=value.trim().toUpperCase()
  if(!reference.test(result))throw new Error('Use an opaque claim reference of at most 64 letters, digits or . _ : - characters')
  return result
}
function stable(value:any):string{
  if(value===null||typeof value!=='object')return JSON.stringify(value)
  return Array.isArray(value)?'['+value.map(stable).join(',')+']':'{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+stable(value[key])).join(',')+'}'
}
function paise(value:string):bigint{
  if(typeof value!=='string'||!/^\-?(?:0|[1-9][0-9]{0,9})\.[0-9]{2}$/.test(value))throw new Error('Invalid exact amount')
  const negative=value.startsWith('-'),digits=negative?value.slice(1):value
  const [rupees,cents]=digits.split('.');const amount=BigInt(rupees)*100n+BigInt(cents)
  return negative?-amount:amount
}
export async function verifyLineage(value:unknown,requested:string):Promise<boolean>{
  try{
    const data=value as ClaimLineage
    if(data?.schema_version!=='claim-lineage-v1'||data.requested_claim_ref!==lineageReference(requested)
      ||data.requires_human_review!==true||data.model_calls!==0||!Array.isArray(data.nodes)||data.nodes.length<1||data.nodes.length>1000)return false
    const refs=new Set<string>()
    for(let i=0;i<data.nodes.length;i++){
      const row=data.nodes[i],prior=data.nodes[i-1]
      if(!reference.test(row.claim_ref)||refs.has(row.claim_ref)||row.replaces_claim_ref!==(prior?.claim_ref??null)
        ||row.current!==(i===data.nodes.length-1)||!Array.isArray(row.changed_fields)||row.changed_fields.some(k=>typeof k!=='string'))return false
      refs.add(row.claim_ref)
      const amount=paise(row.amount_inr);if(amount<0n||amount>100000000000n)return false
      if(prior?paise(row.amount_change_inr!)!==amount-paise(prior.amount_inr):row.amount_change_inr!==null)return false
      if(row.latest_case&&(!Number.isSafeInteger(row.latest_case.id)||row.latest_case.id<1||!Number.isSafeInteger(row.latest_case.run_id)
        ||row.latest_case.run_id<1||row.latest_case.claim_ref!==row.claim_ref))return false
    }
    if(!refs.has(data.requested_claim_ref)||data.root_claim_ref!==data.nodes[0].claim_ref
      ||data.current_claim_ref!==data.nodes[data.nodes.length-1].claim_ref||data.requested_is_current!==(data.requested_claim_ref===data.current_claim_ref))return false
    const {content_sha256,...payload}=data
    if(typeof content_sha256!=='string'||!/^[a-f0-9]{64}$/.test(content_sha256))return false
    const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(stable(payload)))
    return [...new Uint8Array(hash)].map(n=>n.toString(16).padStart(2,'0')).join('')===content_sha256
  }catch{return false}
}
