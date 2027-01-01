import os,re
from playwright.sync_api import expect

def connect(page,origin,password):
    scheme='bolt+s://' if origin.startswith('https') else 'bolt://'
    host=origin.split('://')[1]
    page.goto(origin+'/browser/?connectURL='+scheme+host,wait_until='domcontentloaded')
    modal=page.get_by_test_id('connection-modal')
    expect(modal).to_be_visible(timeout=30000)
    expect(modal).to_contain_text(scheme)
    modal.locator('input[name=hostname]').fill(host)
    modal.locator('input[name=username]').fill('neo4j')
    modal.locator('input[type=password]').fill(password)
    page.get_by_test_id('connection-form-submit').click(timeout=5000)
    expect(modal).not_to_be_visible(timeout=19000)
    tip=page.get_by_role('button',name='Got it',exact=True)
    try:tip.click(timeout=5500)
    except Exception:
        if tip.is_visible():raise
    expect(page.locator('body')).to_contain_text(re.compile(r'Database:\s*neo4j',re.I),timeout=28000)
    dismiss=page.get_by_text('Dismiss',exact=True).first
    try:dismiss.click(timeout=5500)
    except Exception:
        if dismiss.is_visible():raise
    expect(page.get_by_text('Work in tabs',exact=True)).not_to_be_visible()
    print('Selected database confirmed')

def query(page,statement):
    ed=page.get_by_test_id('main-editor').first
    ed.click(timeout=10000);page.keyboard.press('Control+a');page.keyboard.insert_text(statement)
    page.get_by_test_id('run-button').first.click(timeout=8000)
    return page.get_by_test_id('frame').first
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
        frame=page.get_by_test_id('frame').first
        expect(frame).to_contain_text('Started streaming',timeout=20000)
        print('Query confirmed')
        for name,sql,marker in [('map','MATCH trip=()-[]->() RETURN trip','Started streaming'),('routes','MATCH (a)-[f:FERRY]->(b) RETURN a.name AS origin, b.name AS destination, f.miles AS miles ORDER BY miles','Coral Key'),('plan','EXPLAIN MATCH (p:Port)-[:FERRY]->(q:Port) RETURN q.name','ProduceResults'),('labels','SHOW INDEXES YIELD name, state, type, entityType RETURN *','LOOKUP'),('help','SHOW PROCEDURES YIELD name, description RETURN name, description LIMIT 8','Started streaming')]:
            query(page,sql)
            expect(frame).to_contain_text(sql.split()[0],timeout=12000)
            try:expect(frame).to_contain_text(marker,timeout=15000)
            except AssertionError:print('Check UI',name)
            expect(page.get_by_text('Graph styling has moved!',exact=True)).not_to_be_visible()
            page.mouse.move(15,870)
            if name=='map':
                frame.locator('canvas,svg').last.wait_for(state='attached')
                page.evaluate('new Promise(done=>{let n=0;function frame(){if(++n>100)done();else requestAnimationFrame(frame)}frame()})')
            if page.get_by_text('Dismiss',exact=True).first.is_visible():page.get_by_text('Dismiss',exact=True).first.click()
            expect(page.get_by_text('Work in tabs',exact=True)).not_to_be_visible()
            snap(name)
    except Exception as exc:
        print('Check UI',type(exc).__name__)
        print('Controls',page.locator('[data-testid]').evaluate_all("els=>els.map(e=>e.dataset.testid).filter(x=>/^[a-zA-Z-]{2,30}$/.test(x)).slice(0,40)"))
        print('UI roles',page.locator('button:visible').evaluate_all("els=>els.map(e=>e.getAttribute('aria-label')||e.title).filter(Boolean).slice(0,28)"))
        snap('diagnosis');raise SystemExit(1) from None
    finally:browser.close();server.shutdown()
