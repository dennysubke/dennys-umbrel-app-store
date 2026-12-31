import re, sys, traceback
from pathlib import Path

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
    detail=link.get_attribute('href') or ''
    assert re.fullmatch('/library/[0-9]+',detail)
    assert p.goto(detail).ok
    p.get_by_text('Media Tracks',exact=True).wait_for()
    print('tracks',p.locator('body').inner_text().lower().count('aac'))

    for language in ('English','French'):
        row=p.locator('tr').filter(has_text=language).filter(has_text=re.compile('AAC',re.I))
        row.first.wait_for()
    p.get_by_text('Preview: Coastal edits',exact=True).wait_for()
    assert 'Coast.mkv' in p.locator('body').inner_text()

def verify(p,phase,fixture,version):
    password=sys.stdin.readline().strip()
    assert len(password)>=32
    try:
        observe(p)
        if phase=='install':setup(p,password)
        login(p,password)
        if phase=='install':profile(p)
        scan(p)
        print(phase,'verified profile preview and bilingual AAC tracks')
    except Exception as exc:
        print(phase,type(exc).__name__,'failed at',[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith("scenario.py")])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code,[role=alert]')])
        raise AssertionError('Muxarr browser check failed') from None
