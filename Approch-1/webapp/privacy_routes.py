"""Authenticated, uncached privacy and account-rights endpoints."""
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StrictBool, ConfigDict
from src.auth_and_chat import require_user, SESSION_COOKIE_NAME
from src import privacy
from pathlib import Path
from fastapi.templating import Jinja2Templates

router = APIRouter(tags=['privacy'])
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent / 'templates'))


@router.get('/privacy')
def portal_notice(request: Request):
    return templates.TemplateResponse(request=request, name='privacy.html', context=privacy.notice(),
                                      headers={'Cache-Control': 'no-store'})


class ConsentChoice(BaseModel):
    model_config = ConfigDict(extra='forbid')
    granted: StrictBool
    notice_version: str = Field(min_length=1, max_length=100)


class Correction(BaseModel):
    model_config = ConfigDict(extra='forbid')
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=160)


class Erasure(BaseModel):
    model_config = ConfigDict(extra='forbid')
    password: str = Field(min_length=1, max_length=128, repr=False)


@router.get('/api/privacy/notice')
def privacy_notice():
    return JSONResponse(privacy.notice(), headers={'Cache-Control': 'no-store'})


@router.get('/api/me/consents')
def consents(request: Request):
    user = require_user(request)
    return JSONResponse({'choices': privacy.consent_status(user['id']), **privacy.notice()}, headers={'Cache-Control': 'no-store'})


@router.put('/api/me/consents/cloud')
def cloud_consent(payload: ConsentChoice, request: Request):
    user = require_user(request)
    try:
        result = privacy.change_cloud_consent(user['id'], payload.granted, payload.notice_version)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return JSONResponse({'success': True, 'choices': result}, headers={'Cache-Control': 'no-store'})


@router.get('/api/me/export')
def export(request: Request):
    user = require_user(request)
    return JSONResponse(privacy.export_account(user['id']), headers={
        'Cache-Control': 'no-store', 'Content-Disposition': 'attachment; filename="my-research-data.json"'})


@router.patch('/api/me')
def correct(payload: Correction, request: Request):
    user = require_user(request)
    try:
        privacy.correct_profile(user['id'], payload.full_name, payload.email)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return JSONResponse({'success': True}, headers={'Cache-Control': 'no-store'})


@router.delete('/api/me')
def erase(payload: Erasure, request: Request, response: Response):
    user = require_user(request)
    try:
        receipt = privacy.erase_account(user['id'], payload.password)
    except PermissionError as exc:
        raise HTTPException(403, 'Password confirmation failed') from exc
    response.delete_cookie(SESSION_COOKIE_NAME)
    response.headers['Cache-Control'] = 'no-store'
    request.state.auth_user_id = None
    return {'success': True, 'erasure_receipt': receipt}
