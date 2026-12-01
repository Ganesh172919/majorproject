# Setup and website status

Updated: 20 October 2026.

This documentation is now maintained at **[Setup and website status](../documentation/06_setup_and_usage.md)**.

> **Superseded (verified 2026-11-11):** The Approach 1 portal now exists at [`../webapp/app.py`](../../../../Approch-1/webapp/app.py) (`36` routes + `8` auth/chat routes from [`../src/auth_and_chat.py`](../../../../Approch-1/src/auth_and_chat.py) = `44` HTTP routes) and serves on `http://127.0.0.1:8001` via `python Approch-1\scripts\run_webapp.py`. See [Setup and usage](../documentation/06_setup_and_usage.md).

Windows setup, legacy path mapping, read-only classical inference, and troubleshooting. There is no Approach 1 website/app.py in this checkout; the shared FastAPI prediction service uses the Approach 2 MLP.

Earlier content at this path described legacy `project/` paths, website services, and report generators that are not present in this checkout. Use the maintained page for the current implementation and runnable examples.

[Full documentation index](../../../../Approch-1/documentation/README.md) | [Approach 1 README](../../../../Approch-1/README.md)
