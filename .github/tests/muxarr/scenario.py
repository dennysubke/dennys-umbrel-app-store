import re, secrets, time

def observe(p):
    p.add_init_script("""window.renderFrames=0;
        const Native=window.WebSocket;
        window.WebSocket=class extends Native {constructor(...a){super(...a);
          if(this.url.includes('/_blazor'))this.addEventListener('message',()=>{window.renderFrames++})}}
        """)
    p.reload()

def interactive(p,selector):
    p.wait_for_function("""s=>Array.from(document.querySelectorAll(s)).some(el=>
        el.offsetWidth && Object.keys(el).some(key=>key.startsWith('_blazorEvents_')))""",arg=selector)

def bind(p,field,value):
    field.wait_for()
    field.fill(value)
    start=p.evaluate('window.renderFrames')
    field.blur()
    p.wait_for_function('start=>window.renderFrames>start',arg=start,timeout=10000)
    assert field.input_value()==value

def setup(p,password):
    p.get_by_text('Welcome to Muxarr',exact=True).wait_for()
    interactive(p,'input[type=password]')
    p.locator('button.btn-primary:visible').filter(has_text='Next').click()
    p.get_by_text('Password is required.',exact=True).wait_for()
    assert p.locator('input[type=text]').first.input_value()=='admin'
    for i in range(2):bind(p,p.locator('input[type=password]').nth(i),password)
    p.locator('button.btn-primary:visible').filter(has_text='Next').click()
    p.get_by_text('Connect Sonarr & Radarr',exact=True).wait_for(timeout=10000)
    p.locator('button:visible').filter(has_text='Skip').click()
    p.locator('button:visible').filter(has_text='Create Profile').click()
    p.wait_for_url(re.compile('/(settings/profile|login)'),timeout=15000)
    print('setup saved')

def login(p,password):
    p.goto('/settings/profile/0')
    p.locator('#username').fill('admin')
    p.locator('#password').fill(password)
    assert p.locator('#username').input_value()=='admin' and p.locator('#password').input_value()==password
    with p.expect_response(lambda r:r.url.endswith('/api/auth/login')) as result:
        p.locator('button:visible').filter(has_text='Sign in').click()
    assert result.value.headers.get('location')=='/'
    p.wait_for_url(re.compile('/$'))
    print('signed in')

def profile(p):
    p.goto('/settings/profile/0')
    p.locator('#profile-name').wait_for()
    interactive(p,'#profile-name')
    p.locator('button:visible').filter(has_text='Add Directory').click()
    p.locator('.modal .btn-close').click(timeout=10000)
    folder=p.locator('.input-group input[type=text]:visible').first
    bind(p,p.locator('#profile-name'),'Coastal edits')
    bind(p,folder,'/media')
    p.locator('button:visible').filter(has_text='Save Settings & Scan').click()
    p.wait_for_url(re.compile('/settings$'),timeout=15000)
    print('profile saved')

def scan(p):
    for _ in range(22):
        p.goto('/library')
        link=p.locator('a[href^="/library/"]').filter(has_text='Coast').first
        try:link.wait_for(timeout=1700);break
        except Exception:continue
    else:raise AssertionError('missing media')
    link.click()
    p.get_by_text('Media Tracks',exact=True).wait_for()
    print('tracks',p.locator('body').inner_text().lower().count('aac'))

def capture(p,mode,shot):
    password=secrets.token_urlsafe(24)
    observe(p)
    setup(p,password)
    login(p,password)
    profile(p)
    scan(p)
    shot('tracks')
