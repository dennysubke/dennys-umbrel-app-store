import json
from pathlib import Path
import re
from playwright.sync_api import expect


URL='https://printer-ci.local:7130'
WS='wss://printer-ci.local:7130/websocket'


def temperature(payload):
    try:
        msg=json.loads(payload)
        status=msg['params'][0] if msg.get('method')=='notify_status_update' else msg['result']['status']
        return isinstance(status['extruder']['temperature'],(float,int))
    except (TypeError,KeyError,ValueError,IndexError,AttributeError):
        return False


def verify(p,phase,fixture,version):
    seen=set()
    streams=[]
    def monitor(ws):
        if ws.url==WS:
            streams.append(ws)
            seen.add('connected')
            ws.on('framereceived',lambda data:seen.add('temperature') if temperature(data) else None)
    p.on('websocket',monitor)
    try:
        assert p.request.get('/release_info.json').json()['version']=='v'+version
        assert p.request.get('/config.json').json()['hosted'] is True
        cache=fixture/'printer.json'
        if phase=='install':
            field=p.locator('input[type=url]')
            expect(field).to_be_visible()
            button=p.get_by_role('button',name=re.compile('^save$',re.I))
            expect(button).to_be_disabled()
            field.fill(URL)
            expect(button).to_be_enabled(timeout=20000)
            button.click()
        else:
            # Replay only the fictional printer address from this installation.
            p.evaluate("data => localStorage.setItem('appInstances',data)",cache.read_text())
            p.reload(wait_until='domcontentloaded')
        p.wait_for_function("url => JSON.parse(localStorage.getItem('appInstances') || '[]').some(i=>i.active && i.apiUrl===url)",arg=URL)
        expect(p.get_by_text('Thermals',exact=True).first).to_be_visible(timeout=30000)
        if 'temperature' not in seen:
            streams[-1].wait_for_event('framereceived',predicate=temperature,timeout=25000)
        assert 'temperature' in seen
        rows=p.evaluate("JSON.parse(localStorage.getItem('appInstances'))")
        row,=[r for r in rows if r.get('active')]
        assert row['apiUrl']==URL and row['socketUrl']==WS
        if phase=='install':
            cache.write_text(json.dumps([{k:row[k] for k in ('apiUrl','socketUrl','active','name') if k in row}]))
        print(phase,'live Klipper temperature over WSS, dashboard and browser-local endpoint verified')
    except Exception as exc:
        print(phase,type(exc).__name__,'failed at',exc.__traceback__.tb_lineno,sorted(seen))
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,pre,[role=alert]')])
        raise AssertionError('Fluidd printer check failed') from None
