# ML Inference Application Architecture (`ml-service/app/`)

## 1. Directory Overview & Microservice Routing

The `ml-service/app/` package contains the core application code for the Python FastAPI ML Inference Microservice.

```mermaid
flowchart TD
    Main["main.py (FastAPI Instance)"]
    API["api/ (predictions.py & health.py)"]
    Schemas["schemas/ (claims.py Pydantic Models)"]
    Services["services/ (classical_service.py & dl_service.py)"]

    Main --> API
    API --> Schemas
    API --> Services
```

---

## 2. Subpackages Reference

| Subpackage | Documentation Link | Role & Primary Contents |
|---|---|---|
| **`api/`** | [**`api/README.md`**](api/README.md) | FastAPI endpoint routers: `predictions.py` (`POST /predict/ml`, `POST /predict/dl`, `POST /predict`) and `health.py` (`GET /health`). |
| **`schemas/`** | [**`schemas/README.md`**](schemas/README.md) | Pydantic v2 data models: `ClaimInput` (with `extra="forbid"`) and `PredictionResponse`. |
| **`services/`** | [**`services/README.md`**](services/README.md) | Execution logic and in-memory LRU model caches: `classical_service.py`, `dl_service.py`, and `mlp_service.py`. |

> [!NOTE]
> **Current Microservice Sync (Verified 2026-11-11):** [`main.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/main.py) registers a custom `validation_error_handler` for `RequestValidationError` returning `422` field location/type/message without echoing raw payload values or non-finite floats, and [`services/classical_service.py`](file:///c:/Users/RAVIPRAKASH/mini-project/ml-service/app/services/classical_service.py) supports all 6 Approach 1 models (including `DenseMLP`).
