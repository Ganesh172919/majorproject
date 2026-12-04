"""Genuine public-source contract checks and matched fictional decision evidence."""
import argparse,asyncio,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from playwright.async_api import async_playwright,expect
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'.build/decision-public-case/browser'
CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe'

async def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--fixture',type=Path,required=True);args=parser.parse_args()
    fixture=json.loads(args.fixture.read_text());assert fixture['disposable'];OUT.mkdir(parents=True,exist_ok=True)
    checks=[];errors=[];console=[];expected_errors=[];controlled=False
    expect.set_options(timeout=25000)
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path=CHROME,headless=True,args=['--disable-gpu'])
        context=await browser.new_context(viewport={'width':1400,'height':1000});page=await context.new_page()
        page.on('pageerror',lambda error:errors.append(str(error)))
        def log(message):
            if message.type=='error':
                (expected_errors if controlled or '422' in message.text else console).append(message.text)
        page.on('console',log)
        await page.goto('http://127.0.0.1:3000/?tab=public-case',wait_until='networkidle')
        await expect(page.get_by_role('button',name='Check missing-evidence handling',exact=True)).to_be_disabled()
        await expect(page.get_by_role('region',name='Public source',exact=True)).to_contain_text('not a single claim amount')
        await expect(page.get_by_role('region',name='Model eligibility',exact=True)).to_contain_text('No model score')
        checks.append('Real official source is attributed and aggregate/provider/publication facts are excluded from patient features; anonymous checks are gated')
        await page.get_by_role('tab',name='Auth / History',exact=True).click()
        await page.locator('#login-id').fill(fixture['usernames'][972]);await page.locator('#login-pwd').fill(fixture['password'])
        await page.get_by_role('button',name='🔑 Sign In',exact=True).click();await expect(page.get_by_role('button',name='Sign out',exact=True)).to_be_visible()
        await page.get_by_role('tab',name='Evidence Explorer',exact=True).click()
        editor=page.locator('#explorer-json');partial=json.loads(await editor.input_value());del partial['Cluster']
        await editor.fill(json.dumps(partial));await page.get_by_role('button',name='Compare decision and model evidence',exact=True).click()
        await expect(page.get_by_role('alert')).to_contain_text('explicit historical Cluster')
        await expect(page.get_by_role('region',name='Complete review explanation')).to_have_count(0)
        checks.append('Evidence Explorer rejects an omitted historical cohort instead of silently supplying zero')
        await page.get_by_role('tab',name='Public Case Audit',exact=True).click()
        await page.get_by_role('button',name='Check missing-evidence handling',exact=True).click()
        await expect(page.get_by_text('All six method families rejected missing claim evidence. No fraud score was produced.',exact=True)).to_be_visible()
        table=page.get_by_role('table',name='Observed method eligibility',exact=True)
        await expect(table.locator('tbody tr')).to_have_count(6)
        assert (await table.inner_text()).count('422')==6
        checks.append('All six actual local method-family routes reject incomplete public-source context with missing-field responses and no score')
        async with page.expect_download() as pending:await page.get_by_role('button',name='Export observed contract results',exact=True).click()
        download=await pending.value;export=json.loads(Path(await download.path()).read_text())
        assert export['patient_claim'] is None and len(export['observations'])==6 and all(row['verified'] for row in export['observations'])
        checks.append('Export contains exactly observed contract checks, dated source and explicit absence of a patient claim')
        await page.set_viewport_size({'width':360,'height':900});assert await page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1')
        await page.screenshot(path=str(OUT/'public-case-mobile.png'),full_page=True);await page.set_viewport_size({'width':1400,'height':1000})
        checks.append('Public-case evidence, provenance and method table stay within the page at 360px')
        await page.get_by_role('tab',name='Decision Model',exact=True).click()
        await expect(page.locator('#dec-marital')).to_be_visible();await expect(page.locator('#dec-employment')).to_be_visible()
        await page.get_by_role('button',name='🚨 High-Risk Inpatient (₹31,95,500.00)',exact=True).click()
        async with page.expect_response(lambda response:response.url.endswith('/api/decision/custom')) as pending:
            await page.get_by_role('button',name='⚖️ Evaluate with Decision Model',exact=True).click()
        response=await pending.value;assert response.status==200;quick=await response.json()
        await expect(page.get_by_role('region',name='Historical model sensitivity',exact=True).locator('tbody tr')).to_have_count(13)
        explanation=page.get_by_role('region',name='Complete review explanation',exact=True)
        await expect(explanation).to_contain_text('Policy arithmetic reproduced')
        await expect(explanation.get_by_role('region',name='Evidence-verified investigation',exact=True)).to_be_visible()
        checks.append('Genuine quick-scope decision binds all explicit inputs, displays thirteen sensitivity groups and reproduces separate intake model evidence')
        await page.locator('#dec-scope').select_option('investigation');await page.locator('#dec-focus').select_option('disagreement')
        async with page.expect_response(lambda response:response.url.endswith('/api/decision/custom')) as pending:
            await page.get_by_role('button',name='⚖️ Evaluate with Decision Model',exact=True).click()
        response=await pending.value
        assert response.status==200;expanded=await response.json()
        await expect(page.get_by_role('region',name='Expanded method evidence',exact=True).get_by_role('table').locator('tbody tr')).to_have_count(5)
        await expect(page.get_by_role('region',name='Expanded method evidence',exact=True)).to_contain_text('Normalized reconstruction error; not fraud probability')
        assert all(row['probability']==quick['ml_evaluations'][name]['probability'] for name,row in expanded['ml_evaluations'].items())
        checks.append('Full-scope decision displays all five measured DL results with distinct anomaly semantics and retains the same six historical scores')
        await page.screenshot(path=str(OUT/'expanded-decision.png'),full_page=True)
        controlled=True
        async def wrong_request(route):await route.fulfill(status=200,json=quick)
        await page.route('**/api/decision/custom',wrong_request)
        await page.locator('#dec-patient-age').fill('69')
        await page.get_by_role('button',name='⚖️ Evaluate with Decision Model',exact=True).click()
        await expect(page.get_by_role('alert')).to_contain_text('Decision response failed request binding')
        await expect(page.get_by_role('region',name='Historical model sensitivity',exact=True)).to_have_count(0)
        await expect(page.get_by_role('region',name='Complete review explanation',exact=True)).to_have_count(0)
        checks.append('An unchanged genuine packet from another request cannot display any recommendation, sensitivity or supporting explanation')
        await page.unroute('**/api/decision/custom',wrong_request)
        async def tamper(route):
            data=json.loads(json.dumps(expanded));data['ml_evaluations']['RandomForest']['probability']=.99
            await route.fulfill(status=200,json=data)
        await page.locator('#dec-patient-age').fill('68');await page.route('**/api/decision/custom',tamper)
        await page.get_by_role('button',name='⚖️ Evaluate with Decision Model',exact=True).click()
        await expect(page.get_by_role('alert')).to_contain_text('model/policy consistency')
        await expect(page.get_by_role('region',name='Expanded method evidence',exact=True)).to_have_count(0)
        checks.append('Model-score substitution is rejected before any expanded evidence or recommendation is rendered')
        await page.unroute('**/api/decision/custom',tamper)
        await page.get_by_role('tab',name='Public Case Audit',exact=True).click()
        async def delayed(route):
            await asyncio.sleep(.8);await route.fulfill(status=422,json={'detail':[{'type':'missing','loc':['body','ClaimAmount']}]})
        await page.route('**/api/ml/compare',delayed)
        await page.get_by_role('button',name='Check missing-evidence handling',exact=True).click()
        await page.get_by_role('button',name='Sign out',exact=True).click();await asyncio.sleep(1)
        await expect(page.get_by_role('button',name='Check missing-evidence handling',exact=True)).to_be_disabled()
        await expect(page.get_by_role('button',name='Export observed contract results',exact=True)).to_have_count(0)
        checks.append('Sign-out aborts in-flight checks and clears prior account observations')
        assert not errors and not console,(errors,console);await browser.close()
    source=[p for p in (ROOT/'frontend/src').rglob('*') if p.is_file()]+[Path(__file__)]
    report={'recorded_utc':datetime.now(timezone.utc).isoformat(),'status':'passed','checks':checks,'page_errors':errors,
      'happy_path_console_errors':console,'expected_validation_or_fault_console_messages':len(expected_errors),
      'scope':'One actual public source with no patient feature vector; genuine local contract rejection, real fictional-control inference, and labelled response-fault controls. No external fraud accuracy.',
      'source_sha256':{path.relative_to(ROOT).as_posix():hashlib.sha256(path.read_bytes()).hexdigest() for path in source}}
    (ROOT/'submission/results/decision_public_case_browser_check.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':'passed','checks':len(checks),'page_errors':errors,'happy_path_console_errors':console}))
if __name__=='__main__':asyncio.run(main())
