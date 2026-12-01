from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe', headless=True)
    page = browser.new_page()
    page.goto('http://127.0.0.1:5173/?tab=auth')
    page.wait_for_selector('#login-id')
    page.fill('#login-id', 'ganesh')
    page.fill('#login-pwd', 'iiitdwd2026')
    
    with page.expect_response('**/api/auth/login') as resp_info:
        page.click('button[type="submit"]')
    
    resp = resp_info.value
    print('Login Status:', resp.status)
    try:
        print('Login Body:', resp.json())
    except Exception as e:
        print('Login Text:', resp.text())
    
    page.wait_for_timeout(2000)
    print('Buttons on page:', [b.inner_text() for b in page.query_selector_all('button')])
    browser.close()
