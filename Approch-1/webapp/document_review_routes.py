"""Local-only document review; declared INR comparison stays outside classifier features."""
from decimal import Decimal,InvalidOperation
import math
import re
import hashlib
import json
from typing import Literal,Optional
from fastapi import APIRouter,Depends,File,Form,HTTPException,Request,Response,UploadFile
from starlette.concurrency import run_in_threadpool
from src.auth_and_chat import require_user
from src.document_forensics import analyze_document,MAX_BYTES

def private(response:Response):response.headers['Cache-Control']='private, no-store'
router=APIRouter(prefix='/api/documents',tags=['local document review'],dependencies=[Depends(private)])


def amount_comparison(extracted,expected,currency):
    if expected is None:return {'status':'NOT_ASSESSED','reason':'No expected amount was supplied.'}
    if not re.fullmatch(r'(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?',expected):raise ValueError('Expected amount must be INR digits with at most two decimal places')
    target=Decimal(expected)
    if target>Decimal('1000000000'):raise ValueError('Expected amount exceeds the supported bound')
    if currency!='INR':return {'status':'NOT_ASSESSED','reason':'Document currency is unknown; no currency conversion or comparison was guessed.'}
    value=extracted.get('total_billed')
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
        return {'status':'NOT_ASSESSED','reason':'No finite printed total was extracted.'}
    total=Decimal(str(value))
    if total<0 or total>Decimal('1000000000') or total!=total.quantize(Decimal('.01')):
        return {'status':'NOT_ASSESSED','reason':'The extracted total is outside the supported range or precision; verify the source.'}
    return {'status':'MATCH' if total==target else 'MISMATCH','currency':'INR',
            'currency_basis':'Declared by the uploader; not independently verified',
            'expected_inr':format(target,'.2f'),'extracted_inr':format(total,'.2f'),'difference_inr':format(total-target,'.2f'),
            'reason':'Compare the source invoice and claimed portion; an amount difference does not establish fraud.'}


def line_arithmetic(extracted):
    items=extracted.get('line_items')
    if not isinstance(items,list) or not items:return {'status':'NOT_ASSESSED','reason':'No complete line items were extracted.'}
    if len(items)>1000:return {'status':'NOT_ASSESSED','reason':'Too many extracted lines for the bounded arithmetic check.'}
    mismatches=[];line_sum=Decimal('0')
    try:
        for index,item in enumerate(items):
            values=[item.get(key) for key in ('quantity','unit_charge','total')]
            if any(isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) for value in values):
                raise ValueError('Incomplete numerical line')
            quantity,unit,total=map(lambda value:Decimal(str(value)),values)
            if any(value<0 or value>Decimal('1000000000') for value in (quantity,unit,total)):
                raise ValueError('Line outside supported bounds')
            line_sum+=total;computed=quantity*unit
            if computed!=total:mismatches.append({'line':index+1,'quantity':str(quantity),'unit_charge':str(unit),
                'printed_total':str(total),'unrounded_product':format(computed,'f')})
        gross=extracted.get('total_billed')
        if isinstance(gross,bool) or not isinstance(gross,(int,float)) or not math.isfinite(gross):
            raise ValueError('Printed document total unavailable')
        total=Decimal(str(gross))
        if total<0 or total>Decimal('1000000000'):raise ValueError('Total outside supported bounds')
    except (ValueError,TypeError,InvalidOperation):
        return {'status':'NOT_ASSESSED','reason':'A line or document total is missing, nonfinite or outside supported numerical bounds; no zero was substituted.'}
    return {'status':'MATCH' if not mismatches and line_sum==total else 'MISMATCH',
        'line_count':len(items),'printed_line_sum':format(line_sum,'f'),'printed_document_total':format(total,'f'),
        'difference':format(line_sum-total,'f'),'line_mismatch_count':len(mismatches),'line_mismatches':mismatches[:50],
        'reason':'Exact unrounded decimal arithmetic on extracted lines. Verify source rounding, tax, discounts and omitted lines before drawing conclusions.'}


