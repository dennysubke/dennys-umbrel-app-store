import secrets
from browser import launch, sync_playwright


def pages(boot):
    return {p['title']:p['id'] for p in boot['pages']}


def capture(page):
    origin='http://127.0.0.1:6954'
    page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') else r.abort())
    def post(path,data):
        r=page.request.post(origin+'/api/'+path,data=data,headers={'origin':origin,'accept-language':'en-US'})
        print(path,r.status)
        assert r.ok
    post('auth/register',dict(name='Iris Bell',email='iris@example.test',password=secrets.token_urlsafe(27)))
    post('command',dict(action='profile.onboarded'))
    ids=pages(page.request.get(origin+'/api/bootstrap').json())
    def shot(name):
        page.mouse.move(1,1)
        page.evaluate('document.fonts.ready')
        assert not page.locator('input[type=password]:visible').count()
        assert len(page.locator('body').inner_text())>100
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    page.goto(origin+'/#page='+ids['Product roadmap'])
    tabs=page.locator('.database-tabs')
    tabs.get_by_text('Board',exact=True).wait_for()
    page.wait_for_function("() => document.body.innerText.includes('Prepare the release') || [...document.querySelectorAll('input')].some(i=>i.value==='Prepare the release')")
    shot('table')
    tabs.get_by_text('Board',exact=True).click()
    page.locator('.board-column').first.wait_for()
    page.get_by_text('Simplify onboarding',exact=True).first.wait_for()
    shot('board')
    page.goto(origin+'/#page='+ids['Team handbook'])
    page.get_by_text('Our weekly rhythm',exact=True).first.wait_for()
    shot('handbook')


if __name__=='__main__':
    with sync_playwright() as pw:
        b=launch(pw)
        page=b.new_page(locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,service_workers='block')
        try:
            capture(page)
        except Exception:
            if page.locator('.database-tabs:visible').count() and not page.locator('[role=dialog]:visible').count():
                page.screenshot(path='screens/error.png',mask=[page.locator('input,textarea')])
            raise
        finally:
            b.close()
