"""Exercise shipped website fixes against a providers-disabled disposable platform."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'.build/production-ready/website'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    checks=[];errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True)
        context=browser.new_context(viewport={'width':360,'height':800})
        page=context.new_page()
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto('http://127.0.0.1:3000/?tab=auth',wait_until='networkidle')
        page.locator('#login-id').fill('ganesh');page.locator('#login-pwd').fill('iiitdwd2026')
        page.get_by_role('button',name='🔑 Sign In',exact=True).click()
        page.locator('#auth-page-signout-btn').wait_for()
        page.get_by_role('tab',name='AI Assistant',exact=True).click()
        with page.expect_response(lambda r:'/api/chat' in r.url and r.request.method=='POST') as response:
            page.get_by_role('button',name='🛡️ Target Leakage Guard',exact=True).click()
        result=response.value.json()
        assert set(result['responses'])=={'approach1'}
        assert 'recorded after adjudication' in result['responses']['approach1']['answer']
        expect(page.get_by_text('ClaimStatus is recorded after adjudication.',exact=False)).to_have_count(1)
        checks.append('Quick prompt uses selected scope and relevant leakage answer without duplicate display')
        with page.expect_response(lambda r:'/api/chat' in r.url and r.request.method=='POST',timeout=45000) as response:
            page.get_by_role('button',name='🔍 Analyze BENCH-1002',exact=True).click()
        result=response.value.json()
        assert response.value.status==200 and result['claim_analyzed']
        assert set(result['responses'])=={'approach1','approach2','approach3','approach4'}
        assert result['responses']['approach1']['scores'] and result['responses']['approach3']['audit']['agent_tools']
        checks.append('Benchmark quick prompt resolves real synthetic reference and returns measured model and tool outputs')
        page.get_by_role('tab',name='Decision Model',exact=True).click()
        page.get_by_role('button',name='✅ Routine General Practice (₹31,540.00)',exact=True).click()
        page.get_by_role('button',name='⚖️ Evaluate with Decision Model',exact=True).click()
        expect(page.get_by_text('Study review recommendation',exact=True)).to_be_visible(timeout=15000)
        page.get_by_role('combobox',name='Reasoning Provider',exact=True).select_option('openrouter')
        expect(page.get_by_text('Study review recommendation',exact=True)).to_have_count(0)
        expect(page.get_by_text('Awaiting Decision Model Synthesis',exact=True)).to_be_visible()
        checks.append('Changing provider clears previous decision output before another request')
        page.get_by_role('tab',name='Deep Learning',exact=True).click()
        with page.expect_response(lambda r:'/api/dl/compare' in r.url and r.request.method=='POST') as response:
            page.get_by_role('button',name='⚡ Compare All 5 DL Architectures',exact=True).click()
        assert response.value.status==200
        anomaly=next(row for row in response.value.json()['results'] if row['model_name']=='Autoencoder')
        card=page.get_by_test_id('dl-result-Autoencoder')
        expect(card).to_contain_text('Normalized anomaly score')
        expect(card).to_contain_text(f"Reconstruction MSE: {anomaly['reconstruction_error']:.4f}")
        expect(card).to_contain_text(f"Fitted threshold: {anomaly['anomaly_threshold']:.4f}")
        expect(card).to_contain_text('not a fraud probability')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        checks.append('Autoencoder comparison distinguishes normalized score, raw reconstruction MSE and fitted threshold at 360px')
        page.get_by_role('tab',name='Research & Viva',exact=True).click()
        page.get_by_role('button',name='Public Data & Validation',exact=True).click()
        expect(page.get_by_text('Showing 23 of 23 published observations.',exact=True)).to_be_visible()
        page.get_by_role('combobox',name='Source',exact=True).select_option(label='Reserve Bank of India / NSO')
        expect(page.get_by_text('Showing 7 of 23 published observations.',exact=True)).to_be_visible()
        page.get_by_role('searchbox',name='Search observations',exact=True).fill('no-such-observation')
        expect(page.get_by_text('No observations match these filters.',exact=True)).to_be_visible()
        page.get_by_role('searchbox',name='Search observations',exact=True).fill('')
        page.get_by_role('combobox',name='Source',exact=True).select_option(label='All official sources')
        with page.expect_download() as download:
            page.get_by_role('link',name='Download published observations (CSV)',exact=True).click()
        assert hashlib.sha256(Path(download.value.path()).read_bytes()).hexdigest()==hashlib.sha256((ROOT/'frontend/public/data/published_observations.csv').read_bytes()).hexdigest()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.screenshot(path=str(OUT/'public-data-mobile.png'),full_page=True)
        checks.append('Public evidence source/search/empty filters, exact CSV bytes and mobile page width')
        page.get_by_role('button',name='📄 IEEE Paper & Downloads',exact=True).click()
        panel=page.get_by_role('tabpanel',name='Research & Viva',exact=True)
        expect(panel).not_to_contain_text('% Contribution')
        expect(panel).not_to_contain_text('LangGraph')
        page.get_by_role('button',name='📅 Project Logbook & Team',exact=True).click()
        expect(panel).to_contain_text('Proposed teaching and logbook sequence')
        page.get_by_role('button',name='⚡ Live Batch Portfolio Triage',exact=True).click()
        expect(page.get_by_role('button',name='⚡ Evaluate Portfolio',exact=True)).to_be_enabled()
        page.get_by_role('button',name='⚡ Evaluate Portfolio',exact=True).click()
        expect(panel.get_by_text('Routine human review',exact=True)).to_have_count(10,timeout=15000)
        expect(panel.get_by_text('Manual human review',exact=True)).to_have_count(10)
        expect(panel).not_to_contain_text('APPROVED')
        checks.append('Research authorship has no invented shares; timeline is proposed and batch results require human review')
        assert not errors,errors
        context.close()
        # Deliberate transport failure is isolated from happy-path console checks.
        context=browser.new_context();page=context.new_page()
        page.route('**/assets/HowToUsePage-*.js',lambda route:route.abort())
        page.goto('http://127.0.0.1:3000/?tab=home',wait_until='networkidle')
        page.get_by_role('tab',name='How to Use',exact=True).click()
        expect(page.get_by_role('heading',name='This page could not be opened',exact=True)).to_be_visible()
        page.screenshot(path=str(OUT/'expected-page-failure.png'))
        page.get_by_role('tab',name='Overview',exact=True).click()
        expect(page.get_by_role('tabpanel',name='Overview',exact=True)).not_to_contain_text('This page could not be opened')
        page.unroute('**/assets/HowToUsePage-*.js')
        page.get_by_role('tab',name='How to Use',exact=True).click()
        page.get_by_role('button',name='Reload website',exact=True).click()
        expect(page.get_by_role('heading',name='Platform User Guide & Architecture Walkthrough',exact=True)).to_be_visible()
        checks.append('Deliberately failed lazy asset is contained; navigation remains available and reload recovers')
        browser.close()
    report={'recorded_utc':datetime.now(timezone.utc).isoformat(),'passed':True,'checks':checks,'happy_path_page_errors':errors,
            'expected_fault':'One lazy module request deliberately aborted in an isolated context; restored before reload.',
            'source_sha256':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'frontend/src').rglob('*') if p.is_file()}}
    (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':True,'checks':len(checks),'page_errors':errors}))


if __name__=='__main__':main()
