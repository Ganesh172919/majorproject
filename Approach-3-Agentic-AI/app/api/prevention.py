"""Fixed loopback source tools; cookies forwarded only to the configured portal."""
import json
from urllib.error import HTTPError,URLError
from urllib.request import Request as ToolRequest,build_opener,ProxyHandler
from fastapi import APIRouter,Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel,ConfigDict,Field,StrictInt
from .evidence import NoRedirect,portal_origins,Intake
from ..services.evidence_agent import EvidenceError,AuthenticationRequired
from ..services.prevention_agent import PreventionInvestigator

router=APIRouter()


class InvestigationRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    run_id:StrictInt=Field(ge=1,le=9_999_999_999)
    claim_ref:str=Field(pattern=r'^[A-Z0-9][A-Z0-9_.:-]{0,63}$')


class MissingContext(EvidenceError):pass
class ReplacedContext(EvidenceError):pass


def portal_request(cookie,path,timeout,body=None):
    origin=portal_origins()[0]
    req=ToolRequest(origin+path,data=None if body is None else json.dumps(body,allow_nan=False).encode(),
                    headers={'Accept':'application/json','Content-Type':'application/json','Cookie':cookie})
    try:
        with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=timeout) as response:
            value=response.read(2*1024*1024+1)
            if len(value)>2*1024*1024:raise EvidenceError('Review evidence exceeds its size budget')
            return json.loads(value)
    except HTTPError as exc:
        if exc.code==401:raise AuthenticationRequired('Sign in again') from exc
        if exc.code==404:raise MissingContext('Review evidence not found') from exc
        if exc.code==409:raise ReplacedContext('Claim amendment state changed') from exc
        raise EvidenceError('Required review evidence is unavailable') from exc
    except (URLError,OSError,ValueError) as exc:
        raise EvidenceError('Required review evidence is unavailable') from exc


@router.post('/prevention/investigate')
def investigate(payload:InvestigationRequest,request:Request):
    cookie=request.headers.get('cookie','');headers={'Cache-Control':'private, no-store'}
    if not cookie:return JSONResponse(status_code=401,content={'error':'Sign in to investigate','score':None},headers=headers)
    def context(run_id,claim_ref,timeout):
        return portal_request(cookie,f'/api/prevention/runs/{run_id}/claims/{claim_ref}/context',timeout)
    def model(claim,timeout):
        # Explicit schema validation again rejects identifiers and outcome fields.
        value=Intake.model_validate(claim).model_dump()
        return portal_request(cookie,'/api/intel/assess',timeout,{'claim':value,'explanation_mode':'local'})
    try:
        return JSONResponse(content=PreventionInvestigator(context,model).run(payload.run_id,payload.claim_ref),headers=headers)
    except AuthenticationRequired:
        return JSONResponse(status_code=401,content={'error':'Sign in again','score':None},headers=headers)
    except MissingContext:
        return JSONResponse(status_code=404,content={'error':'Review evidence not found','score':None},headers=headers)
    except ReplacedContext:
        return JSONResponse(status_code=409,content={'status':'superseded','error':'This saved claim was replaced. Open Claim Lineage and use its current version.','score':None},headers=headers)
    except (EvidenceError,ValueError,KeyError,TypeError):
        return JSONResponse(status_code=503,content={'status':'unavailable','error':'Required evidence failed verification; no recommendation was produced.','score':None},headers=headers)
