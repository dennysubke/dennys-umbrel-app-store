import sys
from playwright.sync_api import sync_playwright,expect
from scenario import capture
url=sys.argv[1]
import http.server,http.client,ssl,threading
class Gateway(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_GET(self):
        c=http.client.HTTPConnection(sys.argv[3],5100,timeout=45)
        headers={k:v for k,v in self.headers.items() if not k.lower().startswith(('x-forwarded','forwarded','connection','accept-encoding'))}
        headers['X-Forwarded-Proto']='https'
        size=int(self.headers.get('Content-Length',0))
        c.request(self.command,self.path,self.rfile.read(size) if size else None,headers)
        r=c.getresponse();data=r.read()
        self.send_response(r.status)
        for k,v in r.getheaders():
            if k.lower() not in ('content-length','transfer-encoding','connection'): self.send_header(k,v)
        self.send_header('Content-Length',str(len(data)))
        self.end_headers();self.wfile.write(data);c.close()
    do_POST=do_GET
    do_PATCH=do_GET
    do_PUT=do_GET
    do_DELETE=do_GET
server=http.server.ThreadingHTTPServer(('127.0.0.1',8080),Gateway)
tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
tls.load_cert_chain('certs/studio.cert','certs/studio.key')
server.socket=tls.wrap_socket(server.socket,server_side=True)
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
