"""Real browser workflow on a disposable local account; isolated response-fault controls."""
import argparse,asyncio,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from playwright.async_api import async_playwright,expect

ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'.build/prevention-enhancement/browser';OUT.mkdir(parents=True,exist_ok=True)
CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe'


async def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--fixture',type=Path,required=True);args=parser.parse_args()
    fixture=json.loads(args.fixture.read_text());assert fixture['disposable']
    checks=[];page_errors=[];console_errors=[];controlled=False
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path=CHROME,headless=True,args=['--disable-gpu'])
        context=await browser.new_context(viewport={'width':1400,'height':1000});page=await context.new_page()
        page.on('pageerror',lambda error:page_errors.append(str(error)))
        page.on('console',lambda message:console_errors.append(message.text) if message.type=='error' and not controlled else None)
        await page.goto('http://127.0.0.1:3000/?tab=prevention',wait_until='networkidle')
        await expect(page.get_by_role('button',name='Screen and save review',exact=True)).to_be_disabled()
        await expect(page.get_by_text('Sign in through Auth / History',exact=False)).to_be_visible();checks.append('Unauthenticated import cannot submit or read private reviews')
        await page.get_by_role('tab',name='Auth / History',exact=True).click()
        await page.locator('#login-id').fill(fixture['usernames'][960]);await page.locator('#login-pwd').fill(fixture['password'])
        await page.get_by_role('button',name='🔑 Sign In',exact=True).click();await expect(page.get_by_role('button',name='Sign out',exact=True)).to_be_visible()
        await page.get_by_role('tab',name='Fraud Workbench',exact=True).click()
        await page.get_by_role('button',name='Load fabricated workflow example',exact=True).click()
        async with page.expect_response(lambda r:r.url.endswith('/api/prevention/runs') and r.request.method=='POST') as pending:
            await page.get_by_role('button',name='Screen and save review',exact=True).click()
        response=await pending.value;assert response.status==200;run=await response.json()
        assert run['report']['summary']['claims']==12 and run['report']['summary']['claims_with_alerts']==6 and run['report']['summary']['findings']==10
        table=page.get_by_role('table',name='Screened claims',exact=True);await expect(table.locator('tbody tr')).to_have_count(12)
        await expect(page.get_by_text('12 claims · 6 with alerts · 10 findings.',exact=True)).to_be_visible();checks.append('Twelve fabricated claims exercise all seven screening methods with exact expected alert counts')
        await page.get_by_role('button',name='EX-005',exact=True).click()
        selected=page.get_by_role('article',name='Selected review case',exact=True)
        await expect(selected.get_by_label('Next review state',exact=True)).to_be_visible()
        await expect(selected.get_by_text('Line total mismatch — high review signal',exact=True)).to_be_visible()
        async with page.expect_response(lambda r:r.url.endswith('/EX-005/investigate')) as pending:
            await selected.get_by_role('button',name='Run evidence agent',exact=True).click()
        agent=(await pending.value);assert agent.status==200
        await expect(selected.get_by_role('region',name='Evidence-verified investigation',exact=True)).to_be_visible()
        xai=selected.get_by_role('heading',name='TreeSHAP: model log-odds contributions',exact=True);await expect(xai).to_be_visible()
        evidence=selected.get_by_role('region',name='Evidence-verified investigation',exact=True)
        await expect(evidence.get_by_role('table').locator('tbody tr')).to_have_count(12)
        await expect(evidence).to_contain_text('threshold crossing reproduced');checks.append('Saved-case agent displays genuine model XAI, twelve contributions and actual verified candidate rechecks')
        await expect(selected.get_by_text('Outside the training range',exact=True)).to_be_visible()
        await page.screenshot(path=str(OUT/'desktop-evidence.png'),full_page=True)
        await selected.get_by_label('Next review state',exact=True).select_option('IN_REVIEW')
        await selected.get_by_role('textbox',name='Reviewer note',exact=True).fill('Checking original invoice quantities and policy schedule')
        await selected.get_by_role('button',name='Save reviewer action',exact=True).click()
        await expect(selected.get_by_text('State: in review · Version 2',exact=True)).to_be_visible()
        await selected.get_by_role('textbox',name='Reviewer note',exact=True).fill('Original invoice requested; case remains under review')
        await selected.get_by_role('button',name='Add note without changing state',exact=True).click()
        await expect(selected.get_by_text('State: in review · Version 3',exact=True)).to_be_visible()
        async with page.expect_download() as pending:await selected.get_by_role('button',name='Export case and audit timeline',exact=True).click()
        export=await pending.value;path=OUT/'private-case-export.json';await export.save_as(path)
        saved=json.loads(path.read_text());assert saved['review']['version']==3 and len(saved['review']['events'])==3 and saved['review']['events'][-1]['type']=='NOTE'
        checks.append('Reviewer notes and versioned state persist and export with the case audit timeline')
        await page.get_by_role('button',name='Load saved reviews',exact=True).click()
        await expect(page.get_by_role('combobox',name='Saved review run',exact=True)).to_be_visible()
        async with page.expect_response(lambda r:r.url.endswith('/api/prevention/runs') and r.request.method=='POST') as pending:
            await page.get_by_role('button',name='Rescreen saved claims with latest history',exact=True).click()
        latest=(await pending.value);assert latest.status==200;new_run=await latest.json();assert new_run['id']!=run['id']
        await expect(page.get_by_role('heading',name='Saved review run '+str(new_run['id']),exact=True)).to_be_visible()
        checks.append('Saved-run reload and explicit rescreen create a fresh evidence snapshot')
        await page.get_by_role('button',name='EX-001',exact=True).click();await expect(selected.get_by_label('Next review state',exact=True)).to_be_visible()
        await selected.get_by_role('button',name='Run evidence agent',exact=True).click()
        await expect(selected.get_by_text('No trained-model score was produced:',exact=False)).to_be_visible()
        checks.append('Missing demographic context remains explicitly operational-only')
        await page.set_viewport_size({'width':360,'height':900});await page.screenshot(path=str(OUT/'mobile-workbench.png'),full_page=True)
        assert await page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1')
        await expect(selected.get_by_role('button',name='Run evidence agent',exact=True)).to_be_visible()
        checks.append('360px workbench contains wide tables and exposes evidence/actions without page overflow')
        await page.set_viewport_size({'width':1400,'height':1000})
        assert not page_errors and not console_errors
        controlled=True
        reached=asyncio.Event();release=asyncio.Event()
        async def delayed(route):
            response=await route.fetch();reached.set();await release.wait()
            try:await route.fulfill(response=response)
            except Exception:pass  # Selection intentionally cancels this browser request.
        pattern='**/api/prevention/runs/*/claims/*/investigate'
        await page.route(pattern,delayed);await selected.get_by_role('button',name='Run evidence agent',exact=True).click();await asyncio.wait_for(reached.wait(),20)
        await page.get_by_role('button',name='EX-003',exact=True).click();release.set()
        await expect(selected.get_by_role('heading',name='Review EX-003',exact=True)).to_be_visible()
        await expect(selected.get_by_role('region',name='Operational agent result',exact=True)).to_have_count(0)
        await page.unroute(pattern,delayed);checks.append('Selecting another case cancels a late genuine agent response')
        async def tampered(route):
            response=await route.fetch();data=await response.json();data['recommendation']['route']='FORGED_REVIEW'
            await route.fulfill(response=response,json=data)
        await page.route(pattern,tampered);await selected.get_by_role('button',name='Run evidence agent',exact=True).click()
        await expect(page.get_by_role('alert')).to_contain_text('Evidence failed content or claim-binding checks')
        await expect(selected.get_by_role('region',name='Operational agent result',exact=True)).to_have_count(0)
        await page.unroute(pattern,tampered);checks.append('Tampered agent recommendations cannot display as verified results')
        await page.get_by_role('button',name='Sign out',exact=True).click()
        await expect(page.get_by_role('button',name='Screen and save review',exact=True)).to_be_disabled()
        await expect(page.get_by_role('textbox',name='Claim upload contents',exact=True)).to_have_value('')
        await expect(page.get_by_role('article',name='Selected review case',exact=True)).to_have_count(0)
        checks.append('Signing out clears uploaded and saved private claim context from the page')
        assert not page_errors
        await browser.close()
    source=[*list((ROOT/'frontend/src').rglob('*')),ROOT/'tests/web/verify_prevention_website.py']
    report={'recorded_utc':datetime.now(timezone.utc).isoformat(),'status':'passed','checks':checks,'page_errors':page_errors,'happy_path_console_errors':console_errors,
            'scope':'Fabricated browser workflow plus isolated delayed/tampered network controls. No clinical fraud accuracy inference.',
            'source_sha256':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source if p.is_file()}}
    (ROOT/'submission/results/prevention_browser_check.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':'passed','checks':len(checks),'page_errors':page_errors,'happy_path_console_errors':console_errors}))


if __name__=='__main__':asyncio.run(main())
