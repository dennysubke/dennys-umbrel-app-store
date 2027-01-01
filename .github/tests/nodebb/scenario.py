from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    import os
    password=os.environ.pop('NODEBB_ADMIN_PASSWORD')
    create=True
    page.goto('/login')
    page.wait_for_function('window.app && window.config && window.config.csrf_token')
    page.fill('#username','admin')
    page.fill('#password',password)
    page.click('#login')
    page.wait_for_function('window.app && Number(app.user.uid)>0')
    title='A repair café for the neighborhood'
    if create:
        response=page.evaluate("""async title=>{
          const r=await fetch('/api/v3/topics',{method:'POST',headers:{'Content-Type':'application/json','x-csrf-token':config.csrf_token},body:JSON.stringify({cid:2,title,content:'Bring a broken lamp, a small appliance or your favorite chair. We meet in the workshop on Saturday at ten. Who can bring a soldering iron?'})});return r.status} """,title)
        assert response in [200,201],response
    page.goto('/recent')
    page.get_by_text(title,exact=True).first.wait_for()
    def snap(name):
        page.evaluate('document.fonts.ready')
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    page.wait_for_function("!document.querySelector('#nprogress')")
    snap('recent')
    page.get_by_text(title,exact=True).first.click()
    page.wait_for_url('**/topic/**')
    page.locator('[component="post/content"]').filter(has_text='soldering iron').first.wait_for()
    page.wait_for_function("!document.querySelector('#nprogress')")
    snap('topic')
    page.goto('/categories')
    page.get_by_text('General Discussion',exact=True).first.wait_for()
    page.wait_for_function("!document.querySelector('#nprogress')")
    snap('categories')
    browser.close()
