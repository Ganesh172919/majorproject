"""Local document, current queue and saved-evidence browser workflow; fictional inputs only."""
import argparse,asyncio,hashlib,json,re,secrets,subprocess
from pathlib import Path
from datetime import datetime,timezone
from playwright.async_api import async_playwright,expect

ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'.build/review-operations/browser'
CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe'


async def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--fixture',type=Path,required=True);args=parser.parse_args()
    fixture=json.loads(args.fixture.read_text());assert fixture['disposable'];OUT.mkdir(parents=True,exist_ok=True)
    prefix='WEB-'+secrets.token_hex(4).upper()
    subprocess.run(['node','tests/web/create_operations_fixture.mjs',str(OUT),prefix],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    checks=[];errors=[];console=[];controlled=False;expect.set_options(timeout=20000)
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path=CHROME,headless=True,args=['--disable-gpu'])
        context=await browser.new_context(viewport={'width':1400,'height':1000});page=await context.new_page()
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.on('console',lambda message:console.append(message.text) if message.type=='error' and not controlled else None)
        await page.goto('http://127.0.0.1:3000/?tab=documents',wait_until='networkidle')
        await expect(page.get_by_role('button',name='Inspect document locally',exact=True)).to_be_disabled()
        await page.get_by_role('tab',name='Review Queue',exact=True).click()
        await expect(page.get_by_text("Sign in through Auth / History to see your account's review queue.",exact=True)).to_be_visible()
        checks.append('Both new pages gate private operations before sign-in')
        await page.get_by_role('tab',name='Auth / History',exact=True).click()
        await page.locator('#login-id').fill(fixture['usernames'][984]);await page.locator('#login-pwd').fill(fixture['password'])
        await page.get_by_role('button',name='🔑 Sign In',exact=True).click();await expect(page.get_by_role('button',name='Sign out',exact=True)).to_be_visible()
        await page.get_by_role('tab',name='Document Checks',exact=True).click()
        file=page.get_by_label('Document file',exact=True);button=page.get_by_role('button',name='Inspect document locally',exact=True)
        await file.set_input_files(str(OUT/'invoice-exact.pdf'))
        await page.get_by_label('Document claim reference',exact=True).fill(prefix)
        await page.get_by_label('Expected document amount',exact=True).fill('1000.00')
        await button.click();report=page.get_by_role('article',name='Local document evidence',exact=True)
        await expect(report.get_by_role('heading',name='Expected amount comparison: NOT_ASSESSED',exact=True)).to_be_visible()
        await expect(report).to_contain_text('Retention: nothing')
        await expect(report).to_contain_text('Trained-model score: not produced')
        checks.append('Default document inspection does not guess currency, store fingerprints or produce a model score')
        await page.get_by_role('checkbox',name='I confirm this document prints amounts in INR',exact=True).check()
        await page.get_by_role('checkbox',name='Remember account fingerprint metadata for later duplicate checks',exact=True).check()
        async with page.expect_response(lambda r:r.url.endswith('/api/documents/inspect')) as pending:await button.click()
        genuine=await (await pending.value).json()
        await expect(report.get_by_role('heading',name='Expected amount comparison: MATCH',exact=True)).to_be_visible()
        await expect(report.get_by_role('heading',name='Exact line arithmetic: MATCH',exact=True)).to_be_visible()
        await button.click();await expect(report).to_contain_text('identical bytes')
        checks.append('Exact INR and line arithmetic are shown with optional same-account duplicate history')
        await page.get_by_label('Expected document amount',exact=True).fill('999.99');await expect(report).to_have_count(0)
        await button.click();await expect(report.get_by_role('heading',name='Expected amount comparison: MISMATCH',exact=True)).to_be_visible()
        await expect(report).to_contain_text('difference ₹0.01')
        checks.append('A one-paise discrepancy remains visible and editing options removes the old report')
        await page.get_by_label('Expected document amount',exact=True).fill('1000.00');await file.set_input_files(str(OUT/'invoice-gap.pdf'));await button.click()
        await expect(report.get_by_role('heading',name='Exact line arithmetic: MISMATCH',exact=True)).to_be_visible()
        await expect(report).to_contain_text('Legacy check permits 1%')
        await page.screenshot(path=str(OUT/'document-exact-arithmetic.png'),full_page=True)
        checks.append('Document reasoning exposes exact arithmetic separately from the inherited tolerance')
        await file.set_input_files(str(OUT/'image-only.png'));await button.click()
        await expect(report).to_contain_text('MANUAL READING REQUIRED')
        await expect(report.get_by_role('heading',name='Expected amount comparison: NOT_ASSESSED',exact=True)).to_be_visible()
        checks.append('Image-only input requests human reading and leaves missing totals unassessed')
        def claim(ref,**changes):return {'claim_ref':prefix+'-'+ref,'member_ref':prefix+'-MEM','provider_ref':prefix+'-HOSP',
            'claim_type':'Outpatient','service_start':'2024-03-15','service_end':'2024-03-15','amount_inr':'1000.00',**changes}
        claims=[claim('A',invoice_ref=prefix+'-INV'),claim('B',invoice_ref=prefix+'-INV'),claim('C',amount_inr='830000.00',
            invoice_total_inr='800000.00',claim_type='Inpatient',model_context={'age':45,'gender':'F','annual_income_inr':'830000.00',
                'marital_status':'Married','employment_status':'Employed','provider_specialty':'Orthopedics','submission_method':'Online'})]
        response=await context.request.post('http://127.0.0.1:3000/api/prevention/runs',data={'records':claims,'request_key':'web-'+secrets.token_hex(16),'include_history':True})
        assert response.status==200
        await page.get_by_role('tab',name='Review Queue',exact=True).click()
        await page.get_by_label('Search queue references',exact=True).fill(prefix)
        table=page.get_by_role('table',name='Latest claim review queue',exact=True)
        await expect(table.locator('tbody tr')).to_have_count(3)
        await page.get_by_role('link',name=prefix+'-C',exact=True).click()
        selected=page.get_by_role('article',name='Selected review case',exact=True)
        await expect(selected.get_by_role('heading',name='Review '+prefix+'-C',exact=True)).to_be_visible()
        await selected.get_by_role('button',name='Run evidence agent',exact=True).click()
        evidence=selected.get_by_role('region',name='Evidence-verified investigation',exact=True)
        await expect(evidence).to_be_visible();await expect(evidence.get_by_role('table').locator('tbody tr')).to_have_count(12)
        await expect(evidence).to_contain_text('threshold crossing reproduced')
        checks.append('Queue deep links open the exact saved case and execute real XAI and verified candidate rechecks')
        await selected.get_by_label('Next review state',exact=True).select_option('IN_REVIEW')
        await selected.get_by_role('textbox',name='Reviewer note',exact=True).fill('Original source invoice requested in a fictional browser control')
        await selected.get_by_role('button',name='Save reviewer action',exact=True).click()
        await expect(selected).to_contain_text('State: in review · Version 2')
        await page.get_by_role('tab',name='Review Queue',exact=True).click()
        await page.get_by_label('Search queue references',exact=True).fill(prefix)
        await page.get_by_label('Queue review status',exact=True).select_option('IN_REVIEW')
        await expect(table.locator('tbody tr')).to_have_count(1);await expect(table).to_contain_text(prefix+'-C')
        await page.screenshot(path=str(OUT/'queue-review-state.png'),full_page=True)
        async with page.expect_download() as download:await page.get_by_role('button',name='Export this queue page privately',exact=True).click()
        target=OUT/'queue-page-export.json';await (await download.value).save_as(str(target))
        assert len(json.loads(target.read_text())['items'])==1
        checks.append('Versioned reviewer updates reappear in filtered queue state and a page-scoped private export')
        for tab in ('documents','review-queue'):
            await page.set_viewport_size({'width':360,'height':900});await page.goto('http://127.0.0.1:3000/?tab='+tab,wait_until='networkidle')
            assert await page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),tab
            await page.screenshot(path=str(OUT/('mobile-'+tab+'.png')),full_page=True)
        checks.append('Both new pages contain their tables, inputs and controls at 360px')
        assert not errors and not console,(errors,console);controlled=True
        await page.set_viewport_size({'width':1400,'height':1000});await page.get_by_role('tab',name='Document Checks',exact=True).click()
        await page.get_by_label('Document file',exact=True).set_input_files(str(OUT/'invoice-exact.pdf'))
        await page.get_by_label('Document claim reference',exact=True).fill(prefix)
        await page.get_by_label('Expected document amount',exact=True).fill('1000.00')
        await page.get_by_role('checkbox',name='I confirm this document prints amounts in INR',exact=True).check()
        await page.get_by_role('checkbox',name='Remember account fingerprint metadata for later duplicate checks',exact=True).check()
        async with page.expect_response(lambda response:response.url.endswith('/api/documents/inspect')) as refreshed:
            await page.get_by_role('button',name='Inspect document locally',exact=True).click()
        refreshed_response=await refreshed.value
        if refreshed_response.status!=200:
            (OUT/'post-mobile-upload-error.json').write_text(json.dumps({'status':refreshed_response.status,'body':await refreshed_response.json()}))
        assert refreshed_response.status==200
        genuine=await refreshed_response.json()
        await expect(report).to_be_visible()
        async def tamper(route):
            data=json.loads(json.dumps(genuine));data['amount_comparison']['status']='FORGED_MATCH'
            await route.fulfill(status=200,json=data)
        await page.route('**/api/documents/inspect',tamper);await page.get_by_role('button',name='Inspect document locally',exact=True).click()
        await expect(page.get_by_role('alert')).to_contain_text('file or request binding')
        await expect(report).to_have_count(0);await page.unroute('**/api/documents/inspect',tamper)
        checks.append('Tampered document evidence cannot display as a verified report')
        async def delayed(route):await asyncio.sleep(.8);await route.fulfill(status=200,json=genuine)
        await page.route('**/api/documents/inspect',delayed);await page.get_by_role('button',name='Inspect document locally',exact=True).click()
        await page.get_by_role('button',name='Sign out',exact=True).click();await asyncio.sleep(1.2)
        await expect(report).to_have_count(0);await expect(page.get_by_label('Document claim reference',exact=True)).to_have_value('')
        await expect(page.get_by_role('button',name='Inspect document locally',exact=True)).to_be_disabled()
        checks.append('Logout clears private document context and rejects an earlier genuine delayed report')
        assert not errors,errors;await browser.close()
    source=[*list((ROOT/'frontend/src').rglob('*')),ROOT/'tests/web/verify_review_operations_website.py',ROOT/'tests/web/create_operations_fixture.mjs']
    report={'recorded_utc':datetime.now(timezone.utc).isoformat(),'status':'passed','checks':checks,'page_errors':errors,'happy_path_console_errors':console,
        'scope':'Fictional document/claim controls and isolated altered/delayed responses, not real-world fraud accuracy.',
        'source_sha256':{path.relative_to(ROOT).as_posix():hashlib.sha256(path.read_bytes()).hexdigest() for path in source if path.is_file()}}
    (ROOT/'submission/results/review_operations_browser_check.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':'passed','checks':len(checks),'page_errors':errors,'happy_path_console_errors':console}))


if __name__=='__main__':asyncio.run(main())
