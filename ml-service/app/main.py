import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.health import router as health_router
from app.api.predictions import router as predictions_router

app = FastAPI(title="Health Fraud ML Service", version="0.1.0")
logger = logging.getLogger("ml-service")


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
    started_at = time.perf_counter()
    response = await call_next(request)
    response.headers["x-request-id"] = request_id
    logger.info(
        "http.request.completed request_id=%s method=%s path=%s status=%s duration_ms=%d",
        request_id,
        request.method,
        request.url.path,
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
