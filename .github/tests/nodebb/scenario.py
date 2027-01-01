import sys


def verify(page, phase, fixture, version):
    password=sys.stdin.readline().strip()
    assert password and version=='4.17.4'
    create=phase=='install'
    page.goto('/login')
    page.wait_for_function('window.app && window.config && window.config.csrf_token')
    page.fill('#username','admin')
    page.fill('#password',password)
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/login')) as auth:
        page.click('#login')
    print('Login HTTP status:',auth.value.status,'cookie issued:',bool(auth.value.header_values('set-cookie')))
    assert auth.value.ok
    page.wait_for_function('window.app && Number(app.user.uid)>0')
    title='A repair café for the neighborhood'
    if create:
        response=page.evaluate("""async title=>{
          const r=await fetch('/api/v3/topics',{method:'POST',headers:{'Content-Type':'application/json','x-csrf-token':config.csrf_token},body:JSON.stringify({cid:2,title,content:'Bring a broken lamp, a small appliance or your favorite chair. We meet in the workshop on Saturday at ten. Who can bring a soldering iron?'})});return r.status} """,title)
        assert response in [200,201],response
    page.goto('/recent')
    page.get_by_text(title,exact=True).first.wait_for()
    page.get_by_text(title,exact=True).first.click()
    page.wait_for_url('**/topic/**')
    page.locator('[component="post/content"]').filter(has_text='soldering iron').first.wait_for()
    page.wait_for_function("!document.querySelector('#nprogress')")
