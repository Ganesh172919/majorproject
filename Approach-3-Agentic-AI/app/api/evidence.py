"""Read-only authenticated-source tools for the major-project investigator."""
from datetime import date
import json
import os
from itertools import count
from urllib.error import HTTPError,URLError
from urllib.parse import urlsplit
from urllib.request import Request as ToolRequest,build_opener,HTTPRedirectHandler,ProxyHandler

from fastapi import APIRouter,Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel,ConfigDict,Field,field_validator
from typing import Literal
from ..services.evidence_agent import EvidenceError,EvidenceInvestigator,AuthenticationRequired,canonical,digest

router=APIRouter()
_portal_calls=count()


class Intake(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True,allow_inf_nan=False)
    ClaimAmount:float=Field(ge=0,le=1e9)
    PatientIncome:float=Field(ge=0,le=1e9)
    PatientAge:int=Field(ge=0,le=120)
    PatientGender:Literal['F','M']
    PatientMaritalStatus:Literal['Divorced','Married','Single','Widowed']
    PatientEmploymentStatus:Literal['Employed','Retired','Student','Unemployed']
    ProviderSpecialty:Literal['Cardiology','General Practice','Neurology','Orthopedics','Pediatrics']
    ClaimType:Literal['Emergency','Inpatient','Outpatient','Routine']
    ClaimSubmissionMethod:Literal['Online','Paper','Phone']
    ClaimDate:str

    @field_validator('ClaimDate')
    @classmethod
    def validate_date(cls,value):
        parsed=date.fromisoformat(value)
        if not 1900<=parsed.year<=2100 or parsed.isoformat()!=value:raise ValueError('Use a valid YYYY-MM-DD date from 1900 to 2100')
        return value


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*_args,**_kwargs):return None


def portal_origins():
    values=(os.getenv('UNIFIED_WEBAPP_URLS') or os.getenv('UNIFIED_WEBAPP_URL') or 'http://127.0.0.1:8001').split(',')
    origins=[value.strip().rstrip('/') for value in values if value.strip()]
    for origin in origins:
        parsed=urlsplit(origin)
        if parsed.scheme!='http' or parsed.hostname not in ('127.0.0.1','localhost','::1') or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
            raise EvidenceError('Evidence tools require configured loopback HTTP origins')
    if not origins:raise EvidenceError('No evidence source is configured')
    return origins


@router.post('/evidence/investigate')
def investigate(payload:Intake,request:Request):
    cookie=request.headers.get('cookie','')
    if not cookie:return JSONResponse(status_code=401,content={'error':'Sign in to investigate','score':None})
    def tool(claim,timeout):
        origins=portal_origins();origin=origins[next(_portal_calls)%len(origins)]
        body=json.dumps({'claim':claim,'explanation_mode':'local'},allow_nan=False).encode()
        req=ToolRequest(origin+'/api/intel/assess',data=body,method='POST',
            headers={'Content-Type':'application/json','Cookie':cookie,'Accept':'application/json'})
        opener=build_opener(ProxyHandler({}),NoRedirect())
        try:
            with opener.open(req,timeout=timeout) as response:
                data=response.read(2*1024*1024+1)
                if len(data)>2*1024*1024:raise EvidenceError('Evidence response exceeds its size budget')
                return json.loads(data)
        except HTTPError as exc:
            if exc.code==401:raise AuthenticationRequired('Evidence source requires sign-in') from exc
            raise EvidenceError('Local model evidence is unavailable') from exc
        except (URLError,OSError,ValueError) as exc:
            raise EvidenceError('Local model evidence is unavailable') from exc
    try:
        result=EvidenceInvestigator(tool).run(payload.model_dump())
        result['request_binding']={'canonical_claim':canonical(payload.model_dump()),
                                   'claim_sha256':digest(payload.model_dump())}
        return JSONResponse(content=result,headers={'Cache-Control':'private, no-store'})
    except AuthenticationRequired:
        return JSONResponse(status_code=401,content={'error':'Sign in to investigate','score':None},headers={'Cache-Control':'private, no-store'})
    except EvidenceError:
        return JSONResponse(status_code=503,content={'status':'unavailable','score':None,
            'requires_human_review':True,'error':'Required evidence could not be verified; no recommendation was produced.'},
            headers={'Cache-Control':'private, no-store'})
