import os

import uvicorn

if __name__ == "__main__":
    # Bind to loopback by default; set AGENTIC_HOST=0.0.0.0 only on a trusted network.
    host = os.getenv("AGENTIC_HOST", "127.0.0.1")
    port = int(os.getenv("AGENTIC_PORT", "8020"))
    print(f"Starting Agentic AI Fraud Detection Service on http://{host}:{port}")
    print("A bounded audit log (last 500 entries) is kept for agent actions")
    uvicorn.run("app.main:app", host=host, port=port, reload=False)
