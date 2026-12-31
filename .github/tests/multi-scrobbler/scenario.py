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
    shot('signin')
    pw=p.locator('input[type=password]:visible')
    pw.wait_for()
    p.locator('input:not([type=password]):visible').first.fill('admin')
    pw.fill(owner)
    p.get_by_role('button',name='Log in',exact=True).click()
    pw.wait_for(state='hidden',timeout=12000)
    token=json.loads(Path('state/endpointlz.json').read_text())[0]['data']['token']
    print('received',send(p,token,'Midnight Platform'))
    for path,name in [('/','home'),('/jobs','jobs'),('/jobs/new','import'),('/mirrors','mirrors')]:
        p.goto(path)
        try:p.wait_for_load_state('networkidle',timeout=5500)
        except Exception:pass
        print(name,p.locator('h1,h2,h3').all_text_contents()[:6])
        shot(name)
