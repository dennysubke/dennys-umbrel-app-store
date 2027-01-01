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
    page.goto('/ui/login/',wait_until='domcontentloaded')
    page.locator('input[autocomplete=username]:visible').fill('admin')
    field=page.locator('input[type=password]:visible')
    field.fill(password)
    page.locator('button[type=submit]:visible').click()
    field.wait_for(state='hidden')
    page.wait_for_url(re.compile('/ui/(?!login).*'),wait_until='domcontentloaded')
    page.goto('/ui/teams/',wait_until='domcontentloaded')
    expect(page.get_by_text(name,exact=True).first).to_be_visible()
