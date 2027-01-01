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
        path=urlsplit(url).path
        return path if path in ('/ui/','/ui/login','/ui/login/','/','/login','/app-auth') else ('asset' if '_next' in path else 'other')
    errors=set()
    page.on('response', lambda x: errors.add((kind(x.url),x.status)) if x.status>=300 else None)
    page.on('pageerror',lambda e: errors.add(('JS',type(e).__name__)))
    page.on('requestfailed',lambda req:errors.add((kind(req.url),req.resource_type)))
    for path in ['/ui/login/','/ui/','/ui/login','/ui/teams/']:
        try:
            res=page.goto(path,wait_until='domcontentloaded')
            try: page.locator('input[autocomplete=username]:visible').wait_for(timeout=15000)
            except TimeoutError: pass
            print('Observed',path,res.status,kind(page.url),page.locator('input:visible').count(),page.locator('input[type=password]:visible').count(),page.locator('input[autocomplete=username]:visible').count(),len(page.locator('body').inner_text()),sorted(errors,key=str))
        except Exception as exc: print('Observed',path,type(exc).__name__,sorted(errors,key=str))
        errors.clear()
