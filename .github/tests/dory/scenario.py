import re, secrets
from playwright.sync_api import expect

def account(page,origin,password,new):
    page.goto(origin+('/sign-up' if new else '/sign-in'),wait_until='domcontentloaded')
    if new:page.locator('input[name=name]').fill('River Lab')
    page.locator('input[type=email]').first.fill('research@example.test')
    page.locator('input[type=password]').first.fill(password)
    with page.expect_response(lambda r:r.request.method=='POST' and '/api/auth/sign-' in r.url,timeout=24000) as ev:
        page.locator('form:has(input[type=password]) button[type=submit]').first.click()
    print('Local auth',ev.value.status)
    assert ev.value.ok
    expect(page.get_by_test_id('add-connection').first).to_be_visible(timeout=30000)

def create(page,snap):
    page.get_by_test_id('add-connection').first.click()
    d=page.get_by_test_id('connection-dialog')
    btn=d.get_by_role('button',name='DuckDB',exact=True)
    expect(btn).to_be_visible();snap('drivers')
    btn.click()
    d.get_by_label(re.compile('Data source name',re.I)).fill('Harbor census')
    d.get_by_text('Create new database',exact=True).click()
    d.get_by_label('File name').fill('harbor.duckdb');snap('new')
    d.get_by_test_id('save-connection').click()
    expect(d).to_be_hidden(timeout=25000)

def card(page):
    c=page.get_by_test_id('connection-card').filter(has_text='Harbor census').first
    expect(c).to_be_visible(timeout=20000)
    return c.get_attribute('data-connection-id')
from browser import launch,sync_playwright
import socket,threading,socketserver,select
class Bridge(socketserver.BaseRequestHandler):
    def handle(self):
        with socket.create_connection(('172.26.31.10',3000)) as upstream:
            a=self.request
            while True:
                ready=select.select([a,upstream],[],[],45)[0]
                if not ready:return
                for src in ready:
                    data=src.recv(65536)
                    if not data:return
                    (a if src is upstream else upstream).sendall(data)

origin='http://localhost:6963'
with socketserver.ThreadingTCPServer(('127.0.0.1',6963),Bridge) as server,sync_playwright() as pw:
    server.daemon_threads=True
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1500,'height':930},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    page.route_web_socket('**/*',lambda ws:ws.close())
    def snap(key):
        page.evaluate('document.fonts.ready')
        if page.locator('input[type=password]').count() or re.search(r'[a-fA-F0-9]{32}|@|://',page.locator('body').inner_text()):return
        page.screenshot(path='screens/'+key+'.png',animations='disabled')
    def step(tag):
        print('Check UI',tag)
    try:
        step('signup');account(page,origin,secrets.token_urlsafe(24)+'Bc7!',True)
        step('connection');create(page,snap);key=card(page);snap('saved');print('Database confirmed')
        org=page.url.split('/')[3];step('console')
        page.goto(f'/{org}/{key}/sql-console',wait_until='domcontentloaded')
        editor=page.locator('.monaco-editor:visible').first
        editor.wait_for(timeout=20000);editor.click();page.keyboard.press('Control+a');page.keyboard.insert_text("SELECT 'Blue heron' AS species, 18 AS sightings UNION ALL SELECT 'Osprey', 27 UNION ALL SELECT 'Cormorant', 35;")
        page.get_by_test_id('run-query').filter(visible=True).first.click(timeout=8000)
        expect(page.get_by_test_id('result-table').first).to_contain_text('Cormorant',timeout=14000);snap('query');print('Query confirmed')
    except Exception as exc:
        print('Check UI',type(exc).__name__,page.url.split('/')[-1] in ['sign-in','sign-up'],page.get_by_role('button').count())
        print('Controls',page.locator('[data-testid]').evaluate_all("els=>els.map(e=>e.dataset.testid).filter(x=>/^[a-z-]{2,28}$/.test(x)).slice(0,30)"))
        snap('diagnosis');raise SystemExit(1) from None
    finally:browser.close();server.shutdown()
