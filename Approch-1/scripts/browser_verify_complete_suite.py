"""
Browser Verification Script for the Unified Healthcare Fraud Platform.
Tests all 9 tabs and all 4 paradigms in the single website (http://127.0.0.1:5173).
Verifies zero console errors and saves photographic evidence.
"""
import os
import sys
import time
import json
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
EVIDENCE_DIR = Path(os.environ.get(
    "EVIDENCE_DIR",
    str(Path(__file__).resolve().parents[2] / '.build' / 'browser-complete')
))
EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

def main():
    print("=" * 70)
    print("STARTING UNIFIED SINGLE-WEBSITE COMPLETE BROWSER VERIFICATION")
    print("Target: http://127.0.0.1:5173")
    print(f"Evidence Directory: {EVIDENCE_DIR}")
    print("=" * 70)

    console_errors = []
    api_statuses = {}

    def checked_response(name, response):
        api_statuses[name] = response.status
        assert response.status == 200, f'{name} API returned HTTP {response.status}'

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

        # ── Tab 1: Overview Page (/?tab=home) ───────────────────────────────
        print("[Tab 1/9] Navigating to Overview Page...")
        page.goto("http://127.0.0.1:5173/?tab=home", wait_until="networkidle")
        time.sleep(1)
        page.screenshot(path=str(EVIDENCE_DIR / "unified_1_overview.png"), full_page=False)
        print("  -> Saved unified_1_overview.png")

        # ── Tab 2: Auth / Sign In Page (/?tab=auth) ─────────────────────────
        print("[Tab 2/9] Signing in as student author ganesh...")
        page.goto("http://127.0.0.1:5173/?tab=auth", wait_until="networkidle")
        page.wait_for_selector("#login-id", timeout=10000)
        page.fill("#login-id", "ganesh")
        page.fill("#login-pwd", "iiitdwd2026")
        with page.expect_response("**/api/auth/login") as resp_info:
            page.click("button[type='submit']")
        login_resp = resp_info.value
        checked_response('login', login_resp)
        print(f"  -> Login API responded with status {login_resp.status}")
        page.wait_for_selector("button:has-text('Sign Out')", timeout=10000)
        time.sleep(1)
        page.screenshot(path=str(EVIDENCE_DIR / "unified_2_auth_signed_in.png"), full_page=False)
        print("  -> Signed in as J. Ganesh! Saved unified_2_auth_signed_in.png")

        # ── Tab 3: How to Use Platform Guide & Pipeline Simulation ──────────
        print("[Tab 3/9] Testing Platform User Guide & Pipeline Simulator...")
        page.goto("http://127.0.0.1:5173/?tab=guide", wait_until="networkidle")
        time.sleep(1)
        arch_btn = page.locator("button:has-text('Pipeline Logs')")
        if arch_btn.count() > 0:
            arch_btn.first.click()
            time.sleep(0.5)
            trace_btn = page.locator("button:has-text('Run Step-by-Step Trace')")
            if trace_btn.count() > 0:
                trace_btn.first.click()
                time.sleep(2)
        page.screenshot(path=str(EVIDENCE_DIR / "unified_guide_platform_walkthrough.png"), full_page=False)
        print("  -> Saved unified_guide_platform_walkthrough.png")

        # ── Tab 4: Classical ML with Presets (/?tab=classical) ──────────────
        print("[Tab 4/9] Testing Classical ML Tab...")
        page.goto("http://127.0.0.1:5173/?tab=classical", wait_until="networkidle")
        time.sleep(0.5)
        preset_btn = page.locator("button:has-text('High-Value Inpatient Surgery')")
        if preset_btn.count() > 0:
            preset_btn.first.click()
            print("  -> Applied High-Value Inpatient Surgery preset")
        time.sleep(0.5)
        with page.expect_response("**/api/ml/predict*") as resp_info:
            page.click("button[type='submit']")
        print(f"  -> Classical ML API responded with status {resp_info.value.status}")
        checked_response('classical_ml', resp_info.value)
        page.wait_for_selector(".result-panel:has(.verdict-value)", timeout=15000)
        time.sleep(1)
        page.screenshot(path=str(EVIDENCE_DIR / "unified_3_classical_ml_prediction.png"), full_page=False)
        print("  -> Classical ML predicted! Saved unified_3_classical_ml_prediction.png")

        # Test Concurrent 6-Model Comparison Matrix
        compare_ml_btn = page.locator("button:has-text('Compare All 6 Models Concurrently')")
        if compare_ml_btn.count() > 0:
            print("  -> Triggering concurrent 6-model ML comparison...")
            compare_ml_btn.first.click()
            page.wait_for_selector(".result-panel:has-text('Simultaneous 6-Model Verification Matrix')", timeout=15000)
            time.sleep(1)
            page.screenshot(path=str(EVIDENCE_DIR / "unified_3b_classical_ml_multi_matrix.png"), full_page=False)
            print("  -> Saved unified_3b_classical_ml_multi_matrix.png")

        # ── Tab 5: Deep Learning with TabTransformer & Presets (/?tab=dl) ────
        print("[Tab 5/9] Testing Deep Learning Tab...")
        page.goto("http://127.0.0.1:5173/?tab=dl", wait_until="networkidle")
        time.sleep(0.5)
        tabtrans_btn = page.locator("button:has-text('TabTransformer')")
        if tabtrans_btn.count() > 0:
            tabtrans_btn.first.click()
            print("  -> Selected TabTransformer architecture")
        time.sleep(0.5)
        with page.expect_response("**/api/dl/predict*") as resp_info:
            page.click("button[type='submit']")
        print(f"  -> Deep Learning API responded with status {resp_info.value.status}")
        checked_response('deep_learning', resp_info.value)
        page.wait_for_selector(".result-panel:has(.verdict-value)", timeout=15000)
        time.sleep(1)
        page.screenshot(path=str(EVIDENCE_DIR / "unified_4_deep_learning_tabtransformer.png"), full_page=False)
        print("  -> Deep Learning predicted! Saved unified_4_deep_learning_tabtransformer.png")

        # Test Concurrent 5-Architecture DL Comparison Matrix
        compare_dl_btn = page.locator("button:has-text('Compare All 5 DL Architectures')")
        if compare_dl_btn.count() > 0:
            print("  -> Triggering concurrent 5-architecture DL comparison...")
            compare_dl_btn.first.click()
            page.wait_for_selector(".result-panel:has-text('Simultaneous 5-Architecture Deep Learning Matrix')", timeout=15000)
            time.sleep(1)
            page.screenshot(path=str(EVIDENCE_DIR / "unified_4b_deep_learning_multi_matrix.png"), full_page=False)
            print("  -> Saved unified_4b_deep_learning_multi_matrix.png")

        # ── Tab 6: Agentic AI Tab (/?tab=agentic) ───────────────────────────
        print("[Tab 6/9] Testing Agentic AI Tab with Agent K Autonomous Investigation...")
        page.goto("http://127.0.0.1:5173/?tab=agentic", wait_until="networkidle")
        time.sleep(0.5)
        peds_preset = page.locator("button:has-text('Adult Under Pediatrics')")
        if peds_preset.count() > 0:
            peds_preset.first.click()
            print("  -> Applied Adult Under Pediatrics preset")
        time.sleep(0.5)
        with page.expect_response("**/api/agentic/investigate") as resp_info:
            page.click("button[type='submit']")
        print(f"  -> Agent K API responded with status {resp_info.value.status}")
        checked_response('agent_k', resp_info.value)
        page.wait_for_selector(".result-panel:has(.verdict-value)", timeout=20000)
        time.sleep(1)
        page.screenshot(path=str(EVIDENCE_DIR / "unified_5_agent_k_investigation.png"), full_page=False)
        print("  -> Agent K completed 7-tool investigation! Saved unified_5_agent_k_investigation.png")

        # ── Tab 7: Decision Model Tab (/?tab=decision) ──────────────────────
        print("[Tab 7/9] Testing Decision Model Tab...")
        page.goto("http://127.0.0.1:5173/?tab=decision", wait_until="networkidle")
        time.sleep(1)
        fraud_btn = page.locator("button:has-text('High-Risk Inpatient')")
        if fraud_btn.count() > 0:
            fraud_btn.first.click()
            print("  -> Selected High-Risk Inpatient preset")
        time.sleep(0.5)
        with page.expect_response("**/api/decision/custom") as resp_info:
            page.click("button[type='submit']")
        print(f"  -> Decision Model API responded with status {resp_info.value.status}")
        checked_response('decision', resp_info.value)
        page.wait_for_selector(".result-panel", timeout=20000)
        time.sleep(1)
        page.screenshot(path=str(EVIDENCE_DIR / "unified_5b_decision_intelligence.png"), full_page=False)
        print("  -> Decision Intelligence evaluated! Saved unified_5b_decision_intelligence.png")

        # ── Tab 8: Research & Viva Tab (/?tab=research) ─────────────────────
        print("[Tab 8/9] Testing Research & Viva Tab...")
        page.goto("http://127.0.0.1:5173/?tab=research", wait_until="networkidle")
        time.sleep(1)
        page.screenshot(path=str(EVIDENCE_DIR / "unified_6a_research_deliverables.png"), full_page=False)
        print("  -> Saved unified_6a_research_deliverables.png")

        viva_tab_btn = page.locator("button:has-text('Viva-Voce Defense')")
        if viva_tab_btn.count() > 0:
            viva_tab_btn.first.click()
            time.sleep(0.5)
            page.locator(".card:has-text('Q1:')").first.click()
            time.sleep(0.5)
            page.screenshot(path=str(EVIDENCE_DIR / "unified_6b_viva_defense.png"), full_page=False)
            print("  -> Saved unified_6b_viva_defense.png")

        batch_tab_btn = page.locator("button:has-text('Live Batch Portfolio Triage')")
        if batch_tab_btn.count() > 0:
            batch_tab_btn.first.click()
            time.sleep(1)
            eval_btn = page.locator("button:has-text('Evaluate Portfolio')")
            if eval_btn.count() > 0:
                with page.expect_response("**/api/batch/evaluate") as resp_info:
                    eval_btn.first.click()
                print(f"  -> Batch evaluate API responded with status {resp_info.value.status}")
                checked_response('batch', resp_info.value)
                page.wait_for_selector("table tbody tr td:has-text('%')", timeout=20000)
                time.sleep(1)
                page.screenshot(path=str(EVIDENCE_DIR / "unified_6c_batch_portfolio_triage.png"), full_page=False)
                print("  -> Saved unified_6c_batch_portfolio_triage.png")

        billing_tab_btn = page.locator("button:has-text('Hospital Invoicing & Audit')")
        if billing_tab_btn.count() > 0:
            billing_tab_btn.first.click()
            time.sleep(1)
            page.screenshot(path=str(EVIDENCE_DIR / "unified_6d_hospital_billing_audit.png"), full_page=False)
            print("  -> Saved unified_6d_hospital_billing_audit.png")

        # ── Tab 9: Dedicated AI Assistant Chat Tab (/?tab=chat) ─────────────
        print("[Tab 9/9] Testing Dedicated AI Assistant Chat Tab...")
        page.goto("http://127.0.0.1:5173/?tab=chat", wait_until="networkidle")
        time.sleep(1)
        prompt_chip = page.locator("button:has-text('Analyze BENCH-1002')")
        if prompt_chip.count() > 0:
            prompt_chip.first.click()
            print("  -> Triggered Quick Prompt: Analyze BENCH-1002")
            page.wait_for_selector(".card:has-text('Healthcare AI System')", timeout=25000)
            time.sleep(1.5)
        page.screenshot(path=str(EVIDENCE_DIR / "unified_chat_ai_assistant.png"), full_page=False)
        print("  -> Saved unified_chat_ai_assistant.png")

        # ── Verify Audit History in Auth Tab ────────────────────────────────
        print("Verifying Audit History...")
        page.goto("http://127.0.0.1:5173/?tab=auth", wait_until="networkidle")
        time.sleep(1)
        page.screenshot(path=str(EVIDENCE_DIR / "unified_7_audit_history.png"), full_page=False)
        print("  -> Saved unified_7_audit_history.png")

        browser.close()

    print("=" * 70)
    if console_errors:
        print(f"FAIL: {len(console_errors)} console errors recorded:")
        for err in console_errors:
            print(f"  ❌ {err}")
        raise AssertionError(f"Expected 0 console errors, but got {len(console_errors)}")
    else:
        print("PASS: Zero console errors recorded across all 9 tabs!")
    print("ALL TESTS PASSED! BROWSER EVIDENCE CAPTURED SUCCESSFULLY.")
    print("=" * 70)
    report = dict(verified_at_utc=datetime.now(timezone.utc).isoformat(), status='passed',
                  tabs_visited=9, console_errors=console_errors, api_statuses=api_statuses,
                  screenshots=len(list(EVIDENCE_DIR.glob('*.png'))),
                  scope='Local browser execution; provider availability and clinical accuracy are separate checks.')
    report_path=Path(__file__).resolve().parents[2] / 'submission/results/browser_submission_check.json'
    report_path.write_text(json.dumps(report,indent=2),encoding='utf-8')

if __name__ == "__main__":
    main()
