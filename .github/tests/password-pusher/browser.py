import sys
from playwright.sync_api import sync_playwright,expect
from scenario import capture
url=sys.argv[1]
import socketserver, socket, threading, select
class Loopback(socketserver.BaseRequestHandler):
    def handle(self):
        with socket.create_connection((sys.argv[3],5100)) as app:
            sockets = [self.request, app]
            while True:
                ready = select.select(sockets,[],[],60)[0]
                if not ready: return
                for src in ready:
                    data = src.recv(65536)
                    if not data: return
                    (app if src is self.request else self.request).sendall(data)
server = socketserver.ThreadingTCPServer(('127.0.0.1',8080), Loopback)
server.daemon_threads = True
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    p=browser.new_page(base_url=url,viewport={'width':1360,'height':820},device_scale_factor=1.5,locale='en-US')
    p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') else r.abort())
    def shot(name):
        p.evaluate('document.fonts.ready')
        p.screenshot(path='shots/'+name+'.png',animations='disabled',mask=[p.locator('input[type=password]')])
    p.goto(url)
    try: capture(p,sys.argv[2],shot)
    except Exception:
        import sys,traceback
        print('trace lines',[x.lineno for x in traceback.extract_tb(sys.exc_info()[2])])
        print('visible buttons:',p.locator('button:visible').count())
        p.screenshot(path='shots/error.png',mask=[p.locator('input,textarea,pre,code,[role=alert],.alert,a,canvas,svg')])
        raise AssertionError("capture failed") from None
    browser.close()
