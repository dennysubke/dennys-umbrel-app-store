import re,sys,secrets
from playwright.sync_api import expect


def verify(page,phase,fixture,version):
    origin=page.evaluate('location.origin')
    password=sys.stdin.readline().strip()
    auth={'Authorization':'Bearer '+sys.stdin.readline().strip()}
    assert password and auth['Authorization'].startswith('Bearer sk-')
    api=page.context.request
    assert api.get(origin+'/team/list',max_redirects=0).status in (401,403)
    record=fixture/'team'
    if phase=='install':
        name='Atlas '+secrets.token_hex(5)
        result=api.post(origin+'/team/new',headers=auth,data={'team_alias':name,'max_budget':125,'budget_duration':'30d'},max_redirects=0)
        assert result.ok,result.status
        record.write_text(name)
    name=record.read_text()
    response=api.get(origin+'/team/list',headers=auth,max_redirects=0)
    assert response.ok,response.status
    assert any(team['team_alias']==name and team['max_budget']==125 for team in response.json())
    from urllib.parse import urlsplit
    from playwright.sync_api import TimeoutError
    def kind(url):
        u=urlsplit(url)
        return (u.scheme,'same' if u.netloc==urlsplit(origin).netloc else 'other','/'.join(x if x in {'ui','login','api','config','litellm','litellm-asset-prefix','_next','static','app-auth','favicon.ico','.well-known','litellm-ui-config','runtime-config','sso','auth','assets','get','health','logo.png','logo','public','server_root_path'} else '_' for x in u.path.split('/')[:6]))
    seen=set()
    page.on('response', lambda x: seen.add((kind(x.url),x.status,x.request.resource_type)) if x.request.resource_type in ('document','fetch','xhr') or x.status>=300 else None)
    page.on('requestfailed',lambda req:seen.add((kind(req.url),0,req.resource_type)))
    page.on('console',lambda msg:print('Browser category',msg.type,[s for s in ['cookie','CSP','CORS','Content Security','Mixed Content','chunk','fetch','404','failed','redirect','network','TypeError','SyntaxError','loading','blocked','policy'] if s.lower() in msg.text.lower()]) if msg.type=='error' else None)
    for path in ['/ui/login/','/ui/']:
        page.goto(path,wait_until='domcontentloaded')
        try: page.locator('input[autocomplete=username]:visible').wait_for(timeout=20000)
        except TimeoutError: pass
        text=page.locator('body').inner_text().lower()
        allowed='welcome enter password login denied authentication required access blocked user gateway missing valid failed not found error application client server exception loading litellm page proxy javascript something wrong could connection secure credentials please enable cookie cookies admin local http dns domain authorized 404 401 403 502 internal bad invalid endpoint unavailable disabled host configured ui dashboard environment api docs token master key database connected sign in url connecting retry try again open settings browser check console details'.split()
        print('Observed',path,[x if x in allowed else '_' for x in re.findall('[a-z0-9]+',text)[:24]],sorted(seen),page.locator('input:visible').count())
        seen.clear()
