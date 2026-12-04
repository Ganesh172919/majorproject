/** Public enforcement facts are not a patient-level model feature vector. */
export const publicCase={id:'DOJ-EDLA-GENETIC-2025',title:'Public genetic-testing billing case',
  source:'https://www.justice.gov/usao-edla/pr/physician-convicted-conspiracy-defraud-medicare',
  publisher:'U.S. Department of Justice, Eastern District of Louisiana',publicationDate:'2025-11-20',reviewedDate:'2026-12-05',
  sourceHtmlSha256:'090ed5b227f78b2d994325fe3dd213a08ea12cd9e42fa2d8bd3d1f86a130f258',
  scope:'United States Medicare scheme; no individual claim record supplied',
  facts:[
    {fact:'The release reports a guilty plea concerning unnecessary genetic testing and kickbacks.',reason:'A case outcome is not an inference feature or patient-level fraud label.'},
    {fact:'The reported billing exceeds USD 24 million across the scheme.',reason:'An aggregate in USD is not a single claim amount in INR; no conversion is justified.'},
    {fact:'The reported age of 62 belongs to the physician.',reason:'Provider age cannot populate PatientAge.'},
    {fact:'The release is dated 20 November 2025.',reason:'Publication date is not ClaimDate.'},
  ],
  missing:['Individual billed amount and source currency mapping','Actual service/claim date','Patient age and gender',
    'Patient income, marital and employment status','Supported provider specialty, claim type and submission method','Evidence for any historical cluster assignment'],
  actions:[
    'Compare each order with the treating clinician, documented need and encounter evidence.',
    'Reconcile ordering, performing and billing providers and verify service delivery independently.',
    'Inspect repeated diagnosis templates and financial relationships using original records.',
    'Seek itemized bills, beneficiary confirmation and an authorized reviewer before any claim action.',
  ]} as const

export const caseMethods=[
  {label:'Classical and hybrid classifiers (6 checkpoints)',path:'/api/ml/compare'},
  {label:'Deep learning (5 checkpoints, including anomaly model)',path:'/api/dl/compare'},
  {label:'Standalone agentic study rules',path:'/agentic/predict'},
  {label:'Agent K model investigation',path:'/api/agentic/investigate'},
  {label:'Evidence-verified investigator / intake XAI',path:'/api/agentic/evidence'},
  {label:'Decision policy and optional free decision models',path:'/api/decision/custom'},
] as const
export function isMissingEvidenceResponse(status:number,data:any):boolean{
  return status===422&&Array.isArray(data?.detail)&&data.detail.some((row:any)=>row?.type==='missing'&&Array.isArray(row.loc)&&row.loc[0]==='body')
}
