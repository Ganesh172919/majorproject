---
title: "How to Add a New API Endpoint"
description: Step-by-step instructions for implementing and exposing a new REST endpoint across Node.js Express Gateway and FastAPI.
quadrant: how-to
audience: [developer, backend-engineer]
owner: "@jagadeshwar"
status: stable
last_reviewed: 2026-11-11
review_every_days: 90
applies_to: ">=1.0.0"
source_of_truth: ["backend/node-api/src/server.ts", "backend/node-api/src/routes/ml.ts"]
---

# How to Add a New API Endpoint Across Gateway and Microservices

Use this guide when you need to expose a new machine learning calculation, audit retrieval, or adjudication service to the frontend dashboard.

---

## Step 1: Implement the Upstream Route in FastAPI

In `ml-service/app/api/predictions.py` (or a new router module):

1. Define the Pydantic schema or use `ClaimInput`.
2. Add the endpoint decorator:

```python
@router.get("/metrics/summary", tags=["metrics"])
def get_metrics_summary() -> dict:
    """Return high-level summary of model training metrics."""
    return {
        "status": "available",
        "champion_classical": "XGBoost (F1: 0.9877)",
        "champion_dl": "TabTransformer (F1: 0.9091)"
    }
```

3. Test locally with curl:
   ```powershell
   curl http://127.0.0.1:8000/metrics/summary
   ```

---

## Step 2: Expose the Route in the Express Gateway

In `backend/node-api/src/routes/ml.ts`:

1. Add the proxy route handler:

```typescript
router.get("/metrics/summary", async (_req: Request, res: Response) => {
  try {
    const upstream = await fetch(`${ML_SERVICE_URL}/metrics/summary`, {
      signal: AbortSignal.timeout(5000),
    })
    const data = await upstream.json()
    res.json(data)
  } catch (err: any) {
    res.status(502).json({ error: "ML metrics summary unavailable", detail: String(err?.message ?? err) })
  }
})
```

---

## Step 3: Register in Gateway Server

Verify that the route is mounted under `/api` in `backend/node-api/src/server.ts`:
```typescript
app.use('/api', mlRouter)
```

Test through the gateway:
```powershell
curl http://127.0.0.1:3000/api/metrics/summary
```

---

## Step 4: Consume in React Frontend

In `frontend/src/`:
Call the endpoint using relative URL `/api/metrics/summary` (or through the configured Vite proxy).

---

## Troubleshooting

| Symptom | Cause | Remedy |
|---|---|---|
| HTTP 502 Bad Gateway | Upstream Python service on `:8000` is offline | Verify Python process is running on port 8000 |
| HTTP 404 Not Found | Route mounting prefix mismatch | Check route prefix in `src/server.ts` |
| CORS Error in Browser | Origin not in `allowedOrigins` | Add port to `allowedOrigins` set in `server.ts` |

**Evidence:** `backend/node-api/src/server.ts`, `backend/node-api/src/routes/ml.ts`, `ml-service/app/api/predictions.py`
