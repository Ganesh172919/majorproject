from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .api.predict import router as predict_router

app = FastAPI(
    title="Agentic AI Fraud Detection",
    description="Six-agent claim verification chain with XAI audit trail",
    version="0.2.0",
)

# Only the local React dashboard and Node gateway call this service.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:3000", "http://localhost:3000"],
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


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "agentic-ai-fraud-detection", "agents": 6}
