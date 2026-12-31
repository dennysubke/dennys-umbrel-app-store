import os,time,json
from pathlib import Path
def send(p,token,title):
    payload={'listen_type':'single','payload':[{'listened_at':int(time.time())-12,'track_metadata':{'artist_name':'The Paper Kites Club','track_name':title,'release_name':'Station North','additional_info':{'duration':200}}}]}
    r=p.request.post('/1/submit-listens',data=payload,headers={'Authorization':'Token '+token})
    print('submission',r.status)
    for i in range(35):
        r=p.request.get(os.environ['RECEIVER'])
        if title in r.text():return True
        time.sleep(1)
    return False

def capture(p,mode,shot):
    owner=os.environ['ADMIN_SETUP_PW']
    p.locator('input[type=password]:visible').wait_for(timeout=15000)
    pw=p.locator('input[type=password]:visible')
    pw.wait_for()
    p.locator('input:not([type=password]):visible').first.fill('admin')
    pw.fill(owner)
    p.get_by_role('button',name='Log in',exact=True).click()
    pw.wait_for(state='hidden',timeout=12000)
    token=json.loads(Path('state/endpointlz.json').read_text())[0]['data']['token']
    print('received',send(p,token,'Midnight Platform'))
    p.goto('/')
    p.get_by_text('Midnight Platform',exact=True).first.wait_for()
    shot('live')
    for link in p.locator('a[href*="components/"]').all():
        href=link.get_attribute('href')
        if 'blackbox' in href.lower():
            p.goto(href)
            p.get_by_text('Listening Journal',exact=True).first.wait_for()
            try:p.wait_for_load_state('networkidle',timeout=4000)
            except Exception:pass
            shot('delivery');break
    p.goto('/jobs/new')
    p.get_by_text('Upload a file',exact=True).first.wait_for()
    fields=p.locator('input:not([type]):visible,input[type=text]:visible')
    if fields.count()>=2:
        fields.first.fill('Summer listening archive')
        fields.last.fill('Summer radio')
    shot('archive')
