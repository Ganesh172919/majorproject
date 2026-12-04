"""English-only successor to the removed seven-locale QA requirement."""
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'.build/india-capacity/english/mobile'
TABS=['home','guide','classical','dl','agentic','decision','research','chat','auth','privacy']


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    errors=[]; results=[]; responses=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',headless=True)
        context=browser.new_context(viewport={'width':360,'height':800})
        page=context.new_page()
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.on('console',lambda message:errors.append(message.text) if message.type=='error' else None)
        page.on('response',lambda response:responses.append(response) if response.url.endswith(('.js','.woff2')) else None)
        page.goto('http://127.0.0.1:3000/?tab=home',wait_until='networkidle')
        page.locator('main').wait_for()
        page.wait_for_function("!document.querySelector('[role=status]')?.innerText.includes('Loading page')")
        initial={}
        for response in responses:
            if response.status==200:
                body=response.body()
                initial[response.url.rsplit('/',1)[-1]]=dict(bytes=len(body),gzip_bytes=len(gzip.compress(body)),
                    kind='font' if response.url.endswith('.woff2') else 'js')
        # The signed-in pages must be checked as well as public landing pages.
        page.goto('http://127.0.0.1:3000/?tab=auth',wait_until='networkidle')
        page.locator('#login-id').fill('ganesh'); page.locator('#login-pwd').fill('iiitdwd2026')
        page.get_by_role('button',name='🔑 Sign In',exact=True).click()
        page.locator('#auth-page-signout-btn').wait_for()
        for tab in TABS:
            page.goto('http://127.0.0.1:3000/?tab='+tab,wait_until='networkidle')
            page.wait_for_function("!document.querySelector('[role=status]')?.innerText.includes('Loading page')")
            # Fonts are self-hosted and measured after their browser load completes.
            page.evaluate('document.fonts.ready')
            observation=page.evaluate('''() => ({lang:document.documentElement.lang,
                width:innerWidth,scroll_width:document.documentElement.scrollWidth,
                font:getComputedStyle(document.body).fontFamily,
                rupee:document.querySelector('main').innerText.includes('₹'),
                dollar:/\\$|\\bUSD\\b/.test(document.querySelector('main').innerText)})''')
            observation['tab']=tab
            observation['passed']=(observation['lang']=='en-IN' and observation['scroll_width']<=360
                and 'Noto Sans' in observation['font'] and not observation['dollar']
                and (tab not in ['classical','dl','agentic','decision'] or observation['rupee']))
            page.screenshot(path=str(OUT/(tab+'.png')),full_page=False)
            results.append(observation)
        browser.close()
    js=sum(row['gzip_bytes'] for row in initial.values() if row['kind']=='js')
    fonts=sum(row['bytes'] for row in initial.values() if row['kind']=='font')
    report=dict(recorded_utc=datetime.now(timezone.utc).isoformat(),locale='en-IN',tabs=results,
        console_errors=errors,initial_assets=initial,initial_js_gzip_bytes=js,font_download_bytes=fonts,
        budget=dict(js_at_most=150*1024,font_at_most=300*1024),
        budget_method='Fresh Chrome context on production gateway. Decoded initial script bodies recompressed with Python gzip; WOFF2 body bytes. Includes all scripts requested by the initial Overview route, not just the entry chunk.',
        passed=all(row['passed'] for row in results) and not errors and js<=150*1024 and 0<fonts<=300*1024)
    (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({key:report[key] for key in ['passed','initial_js_gzip_bytes','font_download_bytes','console_errors','tabs']},indent=2))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
