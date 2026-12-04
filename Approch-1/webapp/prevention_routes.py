"""Authenticated operational screening and review state. Money remains INR here."""
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, Response
from typing import Literal
from src.auth_and_chat import require_user
from src import fraud_prevention as service
from src.prevention_schemas import ScreenRequest, SaveRequest, ReviewChange, ReviewNote


def private_response(response:Response):
    response.headers['Cache-Control']='private, no-store'


router=APIRouter(prefix='/api/prevention',tags=['pre-payment review'],dependencies=[Depends(private_response)])


def call(function,*args):
    try:return function(*args)
    except service.PreventionError as exc:
        raise HTTPException(exc.status,str(exc),headers={'Cache-Control':'private, no-store'}) from exc


@router.post('/screen')
def screen(payload:ScreenRequest,request:Request):
    return call(service.screen,require_user(request)['id'],payload)


@router.post('/runs')
def save(payload:SaveRequest,request:Request):
    return call(service.save_run,require_user(request)['id'],payload)


@router.get('/runs')
def runs(request:Request):
    return call(service.list_runs,require_user(request)['id'])


@router.get('/queue')
def queue(request:Request,status:Literal['ACTIVE','ALL','OPEN','IN_REVIEW','AWAITING_DOCUMENTS','ESCALATED','RESOLVED']='ACTIVE',
          priority:Literal['ALL','P2','P3','P4']='ALL',q:str=Query(default='',max_length=64,pattern=r'^[A-Za-z0-9_.: \-]*$'),
          page:int=Query(default=1,ge=1,le=1000),limit:int=Query(default=25,ge=1,le=50)):
    return call(service.review_queue,require_user(request)['id'],status,priority,q,page,limit)


@router.get('/runs/{run_id}')
def detail(request:Request,run_id:int=Path(ge=1)):
    return call(service.get_run,require_user(request)['id'],run_id)


@router.get('/claims/{claim_ref}/lineage')
def lineage(request:Request,claim_ref:str=Path(pattern=r'^[A-Z0-9][A-Z0-9_.:-]{0,63}$')):
    return call(service.claim_lineage,require_user(request)['id'],claim_ref)


@router.get('/reviews/{review_id}')
def review(request:Request,review_id:int=Path(ge=1)):
    return call(service.review_detail,require_user(request)['id'],review_id)


@router.post('/reviews/{review_id}')
def change(payload:ReviewChange,request:Request,review_id:int=Path(ge=1)):
    return call(service.change_review,require_user(request)['id'],review_id,payload)


@router.get('/runs/{run_id}/claims/{claim_ref}/context')
def context(request:Request,run_id:int=Path(ge=1),claim_ref:str=Path(pattern=r'^[A-Z0-9][A-Z0-9_.:-]{0,63}$')):
    return call(service.agent_context,require_user(request)['id'],run_id,claim_ref)


@router.post('/reviews/{review_id}/notes')
def note(payload:ReviewNote,request:Request,review_id:int=Path(ge=1)):
    return call(service.add_review_note,require_user(request)['id'],review_id,payload)
