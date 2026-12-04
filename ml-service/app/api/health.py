from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
import os

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get('/health/ready')
def readiness(request: Request):
    ready = bool(getattr(request.app.state, 'models_ready', False))
    return JSONResponse({'status': 'ready' if ready else 'warming', 'models_loaded': 11 if ready else 0, 'worker_pid': os.getpid()},
                        status_code=200 if ready else 503)
