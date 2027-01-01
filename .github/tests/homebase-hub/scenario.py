import sys,secrets
from playwright.sync_api import expect


def verify(page,phase,fixture,version):
    origin=page.evaluate('location.origin')
    password=sys.stdin.readline().strip()
    assert len(password)>=24
    action='setup' if phase=='install' else 'login'
    api=page.context.request
    url=origin+'/web/hub/core/api.php?action='
    assert api.get(url+'state').ok
    res=api.post(url+action,headers={'Origin':origin},data={'password':password,'siteName':'Paper Kite'},max_redirects=0)
    assert res.ok and res.json()['ok'],res.status
    page.goto('/web/tasks/',wait_until='domcontentloaded')
    page.wait_for_function('window.HUB && HUB.isAdmin && HUB.isAdmin() && typeof openEditor === "function"')
    def add(name):
        page.locator('#qadd').fill(name)
        with page.expect_response(lambda x:x.request.method=='POST' and x.url==origin+'/web/tasks/api.php') as saved:
            page.locator('#qadd').press('Enter')
        assert saved.value.ok
        assert any(row['name']==name for row in api.get(origin+'/web/tasks/api.php').json()['tasks'])
    marker=fixture/'task'
    if phase=='install':
        name='Collect sketches '+secrets.token_hex(4)
        add(name)
        marker.write_text(name)
    name=marker.read_text()
    assert any(row['name']==name for row in api.get(origin+'/web/tasks/api.php').json()['tasks'])
    expect(page.get_by_text(name,exact=False).first).to_be_visible()
    assert api.get(origin+'/site-data/core/',max_redirects=0).status in (403,404)
