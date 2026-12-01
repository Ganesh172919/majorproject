"""
Runner script for the Dedicated Approach 1 Web Application.
Launches the FastAPI server on http://127.0.0.1:8001.
"""
import sys
from pathlib import Path
import uvicorn

APPROACH_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APPROACH_ROOT))

from src.config import WEBAPP_HOST, WEBAPP_PORT

def main():
    print("=" * 70)
    print("STARTING APPROACH 1: DEDICATED FRAUD & DECISION INTELLIGENCE WEBAPP")
    print(f"Server URL: http://{WEBAPP_HOST}:{WEBAPP_PORT}")
    print("Open this URL in your browser to test claims interactively.")
    print("=" * 70)
    uvicorn.run("webapp.app:app", host=WEBAPP_HOST, port=WEBAPP_PORT, reload=False, app_dir=str(APPROACH_ROOT))

if __name__ == "__main__":
    main()
