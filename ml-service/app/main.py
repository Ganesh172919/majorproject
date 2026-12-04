import logging
import time
import uuid
import os
import re
from contextlib import asynccontextmanager

import torch
from starlette.concurrency import run_in_threadpool

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.health import router as health_router
from app.api.predictions import router as predictions_router

logger = logging.getLogger("ml-service")


def warm_models():
    from app.services.classical_service import _load_preprocessor, _load_model, SUPPORTED_MODELS
    from app.services.dl_service import _load_model as load_dl, _load_feature_names, CHECKPOINT_MAP
    threads = int(os.getenv('TORCH_NUM_THREADS', '1'))
    if not 1 <= threads <= 64:
        raise ValueError('TORCH_NUM_THREADS must be between 1 and 64')
    torch.set_num_threads(threads)
    _load_preprocessor()
    _load_feature_names()
    for model in sorted(SUPPORTED_MODELS):
        _load_model(model)
    for model in CHECKPOINT_MAP:
        load_dl(model)


@asynccontextmanager
async def lifespan(application):
    application.state.models_ready = False
    try:
        await run_in_threadpool(warm_models)
        application.state.models_ready = True
    except Exception:
        logger.exception('Model warm-up failed')
    yield
    application.state.models_ready = False


app = FastAPI(title="Health Fraud ML Service", version="0.2.0", lifespan=lifespan)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    incoming = request.headers.get('x-request-id', '')
    request_id = incoming if re.fullmatch(r'[A-Za-z0-9-]{1,64}', incoming) else str(uuid.uuid4())
    started_at = time.perf_counter()
    response = await call_next(request)
    response.headers["x-request-id"] = request_id
    logger.info(
        "http.request.completed request_id=%s method=%s path=%s status=%s duration_ms=%d",
        request_id,
        request.method,
        getattr(request.scope.get('route'), 'path', '[unmatched]'),
        response.status_code,
        round((time.perf_counter() - started_at) * 1000),
    )
    return response


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Reject invalid inputs without echoing patient data or non-finite values.

    Pydantic's raw errors include the rejected input. Apart from exposing intake
    data, NaN/Infinity in that field cannot be encoded as standards-compliant
    JSON and would turn an intended 422 rejection into a server error.
    """
    errors = [{"type": item["type"], "loc": list(item["loc"]), "msg": item["msg"]}
              for item in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})


app.include_router(health_router)
app.include_router(predictions_router)
