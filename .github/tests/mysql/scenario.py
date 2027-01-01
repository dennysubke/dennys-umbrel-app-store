def login(page,secret):
    page.locator('#input_username').fill('studio')
    page.locator('#input_password').fill(secret)
    page.locator('#input_go').click()
    page.locator('#pma_navigation').wait_for(timeout=20000)
    print('Database login confirmed')
from browser import launch,sync_playwright
import socket,threading,socketserver,select
class Bridge(socketserver.BaseRequestHandler):
    def handle(self):
        with socket.create_connection(('172.26.31.10',80)) as upstream:
            a=self.request
            while True:
                ready=select.select([a,upstream],[],[],45)[0]
                if not ready:return
                for src in ready:
                    data=src.recv(65536)
                    if not data:return
                    (a if src is upstream else upstream).sendall(data)

origin='http://localhost:6964'
with socketserver.ThreadingTCPServer(('127.0.0.1',6964),Bridge) as server,sync_playwright() as pw:
    server.daemon_threads=True
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1340,'height':780},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    import os
    page.goto('/')
    login(page,os.environ.pop('MYSQL_PASSWORD'))
    def go(path):
        page.goto('/index.php?route=/'+path)
        page.locator('#page_content').wait_for()
        page.wait_for_load_state('networkidle')
    def snap(n):
        assert not page.locator('input[type=password]:visible').count()
        page.mouse.move(0,0)
        page.screenshot(path='screens/'+n+'.png',animations='disabled')
    go('database/sql&db=studio')
    page.locator('#sqlqueryform .CodeMirror:visible').first.click();page.keyboard.press('Control+a');page.keyboard.insert_text("CREATE TABLE studio.roasts (batch INT PRIMARY KEY, coffee VARCHAR(42), region VARCHAR(30), roast VARCHAR(12), bags INT, price DECIMAL(6,2), roasted DATE, INDEX by_region(region)); INSERT INTO studio.roasts VALUES (101,'Amber Dunes','Brazil','Medium',46,14.20,'2026-03-03'),(102,'River Mist','Peru','Light',22,16.40,'2026-03-05'),(103,'Highland Honey','Costa Rica','Light',58,18.75,'2026-03-08'),(104,'Midnight Bloom','Colombia','Dark',12,15.10,'2026-03-10'),(105,'Plum Orchard','Ethiopia','Light',38,19.90,'2026-03-11'),(106,'Sunday Morning','Brazil','Medium',61,14.10,'2026-03-14'),(107,'Black Cherry','Kenya','Medium',33,17.30,'2026-03-16'),(108,'Velvet Ridge','Peru','Dark',16,16.85,'2026-03-18');")
    page.locator('#button_submit_query').click()
    page.wait_for_load_state('networkidle')
    page.wait_for_function("!document.querySelector('#loading_parent .ajax_notification') || document.body.innerText.includes('rows inserted')",timeout=15000)
    for name in ['table/sql','table/change']:
        go(name+'&db=studio&table=roasts')
        if name=='sql':page.get_by_text('River Mist',exact=True).first.wait_for(timeout=12000)
        if name=='table/sql':
            page.locator('#sqlqueryform .CodeMirror:visible').first.click();page.keyboard.press('Control+a');page.keyboard.insert_text('SELECT region, SUM(bags) AS stock\nFROM roasts\nGROUP BY region\nORDER BY stock DESC;');page.keyboard.press('Home')
        if name=='table/change':
            fields=page.locator('input[name^="fields["]:visible, textarea[name^="fields["]:visible')
            for k,val in enumerate(['109','Ginger Snap','Rwanda','Light','27','16.80','2026-03-19']):fields.nth(k).fill(val,timeout=5000)
            page.keyboard.press('Tab');page.evaluate('scrollTo(0,0)')
        snap(name.split('/')[-1] if name!='sql' else 'browse')
    browser.close()
