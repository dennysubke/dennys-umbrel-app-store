import os,time,json
from pathlib import Path
def send(p,token,title):
    payload={'listen_type':'single','payload':[{'listened_at':int(time.time())-12,'track_metadata':{'artist_name':'The Paper Kites Club','track_name':title,'release_name':'Station North','additional_info':{'duration':200}}}]}
    r=p.request.post('/1/submit-listens',data=payload,headers={'Authorization':'Token '+token})
    print('submission',r.status)
    for i in range(35):
        r=p.request.get(os.environ['RECEIVER'])
        if any(item.get('listen_type')=='single' and any(track['track_metadata']['track_name']==title for track in item['payload']) for item in r.json()):return True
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
    p.get_by_text('Listening Journal',exact=True).first.wait_for()
    shot('dashboard')
    links=p.locator('a[href*="components/"]').evaluate_all('nodes=>nodes.map(n=>n.href)')
    print('details',len(links))
    for i,link in enumerate(links):
        p.goto(link)
        try:p.wait_for_load_state('networkidle',timeout=5000)
        except Exception:pass
        if p.get_by_text('Listening Journal',exact=True).count():shot('activity'+str(i))
