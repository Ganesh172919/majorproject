"""Real form, saved-case model and complete sensitivity UI; fictional controls only."""
import argparse,asyncio,hashlib,json,secrets
from datetime import datetime,timezone
from pathlib import Path
from playwright.async_api import async_playwright,expect
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'.build/intake-xai/browser'
CHROME=r'C:\Program Files\Google\Chrome\Application\chrome.exe'

async def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--fixture',type=Path,required=True);args=parser.parse_args()
    fixture=json.loads(args.fixture.read_text());assert fixture['disposable'];OUT.mkdir(parents=True,exist_ok=True)
    prefix='INTAKE-WEB-'+secrets.token_hex(4).upper();checks=[];errors=[];console=[];posts=[];controlled=False
    expect.set_options(timeout=25000)
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path=CHROME,headless=True,args=['--disable-gpu'])
        context=await browser.new_context(viewport={'width':1400,'height':1000});page=await context.new_page()
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.on('console',lambda message:console.append(message.text) if message.type=='error' and not controlled else None)
        page.on('request',lambda request:posts.append(request.url) if request.method=='POST' and '/api/prevention/runs' in request.url else None)
        await page.goto('http://127.0.0.1:3000/?tab=intake',wait_until='networkidle')
        await page.get_by_role('button',name='Load fictional intake example',exact=True).click()
        await expect(page.get_by_role('button',name='Screen and save intake',exact=True)).to_be_disabled()
        checks.append('Anonymous intake renders safely and cannot save a private case')
        await page.get_by_role('tab',name='Auth / History',exact=True).click()
        await page.locator('#login-id').fill(fixture['usernames'][966]);await page.locator('#login-pwd').fill(fixture['password'])
        await page.get_by_role('button',name='🔑 Sign In',exact=True).click();await expect(page.get_by_role('button',name='Sign out',exact=True)).to_be_visible()
        await page.get_by_role('tab',name='Claim Intake',exact=True).click()
        await expect(page.get_by_label('Claim reference',exact=True)).to_have_value('')
        await expect(page.get_by_role('checkbox',name='Supply all model context fields explicitly',exact=True)).not_to_be_checked()
        await page.get_by_role('button',name='Load fictional intake example',exact=True).click()
        await page.get_by_label('Claim reference',exact=True).fill(prefix+'-A')
        await page.get_by_role('button',name='Validate intake locally',exact=True).click()
        validation=page.get_by_role('article',name='Local intake validation',exact=True)
        await expect(validation).to_contain_text('800000.00');await expect(validation).to_contain_text('Line sum differs')
        assert not posts
        checks.append('Local validation preserves the exact mismatched line sum without calling a service or model')
        await page.get_by_label('Claim amount in INR',exact=True).fill('830000.001')
        await expect(validation).to_have_count(0);await page.get_by_role('button',name='Validate intake locally',exact=True).click()
        await expect(page.get_by_role('alert')).to_contain_text('at most two decimals');assert not posts
        await page.get_by_label('Claim amount in INR',exact=True).fill('830000.00')
        await page.get_by_role('checkbox',name='I confirm the source amounts are in INR',exact=True).uncheck()
        await page.get_by_role('button',name='Validate intake locally',exact=True).click()
        await expect(page.get_by_role('alert')).to_contain_text('Confirm');assert not posts
        await page.get_by_role('checkbox',name='I confirm the source amounts are in INR',exact=True).check()
        checks.append('Sub-paise money and undeclared currency are rejected before submission, and edits clear old validation')
        async def save():
            async with page.expect_response(lambda response:response.url.endswith('/api/prevention/runs') and response.request.method=='POST') as pending:
                await page.get_by_role('button',name='Screen and save intake',exact=True).click()
            response=await pending.value;assert response.status==200
            return response.request.post_data_json,await response.json()
        request,genuine=await save();saved=page.get_by_role('article',name='Saved intake review',exact=True)
        await expect(saved).to_be_visible();assert request['records'][0]['amount_inr']=='830000.00'
        assert len(request['records'][0]['model_context'])==7 and genuine['records']==request['records']
        assert {row['code'] for row in genuine['report']['records'][0]['findings']}=={'LINE_TOTAL_MISMATCH','OVER_INVOICE','OUTSIDE_COVERAGE_DATES'}
        retry,replayed=await save();assert retry['request_key']==request['request_key'] and replayed['id']==genuine['id']
        checks.append('The actual server binds exact normalized form evidence, returns three expected checks and replays unchanged submissions idempotently')
        await saved.get_by_role('link',name='Open saved intake review and AI evidence',exact=True).click()
        selected=page.get_by_role('article',name='Selected review case',exact=True)
        await expect(selected.get_by_role('heading',name='Review '+prefix+'-A',exact=True)).to_be_visible()
        await selected.get_by_role('button',name='Run evidence agent',exact=True).click()
        investigation=selected.get_by_role('region',name='Evidence-verified investigation',exact=True)
        await expect(investigation).to_be_visible();await expect(investigation.get_by_role('table').locator('tbody tr')).to_have_count(12)
        await expect(investigation).to_contain_text('threshold crossing reproduced');await expect(selected).to_contain_text('active claim recheck: VERIFIED')
        checks.append('Saved form evidence executes real intake-model XAI, twelve groups, reproduced crossings and the final amendment-state guard')
        await page.get_by_role('tab',name='Claim Intake',exact=True).click();await page.get_by_role('button',name='Load fictional intake example',exact=True).click()
        await page.get_by_label('Claim reference',exact=True).fill(prefix+'-B')
        await page.get_by_role('checkbox',name='Supply all model context fields explicitly',exact=True).uncheck()
        operational,packet=await save();assert operational['records'][0]['model_context'] is None
        await saved.get_by_role('link',name='Open saved intake review and AI evidence',exact=True).click()
        await expect(selected.get_by_role('heading',name='Review '+prefix+'-B',exact=True)).to_be_visible()
        await selected.get_by_role('button',name='Run evidence agent',exact=True).click()
        await expect(selected.get_by_role('region',name='Operational agent result',exact=True)).to_contain_text('No trained-model score was produced')
        checks.append('Missing optional model context remains operational-only without guessed demographics or scores')
        await page.get_by_role('tab',name='Claim Intake',exact=True).click();await page.get_by_role('button',name='Load fictional intake example',exact=True).click()
        await page.set_viewport_size({'width':360,'height':900});assert await page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1')
        await page.screenshot(path=str(OUT/'mobile-intake.png'),full_page=True)
        await page.goto(f"http://127.0.0.1:3000/?tab=lineage&claim={prefix}-A",wait_until='networkidle')
        link=page.get_by_role('link',name='Open '+prefix+'-A saved case',exact=True);await expect(link).to_be_visible();await link.scroll_into_view_if_needed()
        assert await link.evaluate("el=>getComputedStyle(el).display==='inline-block'")
        await link.click();await expect(selected.get_by_role('heading',name='Review '+prefix+'-A',exact=True)).to_be_visible()
        checks.append('The intake form fits at 360px and a wrapped lineage link has a continuous pointer target and opens its saved case')
        await page.set_viewport_size({'width':1400,'height':1000});await page.get_by_role('tab',name='Decision Model',exact=True).click()
        await page.get_by_role('button',name=re_compile('High-Risk Inpatient')).click()
        async with page.expect_response(lambda response:response.url.endswith('/api/decision/custom')) as pending:
            await page.get_by_role('button',name='⚖️ Evaluate with Decision Model',exact=True).click()
        response=await pending.value;assert response.status==200;decision=await response.json()
        sensitivity=page.get_by_role('region',name='Historical model sensitivity',exact=True)
        await expect(sensitivity.get_by_role('table',name='Complete training-mean sensitivity',exact=True).locator('tbody tr')).to_have_count(13)
        await expect(sensitivity).to_contain_text('non-additive sensitivity measurements');await expect(sensitivity).to_contain_text('No measured change')
        values=decision['xai_explanation'];assert len(values['all_attributions'])==13
        assert values['model_name']=='RandomForestClassifier'
        await expect(sensitivity).to_contain_text('RandomForestClassifier')
        assert all(abs(values['score']-row['replacement_score']-row['impact_score'])<=1.5e-6+1e-12 for row in values['all_attributions'])
        await expect(page.get_by_role('region',name='Complete review explanation',exact=True)).to_be_visible()
        await page.screenshot(path=str(OUT/'complete-sensitivity.png'),full_page=True)
        checks.append('All thirteen real historical sensitivity groups display with independently checked score differences and separate complete intake XAI')
        assert not errors and not console,(errors,console);controlled=True
        async def corrupt(route):
            data=json.loads(json.dumps(decision));data['xai_explanation']['all_attributions'][0]['replacement_score']+=.1
            await route.fulfill(status=200,json=data)
        await page.route('**/api/decision/custom',corrupt)
        await page.get_by_role('button',name='⚖️ Evaluate with Decision Model',exact=True).click()
        await expect(sensitivity).to_contain_text('Complete, consistent replacement measurements are unavailable')
        await expect(sensitivity.get_by_role('table')).to_have_count(0);await page.unroute('**/api/decision/custom',corrupt)
        checks.append('Corrupted sensitivity arithmetic cannot display a measured table')
        await page.goto('http://127.0.0.1:3000/?tab=intake',wait_until='networkidle')
        await page.get_by_role('button',name='Load fictional intake example',exact=True).click();await page.get_by_label('Claim reference',exact=True).fill(prefix+'-WRONG')
        async def wrong(route):await route.fulfill(status=200,json=genuine)
        await page.route('**/api/prevention/runs',wrong);await page.get_by_role('button',name='Screen and save intake',exact=True).click()
        await expect(page.get_by_role('alert')).to_contain_text('does not match this intake');await expect(saved).to_have_count(0)
        await page.unroute('**/api/prevention/runs',wrong);checks.append('A genuine saved response for a different claim cannot supply a verified intake receipt')
        await page.get_by_label('Claim reference',exact=True).fill(prefix+'-A');reached=asyncio.Event();release=asyncio.Event()
        async def delayed(route):
            reached.set();await release.wait()
            try:await route.fulfill(status=200,json=genuine)
            except Exception:pass
        await page.route('**/api/prevention/runs',delayed);await page.get_by_role('button',name='Screen and save intake',exact=True).click()
        await asyncio.wait_for(reached.wait(),10);await page.get_by_role('button',name='Sign out',exact=True).click();release.set()
        await expect(page.get_by_label('Claim reference',exact=True)).to_have_value('');await expect(saved).to_have_count(0)
        await expect(page.get_by_role('button',name='Screen and save intake',exact=True)).to_be_disabled()
        checks.append('Logout clears the intake and rejects a delayed valid saved response')
        assert not errors,errors;await browser.close()
    source=[*list((ROOT/'frontend/src').rglob('*')),ROOT/'tests/web/verify_intake_sensitivity_website.py']
    report={'recorded_utc':datetime.now(timezone.utc).isoformat(),'status':'passed','checks':checks,'page_errors':errors,'happy_path_console_errors':console,
        'scope':'Actual local service/model execution on hand-authored fictional controls, plus explicitly isolated response-fault tests. Not external fraud accuracy.',
        'source_sha256':{path.relative_to(ROOT).as_posix():hashlib.sha256(path.read_bytes()).hexdigest() for path in source if path.is_file()}}
    (ROOT/'submission/results/intake_sensitivity_browser_check.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':'passed','checks':len(checks),'page_errors':errors,'happy_path_console_errors':console}))

def re_compile(value):
    import re
    return re.compile(value)

if __name__=='__main__':asyncio.run(main())
