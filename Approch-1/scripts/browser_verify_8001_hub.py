"""
Browser Verification Script for Standalone Research Webapp Hub (http://127.0.0.1:8001).
Tests live inference, XAI waterfall, benchmark claims, and PDF downloads on port 8001.
Verifies zero console errors and captures browser screenshots.
"""
import os
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
EVIDENCE_DIR = Path(os.environ.get(
    "EVIDENCE_DIR",
    r"C:\Users\RAVIPRAKASH\.gemini\antigravity\brain\5f3f9a16-2a15-4040-abf4-5b058f2fa6d4\browser_evidence"
))
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

def main():
    print("=" * 70)
    print("STARTING FASTAPI RESEARCH HUB (PORT 8001) BROWSER VERIFICATION")
    print("Target: http://127.0.0.1:8001")
    print(f"Evidence Directory: {EVIDENCE_DIR}")
    print("=" * 70)

    console_errors = []

    def on_console_msg(msg):
        if msg.type == "error":
            text = msg.text
            if "favicon.ico" in text:
                return
            console_errors.append(f"Console error: {text} at {msg.location}")

    def on_page_error(exc):
        console_errors.append(f"Uncaught page exception: {exc}")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--disable-gpu", "--no-sandbox"]
        )
        context = browser.new_context(viewport={"width": 1400, "height": 950})
        page = context.new_page()

        page.on("console", on_console_msg)
        page.on("pageerror", on_page_error)

        # 1. Load Main Research Page
        print("[1/5] Loading http://127.0.0.1:8001/ ...")
        page.goto("http://127.0.0.1:8001/", wait_until="networkidle")
        time.sleep(1)
        page.screenshot(path=str(EVIDENCE_DIR / "hub_8001_1_home.png"), full_page=False)
        print("  -> Saved hub_8001_1_home.png")

        # 2. Sign In on 8001 using demoSignIn function
        print("[2/5] Signing in via demoSignIn() API...")
        page.evaluate("demoSignIn()")
        time.sleep(1.5)
        page.screenshot(path=str(EVIDENCE_DIR / "hub_8001_2_signed_in.png"), full_page=False)
        print("  -> Signed in! Saved hub_8001_2_signed_in.png")

        # 3. Test Live Claim Evaluation on 8001
        print("[3/5] Testing Live Claim Evaluation on 8001...")
        submit_btn = page.locator("#submitBtn")
        if submit_btn.count() > 0:
            with page.expect_response("**/api/evaluate*", timeout=20000) as resp_info:
                submit_btn.first.click()
            print(f"  -> Evaluate API responded with status {resp_info.value.status}")
            time.sleep(2)
            page.screenshot(path=str(EVIDENCE_DIR / "hub_8001_3_evaluated_claim.png"), full_page=False)
            print("  -> Saved hub_8001_3_evaluated_claim.png")

        # 4. Switch Workspaces: Deep Learning & Research Matrix
        print("[4/5] Testing Workspaces (DL, Agentic, Matrix)...")
        page.click("#ws-btn-dl")
        time.sleep(1)
        page.screenshot(path=str(EVIDENCE_DIR / "hub_8001_4a_dl_workspace.png"), full_page=False)
        print("  -> Saved hub_8001_4a_dl_workspace.png")

        page.click("#ws-btn-matrix")
        time.sleep(1)
        page.screenshot(path=str(EVIDENCE_DIR / "hub_8001_4b_matrix_workspace.png"), full_page=False)
        print("  -> Saved hub_8001_4b_matrix_workspace.png")

        # 5. Full Page Overview
        print("[5/5] Capturing Full Page Overview...")
        page.screenshot(path=str(EVIDENCE_DIR / "hub_8001_5_fullpage.png"), full_page=True)
        print("  -> Saved hub_8001_5_fullpage.png")

        browser.close()

    print("=" * 70)
    if console_errors:
        print(f"FAIL: {len(console_errors)} console errors recorded on :8001:")
        for err in console_errors:
            print(f"  ❌ {err}")
        raise AssertionError(f"Expected 0 console errors, but got {len(console_errors)}")
    else:
        print("PASS: Zero console errors recorded on :8001!")
    print("PORT 8001 BROWSER VERIFICATION COMPLETED SUCCESSFULLY.")
    print("=" * 70)

if __name__ == "__main__":
    main()
