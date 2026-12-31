import sys,time
from pathlib import Path

def send(p,token,title):
    payload={'listen_type':'single','payload':[{'listened_at':int(time.time())-12,'track_metadata':{'artist_name':'The Paper Kites Club','track_name':title,'release_name':'Station North','additional_info':{'duration':200}}}]}
    r=p.request.post('/1/submit-listens',data=payload,headers={'Authorization':'Token '+token})
    print('submission',r.status)
    assert r.ok
    for i in range(35):
        r=p.request.get('http://127.0.0.1:18444/')
        if any(item.get('listen_type')=='single' and any(track['track_metadata']['track_name']==title for track in item['payload']) for item in r.json()):return r.json()
        time.sleep(1)
    raise AssertionError('No delivery')

def verify(p,phase,fixture,version):
    owner=sys.stdin.readline().strip()
    token=sys.stdin.readline().strip()
    try:
        pw=p.locator('input[type=password]:visible')
        pw.wait_for()
        p.locator('input:not([type=password]):visible').first.fill('admin')
        pw.fill(owner)
        p.get_by_role('button',name='Log in',exact=True).click()
        pw.wait_for(state='hidden',timeout=12000)
        for name in ['Studio Radio','Listening Journal']:
            p.get_by_role('heading',name=name,exact=True).first.wait_for()
        title='Midnight Platform' if phase=='install' else 'Departure Board'
        items=send(p,token,title)
        assert any(track['track_metadata']['track_name']==title for item in items for track in item.get('payload',[]))
        p.goto('/')
        p.get_by_text(title,exact=True).first.wait_for()
        print(phase,'authenticated and delivered listening event')
    except Exception as exc:
        print(phase,type(exc).__name__,'failed at',exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,[role=alert]')])
        raise AssertionError('Multi-Scrobbler browser check failed') from None
