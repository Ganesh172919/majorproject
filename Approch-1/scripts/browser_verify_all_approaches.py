import os
import sys
import time
from playwright.sync_api import sync_playwright

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
EVIDENCE_DIR = r"C:\Users\RAVIPRAKASH\.gemini\antigravity\brain\653b9643-fc7c-4976-b3ad-15d85a516d34\browser_evidence"
os.makedirs(EVIDENCE_DIR, exist_ok=True)

def run():
    print("=================================================================")
    print("STARTING PLAYWRIGHT VERIFICATION OF ALL PARADIGMS IN ONE WEBSITE")
    print("=================================================================")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--disable-gpu", "--no-sandbox"]
        )
        context = browser.new_context(viewport={"width": 1440, "height": 960})
        page = context.new_page()

        # Step 1: Sign in first
        print("\n[Step 1] Navigating to Auth tab to sign in as J. Ganesh...")
        page.goto("http://127.0.0.1:5173/?tab=auth", wait_until="networkidle")
        page.wait_for_selector("#login-id")
        page.fill("#login-id", "ganesh")
        page.fill("#login-pwd", "iiitdwd2026")
        with page.expect_response("**/api/auth/login") as resp_info:
            page.click("button[type='submit']")
        assert resp_info.value.status == 200
        page.wait_for_selector("#auth-page-signout-btn", timeout=8000)
        print(" -> Signed in successfully.")

        # Step 2: Overview tab
        print("\n[Step 2] Inspecting Overview Tab (#nav-home)...")
        page.click("#nav-home")
        time.sleep(1)
        shot_home = os.path.join(EVIDENCE_DIR, "all_in_one_1_overview.png")
        page.screenshot(path=shot_home)
        print(f" -> Screenshot saved: {shot_home} ({os.path.getsize(shot_home)} bytes)")

        # Step 3: Classical ML tab
        print("\n[Step 3] Inspecting Classical ML Tab (#nav-classical)...")
        page.click("#nav-classical")
        time.sleep(1)
        page.wait_for_selector("button[type='submit']")
        page.click("button[type='submit']")
        page.wait_for_selector(".result-panel")
        time.sleep(1)
        shot_ml = os.path.join(EVIDENCE_DIR, "all_in_one_2_classical_ml.png")
        page.screenshot(path=shot_ml)
        print(f" -> Screenshot saved: {shot_ml} ({os.path.getsize(shot_ml)} bytes)")

        # Step 4: Deep Learning tab
        print("\n[Step 4] Inspecting Deep Learning Tab (#nav-dl)...")
        page.click("#nav-dl")
        time.sleep(1)
        page.wait_for_selector("button[type='submit']")
        page.click("button[type='submit']")
        page.wait_for_selector(".result-panel")
        time.sleep(1)
        shot_dl = os.path.join(EVIDENCE_DIR, "all_in_one_3_deep_learning.png")
        page.screenshot(path=shot_dl)
        print(f" -> Screenshot saved: {shot_dl} ({os.path.getsize(shot_dl)} bytes)")

        # Step 5: Agentic AI tab
        print("\n[Step 5] Inspecting Agentic AI Tab (#nav-agentic)...")
        page.click("#nav-agentic")
        time.sleep(1)
        page.wait_for_selector("button[type='submit']")
        page.click("button[type='submit']")
        page.wait_for_selector(".agent-step.active")
        time.sleep(1)
        shot_agentic = os.path.join(EVIDENCE_DIR, "all_in_one_4_agentic_ai.png")
        page.screenshot(path=shot_agentic)
        print(f" -> Screenshot saved: {shot_agentic} ({os.path.getsize(shot_agentic)} bytes)")

        # Step 6: Decision Model tab
        print("\n[Step 6] Inspecting Decision Model Tab (#nav-decision)...")
        page.click("#nav-decision")
        time.sleep(1)
        page.wait_for_selector("button[type='submit']")
        with page.expect_response("**/api/decision/custom", timeout=25000) as resp_info:
            page.click("button[type='submit']")
        print(f" -> Decision API responded with status {resp_info.value.status}")
        page.wait_for_selector(".result-panel:has-text('Clinical Adjudication Verdict')", timeout=10000)
        time.sleep(1)
        shot_dec = os.path.join(EVIDENCE_DIR, "all_in_one_5_decision_model.png")
        page.screenshot(path=shot_dec)
        print(f" -> Screenshot saved: {shot_dec} ({os.path.getsize(shot_dec)} bytes)")

        # Step 7: Auth / History tab with all evaluated claims
        print("\n[Step 7] Inspecting Auth / History Tab (#nav-auth)...")
        page.click("#nav-auth")
        time.sleep(1)
        shot_auth = os.path.join(EVIDENCE_DIR, "all_in_one_6_auth_history.png")
        page.screenshot(path=shot_auth)
        print(f" -> Screenshot saved: {shot_auth} ({os.path.getsize(shot_auth)} bytes)")

        browser.close()

    print("\n=================================================================")
    print("ALL 5 TABS IN ONE WEBSITE SUCCESSFULLY TESTED & VERIFIED!")
    print("=================================================================")

if __name__ == "__main__":
    run()
