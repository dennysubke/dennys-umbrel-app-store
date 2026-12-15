"""Public client and administrator tests against a disposable Umbrel."""
import json
import secrets
import sys
from pathlib import Path
from urllib.parse import urlparse
import requests
import websocket
from playwright.sync_api import sync_playwright

domain, location, mode, stage = sys.argv[1:]
state = Path(location)
dashboard = 'https://' + domain
origin = dashboard + ':53000'
env = dict(s.split('=', 1) for s in json.loads((state/'env').read_text()))
assert env['SUPABASE_PUBLIC_URL'] == origin
ca = str(state/'ca.crt')
public = env['SUPABASE_PUBLISHABLE_KEY']
admin = env['SUPABASE_SECRET_KEY']
anon = env['SUPABASE_ANON_KEY']
credentials = json.loads((state/'details').read_text())['credentials']
first = stage == 'first'
if first:
    (state/'publishable').write_text(public)
assert public == (state/'publishable').read_text()
assert public.startswith('sb_publishable_') and admin.startswith('sb_secret_')


def api(method, path, key=None, expected=(200,), **kwargs):
    headers = kwargs.pop('headers', {})
    if key:
        headers['apikey'] = key
    r = requests.request(method, origin + path, verify=ca, timeout=20,
                         allow_redirects=False, headers=headers, **kwargs)
    assert r.status_code in expected, (method, path.split('?')[0], r.status_code)
    return r


print('Checking HTTPS, Studio isolation, API authentication and RLS', flush=True)
for path in ('/', '/api/platform/profile', '/pg/tables'):
    api('GET', path, expected=(301, 302, 303, 307, 308, 401, 403))
api('GET', '/rest/v1/sessions_list', expected=(401, 403))
for key in (public, anon):
    rows = api('GET', '/rest/v1/sessions_list?select=status', key).json()
    assert len(rows) == 9 and all(r['status'] == 'Confirmed' for r in rows)
assert len(api('GET', '/rest/v1/sessions_list', admin).json()) == 14
assert api('GET', '/auth/v1/settings', public).json()['disable_signup']
print('Checking Auth, private objects and Edge Functions', flush=True)
if first:
    password = secrets.token_urlsafe(27)
    (state/'pass').write_text(password)
    for name in ['sam', 'robin', 'alex', 'taylor', 'jamie', 'morgan', 'jordan', 'charlie', 'rei']:
        api('POST', '/auth/v1/admin/users', admin, expected=(200, 201),
            json={'email':name+'@example.com', 'password':password, 'email_confirm':True})
    for bucket in ['conference-assets','speaker-photos','session-slides','venue-maps']:
        api('POST', '/storage/v1/bucket', admin, expected=(200, 201),
            json={'id':bucket, 'name':bucket, 'public':False})
    api('POST','/storage/v1/object/conference-assets/schedule.txt', admin,
        headers={'Content-Type':'text/plain'}, data='Saved on Umbrel', expected=(200, 201))
token = api('POST', '/auth/v1/token?grant_type=password', public,
            json={'email':'sam@example.com', 'password':(state/'pass').read_text()}).json()['access_token']
assert api('GET', '/auth/v1/user', public, headers={'Authorization':'Bearer '+token}).json()['email']=='sam@example.com'
api('GET', '/storage/v1/object/conference-assets/schedule.txt', public, expected=(400, 401, 403, 404))
assert api('GET', '/storage/v1/object/conference-assets/schedule.txt', admin).text == 'Saved on Umbrel'
api('GET', '/functions/v1/hello', expected=(401, 403))
if mode == 'fresh':
    assert 'Hello' in api('GET', '/functions/v1/hello', public).text
else:
    api('GET', '/rest/v1/sessions_list', (state/'previous-key').read_text(), expected=(401,403))
    migrated = api('POST','/auth/v1/token?grant_type=password', public,
                   json={'email':'previous@example.com', 'password':'Disposable-fixture-128!'}).json()
    assert migrated['user']['email']=='previous@example.com'
    assert api('GET','/storage/v1/object/previous-bucket/record.txt', admin).text=='Stored before the update'
    assert api('GET','/functions/v1/demo', public).text=='Preserved function'
    print('Previous user, private object and function verified. Prior API key rejected.', flush=True)
print('Checking Realtime channel join', flush=True)
ws = websocket.create_connection('wss://'+domain+':53000/realtime/v1/websocket?apikey='+public+'&vsn=1.0.0',
                                 timeout=15, sslopt={'ca_certs':ca}, origin=origin)
ws.send(json.dumps(dict(topic='realtime:test', event='phx_join', payload={'config':{
    'broadcast':{'self':True}, 'presence':{'key':''}, 'postgres_changes':[]}}, ref='1')))
reply = json.loads(ws.recv())
assert reply['event']=='phx_reply' and reply['payload']['status']=='ok'
ws.close()
print('Checking Studio in Chromium', flush=True)
with sync_playwright() as pw:
    chrome = pw.chromium.launch()
    ctx = chrome.new_context(ignore_https_errors=True, viewport={'width':1710, 'height':1020},
                             http_credentials={'username':'supabase','password':credentials['password'],'origin':origin},
                             color_scheme='dark', locale='en-US')
    assert ctx.request.post(dashboard + '/trpc/user.login', data={'password':(state/'login').read_text()},
                            headers={'Origin':dashboard}).ok
    page = ctx.new_page()
    page.route('**/*', lambda route: route.continue_() if urlparse(route.request.url).hostname==domain else route.abort())
    page.on('response', lambda r: print('Studio HTTP',r.status,urlparse(r.url).path[:100]) if r.status>=400 else None)
    root = page.goto(origin+'/', wait_until='domcontentloaded', timeout=45000)
    assert root and root.ok, root.status if root else None
    page.wait_for_url('**/project/**', timeout=30000)
    print('Studio is open', flush=True)
    views = [('table','editor/'+(state/'oid').read_text().strip()), ('schema','database/schemas'),
             ('users','auth/users'), ('storage','storage/buckets'), ('tables','database/tables'),
             ('policies','auth/policies'), ('extensions','database/extensions')]
    ready_text = {
        'table': 'sessions_list', 'schema': 'speakers', 'users': 'Email address',
        'storage': 'conference-assets', 'tables': 'sessions_list',
        'policies': 'sessions_list', 'extensions': 'uuid-ossp',
    }
    for name, path in (views if first and mode=='fresh' else views[:1]):
        page.set_viewport_size({'width':1710, 'height':{'table':1210, 'schema':810}.get(name,1020)})
        page.goto(origin+'/project/default/'+path, wait_until='domcontentloaded', timeout=45000)
        # Wait for the project data itself. A cold Studio process can take
        # several seconds to hydrate, especially after an ARM64 restart.
        page.wait_for_function('(label) => document.body.innerText.includes(label)',
                               arg=ready_text[name], timeout=45000)
        if page.get_by_role('button',name='Dismiss',exact=True).first.is_visible():
            page.get_by_role('button', name='Dismiss', exact=True).first.click()
        if first and mode == 'fresh':
            page.evaluate('() => document.fonts.ready.then(() => true)')
            page.wait_for_timeout(1500)  # Let the schema layout and table canvas finish painting.
            assert not any(v in page.locator('body').inner_text() for v in [admin,env['SUPABASE_SERVICE_KEY'],credentials['password']])
            page.screenshot(path=str(state/'screens'/(name+'.png')))
    chrome.close()
print('Verified client and Studio',mode,stage)