def review_plan(report,comparison,arithmetic):
    actions=[]
    def add(code,reason,refs,step):actions.append({'code':code,'reason':reason,'evidence_refs':refs,'next_step':step})
    if not report['text_layer']:
        add('READABLE_SOURCE','No usable local text layer was found.',['/text_layer'],
            'Request a readable itemized source copy or have a reviewer transcribe and verify it; no missing fields are guessed.')
    if comparison['status']=='MISMATCH':
        add('AMOUNT_RECONCILIATION','Declared-INR expected and extracted totals differ.',['/amount_comparison'],
            'Check the invoice, claimed portion, co-pay and any separate supporting invoices before deciding whether a correction is needed.')
    if arithmetic['status']=='MISMATCH':
        add('LINE_RECONCILIATION','Extracted lines fail exact unrounded arithmetic.',['/exact_line_arithmetic'],
            'Reconcile quantities, unit charges, printed totals, rounding, taxes, discounts and omitted lines against the source.')
    if report['duplicates']:
        add('RESUBMISSION_CHECK','The account has a matching saved fingerprint.',['/duplicates'],
            'Compare the earlier reference and invoice; establish whether this is a legitimate resubmission, amendment or split reimbursement.')
    for index,signal in enumerate(report['signals']):
        if signal['signal']=='Duplicate document':continue
        add('FORENSIC_SOURCE_'+str(index),'Local metadata or content signal: '+signal['signal'],['/signals/'+str(index)],
            'Confirm the source with its issuer. Metadata and content anomalies alone do not establish fraud or tampering.')
    if not actions:
        add('STANDARD_VERIFICATION','No escalation signal from the implemented document checks.',['/checks'],
            'Verify original services, supporting records and policy context; available checks do not certify authenticity.')
    route='MANUAL_READING_REQUIRED' if not report['text_layer'] else 'DOCUMENT_VERIFICATION' if actions[0]['code']!='STANDARD_VERIFICATION' else 'STANDARD_DOCUMENT_REVIEW'
    return {'route':route,'requires_human_review':True,'engine':'local evidence rules; no LLM call','actions':actions,
            'automatic_payment_or_denial':False}


@router.post('/inspect')
async def inspect(request:Request,file:UploadFile=File(...),claim_reference:Optional[str]=Form(default=None,max_length=60),
                  remember_fingerprint:bool=Form(default=False),document_currency:Literal['unknown','INR']=Form(default='unknown'),
                  expected_amount_inr:Optional[str]=Form(default=None)):
    user=require_user(request)
    reference=(claim_reference or '').strip().upper() or None
    if reference and not re.fullmatch(r'[A-Z0-9][A-Z0-9_.:-]{0,59}',reference):
        raise HTTPException(422,'Use an opaque document reference',headers={'Cache-Control':'private, no-store'})
    try:
        # Validate amounts before parsing or remembering a document.
        amount_comparison({},expected_amount_inr,document_currency)
        content=await file.read(MAX_BYTES+1)
        if len(content)>MAX_BYTES:raise HTTPException(413,'Document must be at most 10 MB')
        report=await run_in_threadpool(analyze_document,content,None,user_id=user['id'],allow_cloud_vlm=False,
            remember_fingerprint=remember_fingerprint,claim_reference=reference)
        comparison=amount_comparison(report['extracted'],expected_amount_inr,document_currency)
    except ValueError as exc:
        raise HTTPException(400,str(exc),headers={'Cache-Control':'private, no-store'}) from exc
    except RuntimeError as exc:
        raise HTTPException(503,'Document parser unavailable; no document verdict produced',headers={'Cache-Control':'private, no-store'}) from exc
    finally:await file.close()
    output={'schema_version':'document-review-v1','success':True,**report,'amount_comparison':comparison,
            'exact_line_arithmetic':line_arithmetic(report['extracted']),'requires_human_review':True,
            'request_context':{'claim_reference':reference,'remember_fingerprint':remember_fingerprint,
                               'document_currency':document_currency,'expected_amount_inr':expected_amount_inr},
            'document_currency':document_currency,'cloud_calls':0,'model_score':None,
            'retention':'Optional account fingerprint metadata only; upload bytes are discarded after analysis.',
            'limits':['A matching fingerprint may be a legitimate resubmission.',
                      'Metadata and consistency signals do not prove tampering or fraud.',
                      'Image-only documents remain unassessed when no local text layer is available.']}
    output['review_plan']=review_plan(report,comparison,output['exact_line_arithmetic'])
    for check in output['checks']:
        if check.get('check')=='Line items add up':check['tolerance']='Legacy check permits 1% or 0.05 in total and 0.02 per line; inspect the separate exact decimal check.'
    canonical=json.dumps(output,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
    output['proof']={'algorithm':'SHA-256','canonical_payload':canonical,'sha256':hashlib.sha256(canonical.encode()).hexdigest()}
    return output
