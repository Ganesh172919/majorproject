"""
Runner script for the Dedicated Approach 1 Web Application.
Launches the FastAPI server on http://127.0.0.1:8001.
"""
import sys
import os
import signal
import threading
from pathlib import Path
import uvicorn

# Also runs when uvicorn imports this entry point as __mp_main__ on Windows.
# Its temporary serving handler still receives SIGBREAK; restoration is benign.
if os.name == 'nt':
    signal.signal(signal.SIGBREAK, lambda *_: None)

APPROACH_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APPROACH_ROOT))

from src.config import WEBAPP_HOST, WEBAPP_PORT, WEBAPP_WORKERS, WEBAPP_DEBUG

def main():
    print("=" * 70)
    print("STARTING APPROACH 1: DEDICATED FRAUD & DECISION INTELLIGENCE WEBAPP")
    print(f"Server URL: http://{WEBAPP_HOST}:{WEBAPP_PORT}")
    print("Open this URL in your browser to test claims interactively.")
    print("=" * 70)
    settings = dict(host=WEBAPP_HOST, port=WEBAPP_PORT, workers=WEBAPP_WORKERS,
                    reload=False, proxy_headers=True, forwarded_allow_ips='127.0.0.1',
                    timeout_worker_healthcheck=60, timeout_graceful_shutdown=15, access_log=WEBAPP_DEBUG)
    stop_path = os.getenv('PLATFORM_SHUTDOWN_FILE')
    if WEBAPP_WORKERS == 1 and stop_path:
        server = uvicorn.Server(uvicorn.Config('webapp.app:app', **settings))
        stopped = threading.Event()
        def watch():
            while not stopped.wait(.2):
                if Path(stop_path).exists():
                    server.should_exit = True
                    return
        thread = threading.Thread(target=watch, daemon=True)
        thread.start()
        try:
            server.run()
        finally:
            stopped.set()
            thread.join(timeout=1)
    else:
        uvicorn.run('webapp.app:app', app_dir=str(APPROACH_ROOT), **settings)

if __name__ == "__main__":
    main()
