import os
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .api.predict import router as predict_router
from .api.evidence import router as evidence_router
from .api.prevention import router as prevention_router

app = FastAPI(
    title="Agentic AI Fraud Detection",
    description="Major Project: study-rule chain and bounded model-evidence investigator with verified XAI",
    version="0.4.0",
)

# Only the local React dashboard and Node gateway call this service.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[value.strip() for value in os.getenv('AGENTIC_CORS_ORIGINS',
        'http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:3000,http://localhost:3000').split(',') if value.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    # Return field locations and messages only; never echo submitted values.
    return JSONResponse(status_code=422, content={"detail": [
        {"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]})


app.include_router(predict_router, prefix="/agentic", tags=["agentic"])
app.include_router(evidence_router,prefix='/agentic',tags=['major-project evidence investigator'])
app.include_router(prevention_router,prefix='/agentic',tags=['operational prevention investigator'])


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "agentic-ai-fraud-detection", "agents": 6,
            'workflows':['six-role-study-chain','major-evidence-investigator','prepayment-review-workbench'],
            'evidence_tool_call_limit':3,'prevention_source_call_limit':4}
