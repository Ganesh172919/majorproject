"""Real website exercises for complete review explanations, new pages and privacy/fault controls."""
import argparse
import asyncio
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from playwright.async_api import async_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / '.build/chat-decision-xai/browser'
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
TABS = ['home','guide','classical','dl','agentic','decision','public-case','prevention','intake','review-queue','lineage','documents','explorer','model-status','research','chat','auth','privacy']


async def main():
    # Evidence transport has a 20-second deadline; assertions must allow that
    # bounded operation to finish before inspecting its verified/error state.
    expect.set_options(timeout=20000)
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--fixture',type=Path,required=True);args=parser.parse_args()
    fixture=json.loads(args.fixture.read_text());assert fixture['disposable']
    OUT.mkdir(parents=True,exist_ok=True)
    checks=[];errors=[];console=[];controlled=False
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path=CHROME,headless=True,args=['--disable-gpu'])
        context=await browser.new_context(viewport={'width':1400,'height':1000})
        page=await context.new_page();page.set_default_timeout(30000)
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.on('console',lambda message:console.append(message.text) if message.type=='error' and not controlled else None)
        await page.goto('http://127.0.0.1:3000/?tab=explorer',wait_until='networkidle')
        await expect(page.get_by_role('button',name='Compare decision and model evidence',exact=True)).to_be_disabled()
        checks.append('Unauthenticated Evidence Explorer cannot run private tools')
        await page.get_by_role('tab',name='Auth / History',exact=True).click()
        await page.locator('#login-id').fill(fixture['usernames'][970]);await page.locator('#login-pwd').fill(fixture['password'])
        await page.get_by_role('button',name='🔑 Sign In',exact=True).click()
        await expect(page.get_by_role('button',name='Sign out',exact=True)).to_be_visible()
        for width in (1400,360):
            await page.set_viewport_size({'width':width,'height':1000})
            for tab in TABS:
                await page.goto('http://127.0.0.1:3000/?tab='+tab,wait_until='networkidle')
                await expect(page.locator('#panel-'+tab)).to_be_visible()
                assert await page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),(width,tab)
                assert not await page.get_by_text('This page could not be loaded',exact=False).count(),tab
        checks.append(f'All {len(TABS)} pages load at desktop and 360px without page overflow')
        await page.set_viewport_size({'width':1400,'height':1000})
        await page.goto('http://127.0.0.1:3000/?tab=model-status',wait_until='networkidle')
        await expect(page.get_by_role('heading',name='Model Status',exact=True)).to_be_visible()
        await expect(page.get_by_text('Listed with zero published prices',exact=True)).to_be_visible()
        await expect(page.get_by_text('Not listed in this observation',exact=True)).to_be_visible()
        await expect(page.get_by_text('Paid fallback: blocked.',exact=False)).to_be_visible()
        checks.append('Model Status distinguishes zero-price listings, missing listings and inference availability')
        await page.get_by_role('tab',name='Evidence Explorer',exact=True).click()
        async with page.expect_response(lambda r:r.url.endswith('/api/agentic/evidence')) as pending:
            await page.get_by_role('button',name='Compare decision and model evidence',exact=True).click()
        response=await pending.value;assert response.status==200
        packet=await response.json();assert packet['request_binding']['claim_sha256']==packet['evidence']['claim_sha256']
        review=page.get_by_role('region',name='Complete review explanation',exact=True)
        await expect(review.get_by_text('Policy arithmetic reproduced.',exact=True)).to_be_visible()
        await expect(review.get_by_role('region',name='Evidence-verified investigation',exact=True)).to_be_visible()
        await expect(review.get_by_role('region',name='Evidence-verified investigation',exact=True).get_by_role('table').locator('tbody tr')).to_have_count(12)
        await expect(review).to_contain_text('threshold crossing reproduced')
        await page.screenshot(path=str(OUT/'explorer-xai.png'),full_page=True)
        checks.append('Evidence Explorer reproduces policy arithmetic, binds the exact claim and displays all twelve SHAP groups plus actual rechecks')
        await page.locator('#explorer-json').fill('{"ClaimStatus":"Denied"}')
        await expect(review).to_have_count(0)
        await page.get_by_role('button',name='Compare decision and model evidence',exact=True).click()
        await expect(page.get_by_role('alert')).to_contain_text('identifiers and outcomes are rejected')
        checks.append('Edited claim invalidates previous results and leaked outcome input is rejected')
        await page.get_by_role('tab',name='Decision Model',exact=True).click()
        await page.get_by_role('button',name=re.compile('Routine General Practice')).click()
        await page.get_by_role('button',name=re.compile('Evaluate.*Decision|Evaluate Claim|Run Decision')).click()
        await expect(page.get_by_role('region',name='Complete review explanation')).to_contain_text('Policy arithmetic reproduced.')
        await expect(page.get_by_role('region',name='Evidence-verified investigation')).to_be_visible()
        checks.append('Decision Model automatically supplies separate policy reasoning and verified supporting model XAI')
        await page.get_by_role('tab',name='AI Assistant',exact=True).click()
        async with page.expect_response(lambda r:r.url.endswith('/api/chat')) as chat:
            await page.get_by_role('button',name=re.compile('Analyze BENCH-1002')).click()
        answer=await chat.value;assert answer.status==200;data=await answer.json()
        assert data['claim_analyzed'] and len(data['explanation_claim'])==10 and data['claim_context_source']=='saved_claim'
        assert 'decision_trace' in data['responses']['approach4']['decision_audit']
        await expect(page.get_by_role('region',name='Complete review explanation')).to_contain_text('Policy arithmetic reproduced.')
        await expect(page.get_by_role('region',name='Evidence-verified investigation')).to_be_visible()
        await page.screenshot(path=str(OUT/'chat-xai.png'),full_page=True)
        checks.append('Attached-claim chat carries actual audit data and complete request-bound XAI')
        await page.get_by_role('button',name='Open the fraud detection assistant',exact=True).click()
        await page.get_by_label('Assistant claim reference',exact=True).fill('BENCH-1002')
        await page.get_by_role('textbox',name='Message',exact=True).fill('Explain the measured claim evidence')
        await page.get_by_role('button',name='Send message',exact=True).click()
        await page.get_by_text('View claim audit and verified XAI',exact=True).wait_for()
        await page.get_by_text('View claim audit and verified XAI',exact=True).click()
        await expect(page.get_by_role('region',name='Evidence-verified investigation')).to_have_count(2)
        await page.get_by_role('button',name='Close the assistant',exact=True).click()
        checks.append('Floating assistant resolves an explicit benchmark and exposes its audit and XAI')
        assert not errors and not console,(errors,console)
        controlled=True
        await page.goto('http://127.0.0.1:3000/?tab=explorer',wait_until='networkidle')
        pattern='**/api/agentic/evidence'
        async def altered_binding(route):
            response=await route.fetch();data=await response.json();data['request_binding']['canonical_claim']='{}'
            await route.fulfill(response=response,json=data)
        await page.route(pattern,altered_binding)
        await page.get_by_role('button',name='Compare decision and model evidence',exact=True).click()
        await expect(page.get_by_role('alert')).to_contain_text('submitted-claim binding')
        await expect(page.get_by_role('region',name='Evidence-verified investigation')).to_have_count(0)
        await page.unroute(pattern,altered_binding)
        checks.append('Altered request-binding metadata cannot display as verified XAI')
        async def altered_policy(route):
            response=await route.fetch();data=await response.json();data['decision_audit']['decision_trace']['policy']['mean_score']+=.1
            await route.fulfill(response=response,json=data)
        await page.route('**/api/decision/custom',altered_policy)
        await page.get_by_role('button',name='Compare decision and model evidence',exact=True).click()
        await expect(page.get_by_role('alert')).to_contain_text('Decision response failed request binding or model/policy consistency checks')
        await expect(page.get_by_role('region',name='Complete review explanation')).to_have_count(0)
        await page.unroute('**/api/decision/custom',altered_policy)
        checks.append('Tampered decision arithmetic cannot display as a reproduced policy trace')
        await page.get_by_role('tab',name='AI Assistant',exact=True).click()
        async def delayed_chat(route):
            # Delay the earlier genuine response for the identical benchmark
            # request; this isolates late-delivery handling from shared quotas.
            await asyncio.sleep(.8);await route.fulfill(status=200,json=data)
        await page.route('**/api/chat',delayed_chat)
        await page.get_by_role('button',name=re.compile('Analyze BENCH-1002')).click()
        await page.get_by_role('button',name='Sign out',exact=True).click()
        await asyncio.sleep(1.2)
        await expect(page.get_by_role('region',name='Complete review explanation')).to_have_count(0)
        await expect(page.get_by_role('button',name='Sign out',exact=True)).to_have_count(0)
        checks.append('Logout cancels late claim chat and clears private explanation context')
        await page.screenshot(path=str(OUT/'logout-cleared.png'),full_page=True)
        assert not errors,errors
        await browser.close()
    source=[*list((ROOT/'frontend/src').rglob('*')),ROOT/'tests/web/verify_explanations_website.py']
    report={'recorded_utc':datetime.now(timezone.utc).isoformat(),'status':'passed','checks':checks,
        'page_errors':errors,'happy_path_console_errors':console,
        'scope':'Fabricated software controls and existing synthetic benchmark claims; not independent clinical accuracy.',
        'source_sha256':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source if p.is_file()}}
    (ROOT/'submission/results/explanation_browser_check.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':'passed','checks':len(checks),'page_errors':errors,'happy_path_console_errors':console}))


if __name__=='__main__':asyncio.run(main())
