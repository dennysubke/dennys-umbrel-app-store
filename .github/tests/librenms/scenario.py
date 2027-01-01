def setup(page,secret):
    page.locator('input[name=username]').fill('operator',timeout=12000)
    page.locator('input[name=password]').fill(secret)
    page.locator('input[name=email]').fill('operator@example.test')
    page.locator('form button[type=submit]').first.click()
    page.get_by_text('operator',exact=True).first.wait_for(timeout=12000)
    print('Operator created')
    page.goto('/install/finish')
    if page.locator('#usage_reporting').is_checked():page.locator('label[for=usage_reporting]').click(position={'x':4,'y':5})
    assert not page.locator('#usage_reporting').is_checked()
    page.locator('.finalize-buttons:visible').first.click()
    page.locator('#modal-finished').wait_for(timeout=18000)
    print('Setup completed')

def login(page,secret):
    page.goto('/')
    page.locator('#username').fill('operator',timeout=15000)
    page.locator('#password').fill(secret)
    page.locator('#login').first.click()
    page.wait_for_load_state('networkidle')
    assert not page.locator('#password:visible').count()
    print('Login complete')
from browser import launch,sync_playwright
import socket,threading,socketserver,select
class Bridge(socketserver.BaseRequestHandler):
    def handle(self):
        with socket.create_connection(('172.26.31.10',8000)) as upstream:
            a=self.request
            while True:
                ready=select.select([a,upstream],[],[],45)[0]
                if not ready:return
                for src in ready:
                    data=src.recv(65536)
                    if not data:return
                    (a if src is upstream else upstream).sendall(data)

origin='http://localhost:6965'
with socketserver.ThreadingTCPServer(('127.0.0.1',6965),Bridge) as server,sync_playwright() as pw:
    server.daemon_threads=True
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1360,'height':800},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    import os,subprocess,re
    secret=os.environ.pop('FIXTURE')
    page.goto('/')
    print('Wizard',page.locator('input[name=username]').count())
    setup(page,secret)
    login(page,secret)
    def device(cmd):
        print('Running',cmd.split()[0]);r=subprocess.run(['docker','exec','-u','1000:1000','web','sh','-ec','cd /opt/librenms && ./lnms '+cmd],capture_output=True,timeout=140)
        if r.returncode:
            print(re.findall(r'Permission denied|Operation not permitted|Exception|could not|fail|not found|unreachable|No response|ERROR|Unknown option|Invalid|No such file|not defined|does not exist|not responding|not resolve',(r.stdout+r.stderr).decode(errors='ignore'),re.I)[:6]);raise ValueError('Device fixture')
    device('device:add --v2c --community="$LIBRENMS_SNMP_COMMUNITY" --display-name="Atlas Studio" atlas')
    device('device:discover atlas');device('device:poll atlas')
    for target,label in [('db','Archive Bay'),('redis','Signal Cache')]:
        device('device:add --ping-only --display-name="'+label+'" '+target)
        device('device:poll '+target)
    for name,p in [('devices','devices'),('poller','poller'),('settings','poller/settings'),('log','eventlog'),('add','device/add'),('queue','poller/queues')]:
        res=page.goto('/'+p);page.wait_for_load_state('networkidle')
        if name=='devices':page.get_by_text('Archive Bay',exact=False).first.wait_for(timeout=15000)
        if name=='add':page.locator('#hostname').fill('harbor.example.test');page.keyboard.press('Tab')
        print(name,res.status)
        if not res.ok or '/install' in page.url or page.locator('input[type=password]:visible').count():continue
        body=page.locator('body').inner_text();assert not any(os.environ[k] in body for k in ['DB_PASSWORD','LIBRENMS_SNMP_COMMUNITY']) and secret not in body
        if 'Exception' in body or 'APP_KEY' in body:continue
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    browser.close()
