"""Real-checkpoint major-agent browser flows, integrity faults and stale responses."""
import argparse,asyncio,hashlib,json,traceback
from datetime import datetime,timezone
from pathlib import Path
from playwright.async_api import async_playwright,expect

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'.build/major-project/browser'


async def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--fixture',type=Path,required=True);args=parser.parse_args()
    fixture=json.loads(args.fixture.read_text());assert fixture['disposable']
    OUT.mkdir(parents=True,exist_ok=True)
    checks=[];errors=[];console_errors=[]
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True)
        context=await browser.new_context(viewport={'width':1280,'height':900});page=await context.new_page()
        page.on('pageerror',lambda e:errors.append(type(e).__name__))
        page.on('console',lambda m:console_errors.append(m.text) if m.type=='error' else None)
        await page.goto('http://127.0.0.1:3000/?tab=auth',wait_until='networkidle')
        assert 'Major Project' in await page.title()
        await page.locator('#login-id').fill(fixture['usernames'][950]);await page.locator('#login-pwd').fill(fixture['password'])
        await page.get_by_role('button',name='🔑 Sign In',exact=True).click();await page.locator('#auth-page-signout-btn').wait_for()
        await page.get_by_role('tab',name='Agentic AI',exact=True).click()
        await page.get_by_role('button',name='🧭 Evidence-Verified Investigator',exact=True).click()
        assert await page.locator('#ag-cluster').count()==0
        checks.append('Major-project branding and authenticated cluster-free investigator mode')
        run=page.get_by_role('button',name='🧭 Run Evidence-Verified Investigation',exact=True)
        panel=page.get_by_test_id('major-evidence-result')
        async def submit():
            async with page.expect_response(lambda r:r.url.endswith('/api/agentic/evidence') and r.request.method=='POST',timeout=40000) as pending:
                await run.click()
            response=await pending.value;assert response.status==200;data=await response.json()
            await expect(panel).to_be_visible(timeout=10000)
            await expect(panel).to_contain_text('Content digest verified in this browser.')
            return data
        await page.get_by_role('button',name='Routine Cardiology Checkup',exact=False).click()
        routine=await submit();assert routine['budget']['tool_calls']==1
        await expect(panel).to_contain_text('No automatic approval or denial.')
        checks.append('Real routine model evidence, browser SHA-256 verification and human-review rationale')
        await page.get_by_role('button',name='High-Value Inpatient Surgery',exact=False).click()
        high=await submit();assert high['verification']['counterfactuals_verified']>0
        await expect(panel).to_contain_text('threshold crossing reproduced')
        await expect(panel.get_by_role('heading',name='TreeSHAP: model log-odds contributions',exact=True)).to_be_visible()
        await expect(panel.get_by_role('table').locator('tbody tr')).to_have_count(12)
        await expect(panel).to_contain_text('Coordinated source errors can still pass.')
        checks.append('High-risk reflection executes real counterfactual rechecks and displays grouped TreeSHAP')
        await page.locator('#ag-claim-amount').fill(str(24500*83));await page.locator('#ag-income').fill(str(53200*83))
        empty=await submit();assert empty['evidence']['assessment']['conformal']['empty']
        assert empty['recommendation']['route']=='MANUAL_REVIEW'
        await expect(panel).to_contain_text('Empty set: manual review required.')
        checks.append('Empty empirical prediction set remains explicit and requires manual review')
        await page.locator('#ag-income').fill(str(60000*83));await expect(panel).to_have_count(0)
        checks.append('Editing inputs immediately invalidates completed evidence')
        seen=asyncio.Event();release=asyncio.Event()
        async def delayed(route):
            response=await route.fetch();seen.set();await release.wait();await route.fulfill(response=response)
        await page.route('**/api/agentic/evidence',delayed)
        async with page.expect_response(lambda r:r.url.endswith('/api/agentic/evidence'),timeout=40000):
            await run.click();await asyncio.wait_for(seen.wait(),30)
            await page.locator('#ag-claim-amount').fill(str(380*83));release.set()
        await expect(panel).to_have_count(0);await page.unroute('**/api/agentic/evidence',delayed)
        checks.append('A real late response cannot overwrite an edited claim')
        async def tampered(route):
            response=await route.fetch();data=await response.json();data['recommendation']['score']=.99
            await route.fulfill(response=response,json=data)
        await page.route('**/api/agentic/evidence',tampered)
        await run.click();await expect(page.get_by_text('The investigation content failed its integrity check. No result is displayed.',exact=True)).to_be_visible(timeout=40000)
        await expect(panel).to_have_count(0);await page.unroute('**/api/agentic/evidence',tampered)
        checks.append('Tampered recommendation is rejected despite an unchanged evidence object')
        await page.locator('#ag-claim-amount').fill('')
        assert not await page.locator('#ag-claim-amount').evaluate('(e)=>e.checkValidity()')
        await page.get_by_role('button',name='Routine Cardiology Checkup',exact=False).click()
        await page.locator('#ag-patient-age').fill('45.5')
        assert not await page.locator('#ag-patient-age').evaluate('(e)=>e.checkValidity()')
        checks.append('Blank money and fractional ages are rejected before submission')
        await page.get_by_role('button',name='Routine Cardiology Checkup',exact=False).click();result=await submit()
        async with page.expect_download() as pending:
            await page.get_by_role('button',name='Download investigation evidence',exact=True).click()
        download=await pending.value;await download.save_as(str(OUT/'private-investigation.json'))
        exported=json.loads((OUT/'private-investigation.json').read_text())
        assert exported['proof']['sha256']==result['proof']['sha256']
        checks.append('Downloaded investigation preserves the exact verified content digest')
        await page.set_viewport_size({'width':360,'height':800})
        await page.screenshot(path=str(OUT/'investigator-mobile.png'),full_page=True)
        assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        await page.get_by_role('tab',name='Research & Viva',exact=True).click()
        study=page.get_by_test_id('major-research-study');await expect(study).to_contain_text('675',timeout=15000)
        await expect(study).to_contain_text('275')
        assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        await page.screenshot(path=str(OUT/'research-mobile.png'),full_page=True)
        checks.append('Measured 675-case research results and complete investigator stay within 360px')
        assert not errors and not console_errors
        await browser.close()
    report={'recorded_utc':datetime.now(timezone.utc).isoformat(),'status':'passed','checks':checks,
        'page_errors':errors,'console_errors':console_errors,
        'fault_scope':'Delayed genuine response and tampered response were isolated to this browser context; no runtime evidence or model changed.',
        'source_sha256':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'frontend/src').rglob('*') if p.is_file()},
        'verifier_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (ROOT/'submission/results/major_browser_check.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'checks':len(checks),'page_errors':errors,'console_errors':console_errors}))


if __name__=='__main__':
    try:asyncio.run(main())
    except Exception as exc:
        OUT.mkdir(parents=True,exist_ok=True);(OUT/'private-error.log').write_text(traceback.format_exc())
        print(json.dumps({'status':'failed','error_type':type(exc).__name__,'private_log':'.build/major-project/browser/private-error.log'}));raise SystemExit(1)
