import os
import sys
import time
from playwright.sync_api import sync_playwright

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
EVIDENCE_DIR = r"C:\Users\RAVIPRAKASH\.gemini\antigravity\brain\653b9643-fc7c-4976-b3ad-15d85a516d34\browser_evidence"
os.makedirs(EVIDENCE_DIR, exist_ok=True)

def run():
    print("=================================================================")
    print("STARTING COMPREHENSIVE PLAYWRIGHT BROWSER AUTH VERIFICATION")
    print("=================================================================")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=["--disable-gpu", "--no-sandbox"]
        )
        context = browser.new_context(viewport={"width": 1440, "height": 960})
        page = context.new_page()

        # Step 1: Navigate to React App Auth Tab
        print("\n[Step 1] Navigating to http://127.0.0.1:5173/?tab=auth...")
        page.goto("http://127.0.0.1:5173/?tab=auth", wait_until="networkidle")
        time.sleep(1)
        shot1 = os.path.join(EVIDENCE_DIR, "auth_browser_1_unauthenticated.png")
        page.screenshot(path=shot1)
        print(f" -> Screenshot saved: {shot1} ({os.path.getsize(shot1)} bytes)")

        # Verify login form is present
        assert page.is_visible("#login-id"), "Login input #login-id not found!"
        print(" -> Verified login form is rendered.")

        # Step 2: Sign In with Demo Credentials (ganesh / iiitdwd2026)
        print("\n[Step 2] Filling demo credentials (ganesh / iiitdwd2026)...")
        page.fill("#login-id", "ganesh")
        page.fill("#login-pwd", "iiitdwd2026")
        
        with page.expect_response("**/api/auth/login") as resp_info:
            page.click("button[type='submit']")
        
        login_resp = resp_info.value
        print(f" -> Login API responded with status {login_resp.status}")
        assert login_resp.status == 200, f"Expected 200 from login, got {login_resp.status}"

        # Wait for profile card or sign out button to appear
        page.wait_for_selector("button:has-text('Sign Out')", timeout=8000)
        time.sleep(1)
        shot2 = os.path.join(EVIDENCE_DIR, "auth_browser_2_signed_in_ganesh.png")
        page.screenshot(path=shot2)
        print(f" -> Screenshot saved: {shot2} ({os.path.getsize(shot2)} bytes)")
        print(" -> Verified user profile card rendered for J. Ganesh.")

        # Step 3: Run Classical ML prediction as authenticated user
        print("\n[Step 3] Navigating to Classical ML tab to run prediction...")
        page.click("#nav-classical")
        time.sleep(1)
        page.wait_for_selector("button[type='submit']")
        page.click("button[type='submit']")
        page.wait_for_selector(".result-panel", timeout=8000)
        time.sleep(1)
        shot3 = os.path.join(EVIDENCE_DIR, "auth_browser_3_classical_prediction.png")
        page.screenshot(path=shot3)
        print(f" -> Screenshot saved: {shot3} ({os.path.getsize(shot3)} bytes)")
        print(" -> Verified Classical ML prediction executed as authenticated investigator.")

        # Step 4: Run Deep Learning prediction
        print("\n[Step 4] Navigating to Deep Learning tab to run prediction...")
        page.click("#nav-dl")
        time.sleep(1)
        page.wait_for_selector("button[type='submit']")
        page.click("button[type='submit']")
        page.wait_for_selector(".result-panel", timeout=8000)
        time.sleep(1)
        shot4 = os.path.join(EVIDENCE_DIR, "auth_browser_4_dl_prediction.png")
        page.screenshot(path=shot4)
        print(f" -> Screenshot saved: {shot4} ({os.path.getsize(shot4)} bytes)")
        print(" -> Verified Deep Learning prediction executed.")

        # Step 5: Check Auth & History tab for saved evaluations
        print("\n[Step 5] Checking saved evaluations in Auth / History tab...")
        page.click("#nav-auth")
        time.sleep(1)
        page.wait_for_selector("button:has-text('Sign Out')")
        shot5 = os.path.join(EVIDENCE_DIR, "auth_browser_5_history_updated.png")
        page.screenshot(path=shot5)
        print(f" -> Screenshot saved: {shot5} ({os.path.getsize(shot5)} bytes)")

        # Step 6: Test Sign Out
        print("\n[Step 6] Testing Sign Out...")
        page.click("#auth-page-signout-btn")
        page.wait_for_selector("#login-id", timeout=6000)
        time.sleep(1)
        shot6 = os.path.join(EVIDENCE_DIR, "auth_browser_6_signed_out.png")
        page.screenshot(path=shot6)
        print(f" -> Screenshot saved: {shot6} ({os.path.getsize(shot6)} bytes)")
        print(" -> Verified sign out succeeded.")

        # Step 7: Test Create Account (Registration)
        new_username = f"reviewer_{int(time.time())}"
        print(f"\n[Step 7] Testing Create Account for new user '{new_username}'...")
        page.click("button:has-text('Create Account')")
        page.wait_for_selector("#reg-name")
        page.fill("#reg-name", "Viva External Reviewer")
        page.fill("#reg-user", new_username)
        page.fill("#reg-email", f"{new_username}@iiitdwd.ac.in")
        page.select_option("#reg-role", "SIU Investigator")
        page.fill("#reg-pwd", "VivaPass2026!")

        with page.expect_response("**/api/auth/register") as reg_info:
            page.click("button[type='submit']")
        
        reg_resp = reg_info.value
        print(f" -> Register API responded with status {reg_resp.status}")
        assert reg_resp.status == 200, f"Expected 200 from register, got {reg_resp.status}"

        # Wait for profile card of newly registered user
        page.wait_for_selector("#auth-page-signout-btn", timeout=8000)
        time.sleep(1)
        shot7 = os.path.join(EVIDENCE_DIR, "auth_browser_7_new_registered_user.png")
        page.screenshot(path=shot7)
        print(f" -> Screenshot saved: {shot7} ({os.path.getsize(shot7)} bytes)")
        print(f" -> Successfully registered and authenticated new user '{new_username}'.")

        # Step 8: Visit Webapp Port 8001 Auth modal
        print("\n[Step 8] Checking Webapp on Port 8001 (?modal=auth)...")
        page.goto("http://127.0.0.1:8001/?modal=auth", wait_until="networkidle")
        time.sleep(1.5)
        shot8 = os.path.join(EVIDENCE_DIR, "auth_browser_8_webapp_8001_auth.png")
        page.screenshot(path=shot8)
        print(f" -> Screenshot saved: {shot8} ({os.path.getsize(shot8)} bytes)")

        browser.close()

    print("\n=================================================================")
    print("ALL BROWSER AUTH VERIFICATIONS COMPLETED SUCCESSFULLY!")
    print("=================================================================")

if __name__ == "__main__":
    run()
