export async function fileDigest(file:Blob):Promise<string>{
  const bytes=await crypto.subtle.digest('SHA-256',await file.arrayBuffer())
  return [...new Uint8Array(bytes)].map(value=>value.toString(16).padStart(2,'0')).join('')
}
function stable(value:any):string{
  if(value===null||typeof value!=='object')return JSON.stringify(value)
  if(Array.isArray(value))return '['+value.map(stable).join(',')+']'
  return '{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+stable(value[key])).join(',')+'}'
}
export async function verifyDocumentReport(data:any,sha:string,context:Record<string,unknown>):Promise<boolean>{
  try{
    if(data?.schema_version!=='document-review-v1'||data?.proof?.algorithm!=='SHA-256'||data.sha256!==sha
      ||data.requires_human_review!==true||data.model_score!==null||data.cloud_calls!==0)return false
    const canonical=data.proof.canonical_payload
    if(typeof canonical!=='string'||canonical.length>4*1024*1024)return false
    if(await fileDigest(new Blob([canonical]))!==data.proof.sha256)return false
    const {proof:_,...payload}=data
    return stable(JSON.parse(canonical))===stable(payload)&&stable(data.request_context)===stable(context)
  }catch{return false}
}
