"""Fictional amendment workflow through the real website, including saved-case AI."""
import argparse,asyncio,hashlib,json,secrets
from datetime import datetime,timezone
from pathlib import Path
from playwright.async_api import async_playwright,expect

ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'.build/claim-lineage/browser'
CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe'

async def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--fixture',type=Path,required=True);args=parser.parse_args()
    fixture=json.loads(args.fixture.read_text());assert fixture['disposable'];OUT.mkdir(parents=True,exist_ok=True)
    prefix='LINEAGE-WEB-'+secrets.token_hex(4).upper();checks=[];errors=[];console=[];controlled=False
    profile=dict(age=45,gender='F',annual_income_inr='830000.00',marital_status='Married',employment_status='Employed',provider_specialty='Orthopedics',submission_method='Online')
    a=dict(claim_ref=prefix+'-A',member_ref=prefix+'-M',provider_ref=prefix+'-P',amount_inr='830000.00',
        service_start='2024-03-15',service_end='2024-03-15',claim_type='Inpatient',model_context=profile)
    b={**a,'claim_ref':prefix+'-B','replaces_claim_ref':a['claim_ref'],'amount_inr':'820000.01'}
    c={**b,'claim_ref':prefix+'-C','replaces_claim_ref':b['claim_ref'],'amount_inr':'810000.00'}
    expect.set_options(timeout=20000)
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path=CHROME,headless=True,args=['--disable-gpu'])
        context=await browser.new_context(viewport={'width':1400,'height':1000});page=await context.new_page()
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.on('console',lambda message:console.append(message.text) if message.type=='error' and not controlled else None)
        await page.goto('http://127.0.0.1:3000/?tab=lineage',wait_until='networkidle')
        await page.get_by_label('Lineage claim reference',exact=True).fill('FICTIONAL')
        await expect(page.get_by_role('button',name='Inspect claim lineage',exact=True)).to_be_disabled()
        checks.append('Anonymous lineage page renders safely and cannot inspect private references')
        await page.get_by_role('tab',name='Auth / History',exact=True).click()
        await page.locator('#login-id').fill(fixture['usernames'][968]);await page.locator('#login-pwd').fill(fixture['password'])
        await page.get_by_role('button',name='🔑 Sign In',exact=True).click();await expect(page.get_by_role('button',name='Sign out',exact=True)).to_be_visible()
        await page.get_by_role('tab',name='Fraud Workbench',exact=True).click()
        saved=[]
        for record in (a,b,c):
            await page.get_by_role('textbox',name='Claim upload contents',exact=True).fill(json.dumps([record]))
            async with page.expect_response(lambda r:r.url.endswith('/api/prevention/runs') and r.request.method=='POST') as response:
                await page.get_by_role('button',name='Screen and save review',exact=True).click()
            result=await response.value;assert result.status==200;saved.append(await result.json())
            await expect(page.get_by_role('heading',name='Saved review run '+str(saved[-1]['id']),exact=True)).to_be_visible()
        checks.append('Three sequential original/amendment records save through the real workbench without overwriting snapshots')
        await page.get_by_role('tab',name='Claim Lineage',exact=True).click()
        await page.get_by_label('Lineage claim reference',exact=True).fill(b['claim_ref'].lower())
        async with page.expect_response(lambda r:r.url.endswith('/lineage')) as response:
            await page.get_by_role('button',name='Inspect claim lineage',exact=True).click()
        genuine=await (await response.value).json();report=page.get_by_role('article',name='Verified claim lineage',exact=True)
        await expect(report).to_be_visible();table=report.get_by_role('table',name='Claim amendment timeline',exact=True)
        await expect(table.locator('tbody tr')).to_have_count(3)
        await expect(report.get_by_role('heading',name='Current version: '+c['claim_ref'],exact=True)).to_be_visible()
        await expect(table).to_contain_text('-₹9,999.99');await expect(table).to_contain_text('-₹10,000.01')
        checks.append('Lineage normalizes its requested reference, verifies three versions and displays exact reduction amounts')
        async with page.expect_download() as pending:await page.get_by_role('button',name='Export private lineage',exact=True).click()
        target=OUT/'private-lineage.json';await (await pending.value).save_as(str(target))
        assert json.loads(target.read_text())==genuine
        await page.screenshot(path=str(OUT/'desktop-lineage.png'),full_page=True)
        await page.set_viewport_size({'width':360,'height':900})
        assert await page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1')
        await page.screenshot(path=str(OUT/'mobile-lineage.png'),full_page=True);await page.set_viewport_size({'width':1400,'height':1000})
        checks.append('Private lineage export matches the verified report and the timeline fits at 360px')
        await report.get_by_role('link',name='Open '+a['claim_ref']+' saved case',exact=True).click()
        selected=page.get_by_role('article',name='Selected review case',exact=True)
        await expect(selected.get_by_role('heading',name='Review '+a['claim_ref'],exact=True)).to_be_visible()
        await expect(selected).to_contain_text('Historical evidence: this claim was replaced by')
        await expect(selected.get_by_role('button',name='Run evidence agent',exact=True)).to_be_disabled()
        checks.append('Historical saved case remains readable and its new investigation control is disabled')
        await selected.get_by_role('link',name='Inspect claim lineage and current version',exact=True).click()
        await expect(report).to_be_visible();await report.get_by_role('link',name='Open '+c['claim_ref']+' saved case',exact=True).click()
        await expect(selected.get_by_role('heading',name='Review '+c['claim_ref'],exact=True)).to_be_visible()
        await selected.get_by_role('button',name='Run evidence agent',exact=True).click()
        evidence=selected.get_by_role('region',name='Evidence-verified investigation',exact=True)
        await expect(evidence).to_be_visible();await expect(evidence.get_by_role('table').locator('tbody tr')).to_have_count(12)
        await expect(evidence).to_contain_text('threshold crossing reproduced')
        await expect(selected).to_contain_text('active claim recheck: VERIFIED')
        await expect(selected).to_contain_text('5/5 tool calls')
        checks.append('Current version executes genuine model XAI, two reproduced crossings and the final owner-context recheck')
        assert not errors and not console,(errors,console);controlled=True
        await page.goto('http://127.0.0.1:3000/?tab=lineage',wait_until='networkidle')
        input_=page.get_by_label('Lineage claim reference',exact=True);button=page.get_by_role('button',name='Inspect claim lineage',exact=True)
        await input_.fill(b['claim_ref'])
        async def tamper(route):
            altered=json.loads(json.dumps(genuine));altered['current_claim_ref']='FORGED-CURRENT'
            await route.fulfill(status=200,json=altered)
        await page.route('**/api/prevention/claims/*/lineage',tamper);await button.click()
        await expect(page.get_by_role('alert')).to_contain_text('Lineage failed content');await expect(report).to_have_count(0)
        await page.unroute('**/api/prevention/claims/*/lineage',tamper)
        checks.append('An altered current-version response cannot display as verified lineage')
        async def delayed(route):
            await asyncio.sleep(.8)
            try:await route.fulfill(status=200,json=genuine)
            except Exception:pass  # Input change/logout intentionally aborts the pending browser request.
        await page.route('**/api/prevention/claims/*/lineage',delayed);await button.click();await input_.fill('OTHER-FICTIONAL')
        await asyncio.sleep(1.1);await expect(report).to_have_count(0)
        checks.append('Changing a reference invalidates a delayed genuine response for the earlier claim')
        await input_.fill(b['claim_ref']);await button.click();await page.get_by_role('button',name='Sign out',exact=True).click()
        await asyncio.sleep(1.1);await expect(report).to_have_count(0);await expect(button).to_be_disabled();await expect(input_).to_have_value('')
        checks.append('Logout clears private lineage and rejects a delayed authenticated response')
        assert not errors,errors;await browser.close()
    source=[*list((ROOT/'frontend/src').rglob('*')),ROOT/'tests/web/verify_claim_lineage_website.py']
    report={'recorded_utc':datetime.now(timezone.utc).isoformat(),'status':'passed','checks':checks,'page_errors':errors,'happy_path_console_errors':console,
        'scope':'Fictional software workflow and deliberate delayed/altered response controls, not a fraud-accuracy study.',
        'source_sha256':{path.relative_to(ROOT).as_posix():hashlib.sha256(path.read_bytes()).hexdigest() for path in source if path.is_file()}}
    (ROOT/'submission/results/claim_lineage_browser_check.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':'passed','checks':len(checks),'page_errors':errors,'happy_path_console_errors':console}))

if __name__=='__main__':asyncio.run(main())
