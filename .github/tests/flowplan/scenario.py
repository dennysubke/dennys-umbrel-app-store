import sys
from playwright.sync_api import expect


def pages(boot):
    return {p['title']:p['id'] for p in boot['pages']}


def verify(page, phase, fixture, version):
    assert version=='0.17.1' and phase in ('install','restart')
    origin=page.evaluate('location.origin')
    api=page.context.request
    def post(path,data):
        r=api.post(origin+'/api/'+path,data=data,headers={'origin':origin,'accept-language':'en-US'},max_redirects=0)
        assert r.ok,(path,r.status)
        return r
    def boot():
        r=api.get('/api/bootstrap',max_redirects=0)
        assert r.ok
        return r.json()
    account=dict(email='iris@example.test',password=sys.stdin.readline().strip())
    assert len(account['password'])>=32
    if phase=='install':
        post('auth/register',dict(account,name='Iris Bell'))
        post('command',dict(action='profile.onboarded'))
    else:
        post('auth/password',account)
    assert any(c['name']=='flowplan_session' and c['secure'] and c['httpOnly'] for c in page.context.cookies())
    workspace=boot()
    title='Harbour studio launch checklist'
    if phase=='install':
        assert title not in pages(workspace)
        doc=post('command',dict(action='page.create',workspaceId=workspace['workspace']['id'],spaceId=workspace['spaces'][0]['id'],title=title)).json()
        assert pages(boot())[title]==doc['id']
    ids=pages(boot())
    page=page.context.new_page()
    page.goto(origin+'/#page='+ids['Team handbook'])
    expect(page.locator('.sidebar')).to_contain_text(title)
    expect(page.locator('.document-editor')).to_contain_text('Our weekly rhythm')
    page.locator('.sidebar').get_by_text(title,exact=True).first.click()
    page.wait_for_function('id=>location.hash.includes(id)',arg=ids[title])
    expect(page.locator('.document-editor:visible')).to_be_editable()
    page.goto('/#page='+ids['Product roadmap'])
    page.locator('.database-tabs').get_by_text('Board',exact=True).click()
    expect(page.locator('.board-column').first).to_be_visible()
    expect(page.get_by_text('Simplify onboarding',exact=True).first).to_be_visible()
    print(phase,'authenticated document and board verified')
