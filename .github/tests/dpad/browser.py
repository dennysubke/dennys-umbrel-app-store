"""Check the real dpad PTY through Umbrel's authenticated HTTPS proxy."""
import sys
import os
from playwright.sync_api import sync_playwright, expect

domain = sys.argv[1]
local = domain == 'localhost'
dashboard = 'https://' + domain
origin = 'http://127.0.0.1:8080' if local else dashboard + ':18282'
sample = 'bookshop-api-1' if local else 'dpad-sample'
expect.set_options(timeout=25000)

with sync_playwright() as pw:
    chrome = pw.chromium.launch(executable_path=os.getenv('TEST_CHROME') if local else None)
    ctx = chrome.new_context(base_url=origin, viewport={'width': 1500, 'height': 850})
    client = ctx.request
    if not local:
        assert client.get('/', max_redirects=0).status in (301, 302, 303, 307, 308, 401, 403)
        assert client.post('/session', headers={'Origin': origin, 'X-Terminal': 'open'},
                           max_redirects=0).status in (301, 302, 303, 307, 308, 401, 403)
        assert client.post(dashboard + '/trpc/user.login', data={'password': sys.stdin.read()},
                           headers={'Origin': dashboard}).ok
    assert client.post('/session', headers={'Origin': 'https://other.invalid', 'X-Terminal': 'open'}).status == 403
    assert 'Based on dpad by Sandeep Parekh' in client.get('/NOTICE.txt').text()
    assert client.get('/dpad').status == 404
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('response', lambda r: print('HTTP', r.status, r.url.split('?')[0]) if r.status >= 400 else None)
    page.goto('/')
    rows = page.locator('.xterm-rows')
    expect(page.locator('#state')).to_have_text('Live')
    expect(rows).to_contain_text(sample)
    print('Terminal connected', flush=True)
    page.keyboard.press('3')
    expect(rows).to_contain_text('MEM USAGE')
    expect(rows).to_contain_text('available ·')
    page.keyboard.press('4')
    expect(rows).to_contain_text('bookshop' if local else 'example')
    page.keyboard.press('1')
    expect(rows).to_contain_text('CONTAINER ID')
    page.keyboard.press('/')
    page.keyboard.type(sample, delay=35)
    page.keyboard.press('Enter')
    expect(rows).to_contain_text(sample)
    page.keyboard.press('d')
    expect(rows).to_contain_text('Overview', ignore_case=True)
    expect(rows).not_to_contain_text('keep-this-hidden')
    page.keyboard.press('Escape')
    expect(rows).to_contain_text('CONTAINER ID')
    page.keyboard.press('Enter')
    expect(rows).to_contain_text('INFO' if local else 'INFO sample ready')
    print('Verified stats, projects, details and logs', flush=True)
    page.reload()
    expect(rows).to_contain_text(sample)
    page.set_viewport_size({'width': 390, 'height': 844})
    page.get_by_role('button', name='Stats', exact=True).click()
    expect(rows).to_contain_text('CPU')
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    assert not errors, errors
    chrome.close()
    print('Verified reconnect and mobile controls', flush=True)
