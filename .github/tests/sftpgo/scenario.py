import os,sys,secrets
from browser import launch,sync_playwright
origin=sys.argv[1]
admin=os.environ['SFTPGO_DEFAULT_ADMIN_PASSWORD']
def login(page, area, username, password):
    page.goto('/web/'+area+'/login')
    page.locator('input[name=username]').fill(username)
    page.locator('input[name=password]').fill(password)
    page.locator('#sign_in_submit').click()
    page.wait_for_url('**/web/'+area+('/users*' if area=='admin' else '/files*'))

with sync_playwright() as pw:
    browser=launch(pw)
    api=pw.request.new_context(base_url=origin,http_credentials={'username':'manager','password':admin})
    token=api.get('/api/v2/token').json()['access_token']
    creds={}
    for i,name in enumerate(['river','studio','editor','printshop','archive']):
        creds[name]=secrets.token_hex(24)
        result=api.post('/api/v2/users',headers={'Authorization':'Bearer '+token},data=dict(username=name,password=creds[name],status=1,home_dir='/srv/sftpgo/data/'+name,permissions={'/':['*']},quota_size=(i+1)*1073741824))
        assert result.status==201,result.status
    def snap(label):
        page.evaluate('document.fonts.ready')
        page.screenshot(path='screens/'+label+'.png',animations='disabled')
    for area,user,pwtext in [('admin','manager',admin),('client','river',creds['river'])]:
        page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
        page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
        login(page,area,user,pwtext)
        if area=='admin':
            page.get_by_text('printshop',exact=True).first.wait_for()
            snap('users')
            page.goto('/web/admin/status',wait_until='networkidle')
            snap('status')
        else:
            page.get_by_text('Fieldwork',exact=True).first.wait_for()
            snap('files')
    browser.close()
