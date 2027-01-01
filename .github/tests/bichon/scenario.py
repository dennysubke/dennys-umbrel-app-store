import hashlib, re, urllib.request

def first_password():
    url='https://raw.githubusercontent.com/rustmailer/bichon/f931b8e14da0b077b068fca5e254528d309c51bc/crates/core/src/users/mod.rs'
    with urllib.request.urlopen(url,timeout=25) as source:
        data=source.read()
    assert hashlib.sha256(data).hexdigest()=='063255ac63f5049a9d5acf085bc7325b87efeb9e4853b4c715b1905f5f8aa6dd'
    return re.search(r'pub const DEFAULT_ADMIN_PASSWORD: &str = "([^"]+)";',data.decode()).group(1)

from email.message import EmailMessage
from email.policy import SMTP
from datetime import datetime,timezone,timedelta
import base64
from playwright.sync_api import expect


subjects=['North pier field notes','Tide chart for Saturday','Survey route approved','Cove depth readings','Buoy locations','Seabird count','Harbour access','New sonar charts']


def samples():
    out=[]
    for i,subject in enumerate(subjects):
        m=EmailMessage(policy=SMTP)
        m['From']=['Nora Lee <nora@example.test>','Bo Gray <bo@example.test>','Ada Hill <ada@example.test>'][i%3]
        m['To']='coast@example.test'
        m['Date']=datetime.now(timezone.utc)-timedelta(days=i,hours=1)
        m['Subject']=subject
        m['Message-ID']=f'<pier{i}@example.test>'
        m.set_content('Morning team,\n\nThe north pier survey is complete. We counted twelve seals on the sandbar at low tide.\n\nMeet at the boathouse at nine for the next crossing.\n\nNora' if not i else 'Coastal survey update: '+subject+'. Please add this to our field book.')
        out.append(base64.b64encode(m.as_bytes()).decode())
    return out


def indexed(fetch,timeout=140,pause=2):
    import time
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        data=fetch()
        if data['total_items']==len(subjects) and {i['subject'] for i in data['items']}==set(subjects):return data
        time.sleep(pause)
    raise TimeoutError('Mail index not ready')


def exercise(page,phase,password,shot):
    base=page.evaluate('location.origin')
    page.locator('input[autocomplete=username]').fill('admin')
    page.locator('input[autocomplete=current-password]').fill(first_password() if phase=='install' else password)
    page.get_by_role('button',name='Login',exact=True).click()
    if phase=='install':
        for name in ['newPassword','confirmPassword']:
            page.locator('input[name='+name+']').fill(password)
        page.locator('button[type=submit]').click()
    page.get_by_text('Total Emails',exact=True).first.wait_for()
    def api(path,body=None):
        r=page.evaluate("""async ([path,data])=>{
          const session=JSON.parse(localStorage.getItem('f4d3e92d7b1241a8a0b3e7cdb5c5d19d'));
          const r=await fetch('/api/v1/'+path,{method:data?'POST':'GET',headers:{Authorization:'Bearer '+session.accessToken,'Content-Type':'application/json'},body:data?JSON.stringify(data):undefined});
          return {status:r.status,value:r.ok?await r.json():null}
        }""",[path,body])
        assert 200<=r['status']<300,(path.split('/')[0],r['status'])
        return r['value']
    if phase=='install':
        account=api('account',dict(email='coast@example.test',enabled=True,account_type='NoSync',account_name='Coastal survey',use_dangerous=False))
        result=api('import',dict(account_id=account['id'],mail_folder='Expeditions',emls=samples()))
        assert result['success']==len(subjects)
    acct=next(a for a in api('accounts?desc=true')['items'] if a['email']=='coast@example.test')
    fid=next(m['id'] for m in api('list-mailboxes/'+str(acct['id'])+'?remote=false')['mailboxes'] if m['name']=='Expeditions')
    query=dict(filter=dict(account_ids=[acct['id']],mailbox_ids=[fid]),page=1,page_size=50,sort_by='DATE',desc=True)
    indexed(lambda:api('search-messages',query))
    page.goto(base+'/mailbox?account='+str(acct['id'])+'&mailbox='+str(fid))
    page.get_by_title(subjects[0],exact=True).first.click()
    expect(page.frame_locator('iframe[title="Email Content"]').locator('body')).to_contain_text('twelve seals on the sandbar',timeout=30000)

    page.goto(base+'/search')
    box=page.get_by_placeholder(re.compile('^Search emails'))
    box.fill('survey')
    with page.expect_response(lambda r:'/api/v1/search-messages' in r.url and 'survey' in (r.request.post_data or '')) as search:
        box.press('Enter')
    assert search.value.ok
    page.get_by_text(subjects[1],exact=False).first.wait_for()
    box.blur()
    shot('search')
    page.goto(base+'/')
    page.get_by_text('New Emails',exact=True).first.wait_for()
    page.get_by_text('Total Emails',exact=True).first.wait_for()
    page.wait_for_function("() => [...document.querySelectorAll('.recharts-bar-rectangle path')].some(p=>p.getBoundingClientRect().height>2)")
    shot('dashboard')
    print(phase,'mail archive verified')


if __name__=='__main__':
    from browser import launch,sync_playwright
    import secrets
    with sync_playwright() as pw:
        b=launch(pw)
        page=b.new_page(reduced_motion='reduce',locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2)
        base='http://127.0.0.1:6956/'
        page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) else r.abort())
        def shot(name):
            page.mouse.move(1,1)
            page.evaluate('document.fonts.ready')
            assert not page.locator('input[type=password]:visible,[role=dialog]:visible').count()
            assert len(page.locator('body').inner_text())>80
            page.screenshot(path='screens/'+name+'.png',animations='disabled')
        page.goto(base)
        try:
            exercise(page,'install','Q7!'+secrets.token_urlsafe(27),shot)
        except Exception:
            print('forms,dialogs,buttons',*[page.locator(s).count() for s in ['form','[role=dialog]','button']])
            if page.url.split('?')[0] in [base+'mailbox',base+'import',base+'accounts',base+'search',base]:
                page.screenshot(path='screens/error.png',mask=[page.locator('input,textarea,[role=dialog]')])
            raise
        finally:b.close()