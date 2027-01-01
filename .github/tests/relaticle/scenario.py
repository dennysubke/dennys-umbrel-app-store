import sys,secrets


def verify(page,phase,fixture,version):
    password=sys.stdin.readline().strip()
    assert password and version=='3.25.4'
    fresh=phase=='install'
    origin=page.evaluate('location.origin')
    import re
    page.goto(origin+'/app/login')
    def field(name):return page.locator('[id="form.'+name+'"]')
    def go(name):page.locator('button:visible').filter(has_text=re.compile('^\\s*'+re.escape(name)+'\\s*$')).first.click()
    page.on('response',lambda r:print('XHR status',r.status) if r.request.resource_type in ('xhr','fetch') else None)
    page.on('requestfailed',lambda r:print('blocked',r.request.resource_type,r.url.startswith(origin+'/')) if r.request.resource_type in ('xhr','fetch','script') else None)
    def ready():page.wait_for_function("window.Livewire?.all().length && window.Alpine && !document.querySelector('[x-load][x-ignore]')")
    def describe(resp):
        if resp.request.method!='POST':return
        headers=resp.request.all_headers()
        print('post',resp.status,'livewire' in resp.url,headers.get('origin')==origin,headers.get('referer','').startswith(origin+'/'),headers.get('sec-fetch-site')=='same-origin','x-livewire' in headers,'x-frame-options' in resp.headers,'x-powered-by' in resp.headers)
        if resp.status==403:
            text=resp.text().lower()
            print('response flags',[word for word in ('forbidden','invalid signature','csrf','unauthorized','nginx','umbrel','laravel','origin','passkey','expired','filament','livewire','invalid','blocked','session') if word in text])
    page.on('response',describe)
    ready()
    field('email').fill('editor@example.org')
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.startswith(origin+'/')) as post:
        field('email').blur()
    assert post.value.ok
    page.wait_for_function("window.Livewire.all().some(c=>c.$wire?.data?.email==='editor@example.org')")
    page.locator('button[type=submit]:visible').first.click()
    page.wait_for_timeout(2500)
    print('password visible',field('password').is_visible())
    return
    page.locator('button[type=submit]:visible').first.click()
    if fresh:
        field('name').fill('Amber Studio')
        field('name').blur()
        field('slug').fill('amber-studio')
        go('Continue')
        page.get_by_text('How did you hear about us?',exact=True).first.wait_for()
        go('Continue')
        page.wait_for_url('**/amber-studio/setup*')
        page.locator('[for$="onboarding_use_case-other"]').click()
        go('Continue')
        go('Get started')
        page.wait_for_url(re.compile('/app/amber-studio(?:/(?!setup)|$)'))
    else:page.wait_for_url(re.compile('/app/amber-studio(?:/|$)'))
    page.goto(origin+'/app/amber-studio/companies')
    if fresh:
        for name in ['Harbor Textiles','Willow Ceramics','Northlight Press']:
            go('New company')
            page.locator('[id="mountedActionSchema0.name"]').fill(name)
            go('Create')
            page.get_by_text(name,exact=True).first.wait_for()
    page.get_by_text('Harbor Textiles',exact=True).first.wait_for()
