import os,re
from playwright.sync_api import expect

def connect(page,origin,password):
    scheme='bolt+s://' if origin.startswith('https') else 'bolt://'
    host=origin.split('://')[1]
    page.goto(origin+'/browser/?connectURL='+scheme+host,wait_until='domcontentloaded')
    modal=page.get_by_test_id('connection-modal')
    expect(modal).to_be_visible(timeout=30000)
    print('UI fields',modal.locator('input,select,button').evaluate_all("els=>els.map(e=>[e.tagName,e.type,e.name,e.placeholder,e.getAttribute('aria-label')])"))
    print('UI roles',modal.inner_text()[:460].replace('\n',' '))
    addr=modal.locator('input:visible:not([type=password])')
    for k in range(addr.count()):
        field=addr.nth(k)
        hints=field.evaluate("e=>[e.name,e.id,e.placeholder,e.getAttribute('aria-label'),e.getAttribute('data-testid'),...Array.from(e.labels||[],l=>l.innerText)].join(' ')").lower()
        if 'user' in hints:field.fill('neo4j')
        elif re.search('address|uri|url|host|localhost',hints):
            value=field.input_value()
            if '://' in value or '://' in hints:field.fill(scheme+host)
            else:field.fill(host)
        elif 'instance-name' in hints:field.fill('Ferry atlas')
    picker=modal.get_by_role('combobox').first
    if picker.is_visible():
        picker.click()
        option=page.get_by_role('option',name=scheme,exact=True).first
        if option.is_visible():option.click()
        else:page.keyboard.press('Escape')
    modal.locator('input[type=password]').first.fill(password)
    page.get_by_test_id('connection-form-submit').click(timeout=5000)
    expect(modal).not_to_be_visible(timeout=19000)
    print('Database confirmed')

def query(page,statement):
    ed=page.get_by_test_id('main-editor').first
    print('Editor',ed.locator('textarea,[contenteditable=true]').count())
    ed.click(timeout=10000);page.keyboard.press('Control+a');page.keyboard.insert_text(statement)
    page.get_by_test_id('run-button').first.click(timeout=8000)
from browser import launch,sync_playwright
import socket,threading,socketserver,select
class Bridge(socketserver.BaseRequestHandler):
    def handle(self):
        with socket.create_connection(('172.26.31.10',8080)) as upstream:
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
    page.route_web_socket('**/*',lambda ws:ws.connect_to_server() if ws.url.startswith('ws://localhost:6963/') else ws.close())
    def snap(key):
        page.evaluate('document.fonts.ready')
        if page.get_by_test_id('connection-modal').is_visible() or page.locator('input[type=password]:visible').count() or re.search(r'[a-fA-F0-9]{32}|@',page.locator('body').inner_text()):return
        page.screenshot(path='screens/'+key+'.png',animations='disabled')
    try:
        page.set_default_timeout(12000)
        connect(page,origin,os.environ.pop('FIXTURE'))
        query(page,"CREATE (a:Port {name:'Brine Bay'}), (b:Port {name:'Coral Key'}), (c:Port {name:'Glass Isle'}), (d:Port {name:'Cape Star'}), (e:Ship {name:'Tern'}), (e)-[:SAILS_FROM]->(a), (a)-[:FERRY {miles:12}]->(b), (b)-[:FERRY {miles:8}]->(c), (c)-[:FERRY {miles:15}]->(d), (a)-[:FERRY {miles:21}]->(d) RETURN 'Fleet ready' AS status")
        expect(page.get_by_text('Fleet ready',exact=False).last).to_be_visible(timeout=14000)
        print('Query confirmed')
        for name,sql,selector in [('map','MATCH trip=()-[]->() RETURN trip','canvas:visible,svg .node'),('routes','MATCH (a)-[f:FERRY]->(b) RETURN a.name AS origin, b.name AS destination, f.miles AS miles ORDER BY miles','text=Coral Key'),('plan','EXPLAIN MATCH (p:Port)-[:FERRY]->(q:Port) RETURN q.name','text=ProduceResults'),('labels','SHOW INDEXES','text=LOOKUP'),('help','SHOW PROCEDURES YIELD name, description RETURN name, description LIMIT 8','text=description')]:
            query(page,sql)
            try:page.locator(selector).first.wait_for(timeout=7000)
            except Exception:print('Check UI',name)
            snap(name)
    except Exception as exc:
        print('Check UI',type(exc).__name__)
        print('Controls',page.locator('[data-testid]').evaluate_all("els=>els.map(e=>e.dataset.testid).filter(x=>/^[a-zA-Z-]{2,30}$/.test(x)).slice(0,40)"))
        print('UI roles',page.locator('button:visible').evaluate_all("els=>els.map(e=>e.getAttribute('aria-label')||e.title).filter(Boolean).slice(0,28)"))
        snap('diagnosis');raise SystemExit(1) from None
    finally:browser.close();server.shutdown()
