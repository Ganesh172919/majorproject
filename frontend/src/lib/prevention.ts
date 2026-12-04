/** Strict upload parsing. INR decimal strings are preserved until the server's Decimal checks. */
import { verifyEvidenceProof } from './evidence'

const required=['claim_ref','member_ref','provider_ref','service_start','claim_type','amount_inr']
const allowed=new Set([...required,'service_end','invoice_ref','service_code','invoice_total_inr','coverage_start','coverage_end','replaces_claim_ref','quantity','unit_price_inr'])

function csvRows(source:string):string[][] {
  const rows:string[][]=[];let row:string[]=[],value='',quoted=false,closed=false
  for(let i=0;i<source.length;i++){
    const char=source[i]
    if(quoted){if(char==='"'){if(source[i+1]==='"'){value+='"';i++}else{quoted=false;closed=true}}else value+=char;continue}
    if(char==='"'){if(value||closed)throw Error('A CSV quote must begin a field');quoted=true;continue}
    if(char===','||char==='\n'||char==='\r'){
      row.push(value);value='';closed=false
      if(char!==','){if(row.some(cell=>cell.trim()))rows.push(row);row=[];if(char==='\r'&&source[i+1]==='\n')i++}
      continue
    }
    if(closed&&char.trim())throw Error('Unexpected characters after a quoted CSV field')
    if(!closed)value+=char
  }
  if(quoted)throw Error('CSV contains an unclosed quoted field')
  row.push(value);if(row.some(cell=>cell.trim()))rows.push(row)
  return rows
}

export function parsePreventionImport(source:string):any[] {
  if(new TextEncoder().encode(source).length>512_000)throw Error('Upload at most 500 KB')
  const input=source.trim().replace(/^\uFEFF/,'')
  if(!input)throw Error('Choose a CSV/JSON file or load the fabricated workflow example')
  let records:any[]
  if(input.startsWith('[')||input.startsWith('{')){
    let value:any;try{value=JSON.parse(input)}catch{throw Error('The JSON could not be parsed')}
    records=Array.isArray(value)?value:value.records
  }else{
    const rows=csvRows(input);const headers=rows.shift()?.map(value=>value.trim())??[]
    if(new Set(headers).size!==headers.length)throw Error('CSV column names must be unique')
    if(required.some(key=>!headers.includes(key)))throw Error('CSV requires: '+required.join(', '))
    const unknown=headers.filter(key=>!allowed.has(key));if(unknown.length)throw Error('Unsupported CSV columns: '+unknown.join(', '))
    records=rows.map((values,index)=>{
      if(values.length!==headers.length)throw Error(`CSV row ${index+2} has the wrong number of fields`)
      const row:Record<string,any>=Object.fromEntries(headers.map((key,i)=>[key,values[i].trim()]).filter(([,value])=>value!==''))
      if(!row.service_end){if(row.claim_type==='Inpatient')throw Error(`CSV row ${index+2}: inpatient service_end is required`);row.service_end=row.service_start}
      for(const key of ['amount_inr','invoice_total_inr','unit_price_inr'])if(row[key]&&!/^\d+(\.\d{1,2})?$/.test(row[key]))throw Error(`CSV row ${index+2}: ${key} needs INR digits with at most two decimals, without grouping commas`)
      if(row.quantity||row.unit_price_inr){
        if(!/^[1-9]\d{0,4}$/.test(row.quantity??'')||!row.unit_price_inr||!row.service_code)throw Error(`CSV row ${index+2}: line evidence requires quantity, unit_price_inr and service_code`)
        row.claimed_items=[{service_code:row.service_code,quantity:Number(row.quantity),unit_price_inr:row.unit_price_inr}]
      }
      delete row.quantity;delete row.unit_price_inr
      return row
    })
  }
  if(!Array.isArray(records)||records.length<1||records.length>100||records.some(row=>!row||typeof row!=='object'||Array.isArray(row)))throw Error('Supply between 1 and 100 claim records')
  const refs=records.map(row=>typeof row.claim_ref==='string'?row.claim_ref.toUpperCase():'')
  if(refs.some(ref=>!ref)||new Set(refs).size!==refs.length)throw Error('Each claim needs a unique claim_ref')
  return records
}

function stable(value:any):string {
  if(value===null||typeof value!=='object')return JSON.stringify(value)
  return Array.isArray(value)?'['+value.map(stable).join(',')+']':'{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+stable(value[key])).join(',')+'}'
}

export async function verifyPreventionProof(value:any,runId:number,claimRef:string):Promise<boolean> {
  if(value?.schema_version!=='prevention-agent-v1'||!['verified','partial','operational_only'].includes(value.status)
    ||value.recommendation?.requires_human_review!==true||value.context?.run_id!==runId||value.context?.claim_ref!==claimRef
    ||value.proof?.algorithm!=='SHA-256'||typeof value.proof.canonical_payload!=='string'
    ||value.presentation?.amount_currency!=='INR'||value.presentation.inr_per_model_unit!==value.context.inr_per_model_unit)return false
  try{
    const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(value.proof.canonical_payload))
    if([...new Uint8Array(hash)].map(n=>n.toString(16).padStart(2,'0')).join('')!==value.proof.sha256)return false
    const {proof:_proof,presentation:_presentation,...payload}=value
    if(stable(JSON.parse(value.proof.canonical_payload))!==stable(payload))return false
    return !value.model_investigation||await verifyEvidenceProof(value.model_investigation)
  }catch{return false}
}

export const preventionCsvTemplate='claim_ref,member_ref,provider_ref,invoice_ref,service_code,service_start,service_end,claim_type,amount_inr,invoice_total_inr,coverage_start,coverage_end,quantity,unit_price_inr\n'

/** Hand-authored fictional scenarios, never a fraud-accuracy dataset. */
export function preventionDemo():any[] {
  const row=(claim_ref:string,member_ref:string,provider_ref:string,amount_inr:string,extras:any={})=>({claim_ref,member_ref,provider_ref,amount_inr,
    service_start:'2024-03-15',service_end:'2024-03-15',claim_type:'Outpatient',...extras})
  return [
    row('EX-001','MEM-001','HOSP-001','1000.00',{invoice_ref:'INV-100',service_code:'LAB-A'}),
    row('EX-002','MEM-001','HOSP-001','1000.00',{invoice_ref:'INV-100',service_code:'LAB-A'}),
    row('EX-003','MEM-002','HOSP-002','30000.00',{claim_type:'Inpatient',service_start:'2024-03-10',service_end:'2024-03-14'}),
    row('EX-004','MEM-002','HOSP-003','25000.00',{claim_type:'Inpatient',service_start:'2024-03-13',service_end:'2024-03-17'}),
    row('EX-005','MEM-003','HOSP-004','830000.00',{claim_type:'Inpatient',invoice_total_inr:'800000.00',
      coverage_start:'2024-01-01',coverage_end:'2024-03-01',claimed_items:[{service_code:'SURG-A',quantity:2,unit_price_inr:'400000.00'}],
      model_context:{age:45,gender:'F',annual_income_inr:'830000.00',marital_status:'Married',employment_status:'Employed',provider_specialty:'Orthopedics',submission_method:'Online'}}),
    ...['900.00','1000.00','1100.00','1050.00','950.00','1000.00'].map((amount,index)=>row(`PEER-${index+1}`,`PEERM-${index+1}`,`PEERP-${index%2+1}`,amount,{service_code:'SCAN-A',service_start:`2024-02-0${index+1}`,service_end:`2024-02-0${index+1}`})),
    row('EX-PRICE','MEM-004','HOSP-005','5000.00',{service_code:'SCAN-A'}),
  ]
}
