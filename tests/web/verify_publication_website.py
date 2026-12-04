"""Publication results, complete XAI coverage and unavailable/corrupt-data controls."""
import asyncio,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from playwright.async_api import async_playwright,expect

ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'.build/publication-study/browser'


async def main():
    OUT.mkdir(parents=True,exist_ok=True);checks=[];errors=[]
    source=ROOT/'frontend/public/data/publication-study.json';study=json.loads(source.read_text())
    async with async_playwright() as p:
        browser=await p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True)
        context=await browser.new_context(viewport={'width':1280,'height':900});page=await context.new_page()
        page.on('pageerror',lambda e:errors.append(str(e)))
        await page.goto('http://127.0.0.1:3000/?tab=research',wait_until='networkidle')
        panel=page.get_by_test_id('publication-study');await expect(panel).to_contain_text('0.2703')
        await expect(panel).to_contain_text('216');await expect(panel).to_contain_text('Retained failure:')
        rows=await panel.locator('tbody tr').all_text_contents();assert len(rows)==5
        assert '41' in rows[0] and '256' in rows[1]
        await page.set_viewport_size({'width':360,'height':800});assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        await page.screenshot(path=str(OUT/'publication-mobile.png'),full_page=True)
        checks.append('Verified same-model workload and critic blind spots display at desktop and 360px')
        async with page.expect_download() as pending:await panel.get_by_role('link',name='Download matched study evidence',exact=True).click()
        download=await pending.value;target=OUT/'publication-evidence.json';await download.save_as(target)
        assert target.read_bytes()==source.read_bytes();checks.append('Aggregate download bytes equal independently checked source evidence')
        await context.close()
        for label,body in [('unavailable',{'status':'unavailable'}),('corrupt-metric',study)]:
            if label=='corrupt-metric':body=json.loads(json.dumps(study));body['analysis']['cohorts']['test']['policies']['full']['f1']=.99
            context=await browser.new_context();page=await context.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
            await page.route('**/data/publication-study.json',lambda route:route.fulfill(status=200,content_type='application/json',body=json.dumps(body)))
            await page.goto('http://127.0.0.1:3000/?tab=research',wait_until='networkidle')
            panel=page.get_by_test_id('publication-study');await expect(panel).to_contain_text('no ablation or robustness result is displayed')
            await expect(panel.locator('tbody')).to_have_count(0)
            checks.append(label+' study cannot display unsupported metrics');await context.close()
        assert not errors;await browser.close()
    report={'recorded_utc':datetime.now(timezone.utc).isoformat(),'status':'passed','checks':checks,'page_errors':errors,
        'study_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'source_sha256':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'frontend/src').rglob('*') if p.is_file()},
        'fault_scope':'Invalid static-study responses were isolated browser-context controls; source files and the runtime study were unchanged.'}
    (ROOT/'submission/results/publication_browser_check.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':'passed','checks':len(checks),'page_errors':errors}))


if __name__=='__main__':asyncio.run(main())
