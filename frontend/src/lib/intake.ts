/** Operational INR evidence; reference keys never become classifier features. */
export type IntakeLine={service_code:string;quantity:string;unit_price_inr:string;discount_inr:string;tax_inr:string}
export type IntakeDraft={claim_ref:string;member_ref:string;provider_ref:string;invoice_ref:string;service_code:string;
  service_start:string;service_end:string;claim_type:string;amount_inr:string;invoice_total_inr:string;coverage_start:string;coverage_end:string;
  replaces_claim_ref:string;declared_inr:boolean;lines:IntakeLine[];model_enabled:boolean;age:string;gender:string;annual_income_inr:string;
  marital_status:string;employment_status:string;provider_specialty:string;submission_method:string}
export function emptyIntake():IntakeDraft{return {claim_ref:'',member_ref:'',provider_ref:'',invoice_ref:'',service_code:'',
  service_start:'',service_end:'',claim_type:'',amount_inr:'',invoice_total_inr:'',coverage_start:'',coverage_end:'',replaces_claim_ref:'',
  declared_inr:false,lines:[],model_enabled:false,age:'',gender:'',annual_income_inr:'',marital_status:'',employment_status:'',provider_specialty:'',submission_method:''}}
function reference(value:string,label:string):string{
  if(typeof value!=='string'||!value.trim())throw Error(label+' is required')
  const ref=value.trim().toUpperCase();if(!/^[A-Z0-9][A-Z0-9_.:-]{0,63}$/.test(ref))throw Error(label+' must be an opaque reference of at most 64 characters')
  return ref
}
function paise(value:string,label:string):bigint{
  if(typeof value!=='string'||!/^\d{1,10}(?:\.\d{1,2})?$/.test(value.trim()))throw Error(label+' needs ungrouped INR digits with at most two decimals')
  const [whole,fraction='']=value.trim().split('.'),amount=BigInt(whole)*100n+BigInt(fraction.padEnd(2,'0'))
  if(amount>100000000000n)throw Error(label+' exceeds INR 1,000,000,000')
  return amount
}
function money(amount:bigint):string{return (amount/100n).toString()+'.'+(amount%100n).toString().padStart(2,'0')}
function date(value:string,label:string):string{
  if(!/^\d{4}-\d{2}-\d{2}$/.test(value))throw Error(label+' needs an exact YYYY-MM-DD date')
  const parsed=new Date(value+'T00:00:00Z'),year=Number(value.slice(0,4))
  if(!Number.isFinite(parsed.getTime())||parsed.toISOString().slice(0,10)!==value||year<1900||year>2100)throw Error(label+' is not a supported calendar date')
  return value
}
function choice(value:string,values:string[],label:string):string{if(!values.includes(value))throw Error('Select '+label);return value}
export function buildIntake(draft:IntakeDraft){
  if(draft.declared_inr!==true)throw Error('Confirm that the source amounts are in INR; no currency conversion is guessed')
  const start=date(draft.service_start,'Service start'),end=date(draft.service_end,'Service end')
  if(end<start)throw Error('Service end cannot precede service start')
  const coverageStart=draft.coverage_start?date(draft.coverage_start,'Coverage start'):null
  const coverageEnd=draft.coverage_end?date(draft.coverage_end,'Coverage end'):null
  if(!!coverageStart!==!!coverageEnd||(coverageStart&&coverageEnd&&coverageEnd<coverageStart))throw Error('Supply both coverage dates in chronological order, or leave both blank')
  if(!Array.isArray(draft.lines)||draft.lines.length>50)throw Error('Supply at most 50 claimed lines')
  const claimed_items=draft.lines.map((line,index)=>{
    const label='Line '+(index+1)
    if(!/^[1-9]\d{0,4}$/.test(line.quantity)||Number(line.quantity)>10000)throw Error(label+' quantity must be an integer from 1 to 10,000')
    const unit=paise(line.unit_price_inr,label+' unit price'),discount=paise(line.discount_inr.trim()||'0',label+' discount'),tax=paise(line.tax_inr.trim()||'0',label+' tax')
    if(discount>unit*BigInt(line.quantity))throw Error(label+' discount exceeds the line gross')
    return {service_code:reference(line.service_code,label+' service code'),quantity:Number(line.quantity),unit_price_inr:money(unit),discount_inr:money(discount),tax_inr:money(tax)}
  })
  let model_context=null
  if(draft.model_enabled){
    if(!/^\d{1,3}$/.test(draft.age)||Number(draft.age)>120)throw Error('Model context needs an explicit age from 0 to 120')
    model_context={age:Number(draft.age),gender:choice(draft.gender,['F','M'],'gender'),annual_income_inr:money(paise(draft.annual_income_inr,'Annual income')),
      marital_status:choice(draft.marital_status,['Divorced','Married','Single','Widowed'],'marital status'),
      employment_status:choice(draft.employment_status,['Employed','Retired','Student','Unemployed'],'employment status'),
      provider_specialty:choice(draft.provider_specialty,['Cardiology','General Practice','Neurology','Orthopedics','Pediatrics'],'provider specialty'),
      submission_method:choice(draft.submission_method,['Online','Paper','Phone'],'submission method')}
  }
  return {claim_ref:reference(draft.claim_ref,'Claim reference'),member_ref:reference(draft.member_ref,'Member reference'),provider_ref:reference(draft.provider_ref,'Provider reference'),
    invoice_ref:draft.invoice_ref.trim()?reference(draft.invoice_ref,'Invoice reference'):null,service_code:draft.service_code.trim()?reference(draft.service_code,'Service code'):null,
    service_start:start,service_end:end,claim_type:choice(draft.claim_type,['Emergency','Inpatient','Outpatient','Routine'],'claim type'),
    amount_inr:money(paise(draft.amount_inr,'Claim amount')),invoice_total_inr:draft.invoice_total_inr.trim()?money(paise(draft.invoice_total_inr,'Invoice total')):null,
    coverage_start:coverageStart,coverage_end:coverageEnd,claimed_items,
    replaces_claim_ref:draft.replaces_claim_ref.trim()?reference(draft.replaces_claim_ref,'Replaced claim reference'):null,model_context}
}
export function intakeLineTotal(claim:ReturnType<typeof buildIntake>):string|null{
  if(!claim.claimed_items.length)return null
  return money(claim.claimed_items.reduce((sum,line)=>sum+BigInt(line.quantity)*paise(line.unit_price_inr,'Unit price')-paise(line.discount_inr,'Discount')+paise(line.tax_inr,'Tax'),0n))
}
function stable(value:any):string{return value===null||typeof value!=='object'?JSON.stringify(value):Array.isArray(value)?'['+value.map(stable).join(',')+']':'{'+Object.keys(value).sort().map(k=>JSON.stringify(k)+':'+stable(value[k])).join(',')+'}'}
export function verifyIntakeReceipt(value:any,claim:ReturnType<typeof buildIntake>):boolean{
  const result=value?.report?.records?.[0]
  return Number.isSafeInteger(value?.id)&&value.id>0&&value.id<=9999999999&&Array.isArray(value.records)&&value.records.length===1
    &&stable(value.records[0])===stable(claim)&&value.report?.method_version==='prepayment-review-v1'&&Array.isArray(value.report.records)&&value.report.records.length===1
    &&result?.claim_ref===claim.claim_ref&&result.amount_inr===claim.amount_inr&&result.requires_human_review===true
}
export function fictionalIntake():IntakeDraft{return {...emptyIntake(),claim_ref:'INTAKE-DEMO-A',member_ref:'INTAKE-MEM',provider_ref:'INTAKE-HOSP',
  service_start:'2024-03-15',service_end:'2024-03-15',claim_type:'Inpatient',amount_inr:'830000.00',invoice_total_inr:'800000.00',
  coverage_start:'2024-01-01',coverage_end:'2024-03-01',declared_inr:true,
  lines:[{service_code:'SURG-A',quantity:'2',unit_price_inr:'400000.00',discount_inr:'0.00',tax_inr:'0.00'}],model_enabled:true,
  age:'45',gender:'F',annual_income_inr:'830000.00',marital_status:'Married',employment_status:'Employed',provider_specialty:'Orthopedics',submission_method:'Online'}}
