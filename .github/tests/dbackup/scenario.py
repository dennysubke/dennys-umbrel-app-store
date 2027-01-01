import json, re, time
from playwright.sync_api import expect


def job(source,destination,key):
    return dict(name='Letterpress orders',schedule='0 3 * * *',enabled=False,sources=[dict(configId=source,priority=0,path='/')],destinations=[dict(configId=destination,priority=0,retention=json.dumps(dict(mode='SIMPLE',simple=dict(keepCount=10))))],encryptionProfileId=key,compression='GZIP')


def done(fetch,limit=120):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        data=fetch()
        if data['status']=='Success':return data
        if data['status'] in ('Partial','Failed','Cancelled'):raise AssertionError('Backup or restore did not complete')
        time.sleep(1)
    raise TimeoutError('Execution timed out')


def exercise(page,phase,password,shot):
    origin=page.evaluate('location.origin')
    def request(path,body=None):
        url=origin+'/api/'+path
        r=page.request.get(url) if body is None else page.request.post(url,headers={'origin':origin},data=body)
        assert r.ok,(path.split('/')[0],r.status)
        return r.json()
    def run(path,data):
        execution=request(path,data)['executionId']
        return done(lambda:request('executions/'+execution)['data']),execution
    def button(name):return page.get_by_role('button',name=name,exact=True).first
    def visit(path):page.goto(origin+'/dashboard/'+path,wait_until='domcontentloaded')
    if phase=='install':
        page.get_by_role('button',name=re.compile('^Start fresh')).click()
        page.get_by_label('Name',exact=True).fill('Mira West')
    page.get_by_label('Email',exact=True).fill('mira@example.test')
    page.get_by_label('Password',exact=True).fill(password)
    button('Create account' if phase=='install' else 'Sign in').click()
    page.wait_for_url(origin+'/dashboard**')
    assert request('auth/get-session')['user']['email']=='mira@example.test'
    if phase=='install':
        visit('vault?tab=encryption')
        button('New key').click()
        page.get_by_label('Name',exact=True).fill('Studio archive')
        button('Create key').click()
        button('Later').click()
        page.get_by_title('Studio archive',exact=True).first.wait_for()
        keys=request('vault/keys')['data']
        key=next(k['id'] for k in (keys if isinstance(keys,list) else keys['keys']) if k['name']=='Studio archive')
        def folder(name,path,role):
            return request('adapters',dict(name=name,type='storage',adapterId='local-filesystem',storageRole=role,config=dict(basePath=path)))['id']
        src=folder('Print studio','/data/studio','SOURCE')
        dest=folder('Local archive','/data/archive','DESTINATION')
        task=request('jobs',job(src,dest,key))
        backup,execution=run('jobs/'+task['id']+'/run',{})
        assert backup['path']
        run('storage/'+dest+'/restore',dict(file=backup['path'],scope='files',directoryMapping=[dict(entryId=task['sources'][0]['id'],targetConfigId=dest,targetPath='restored',selected=True)]))
        visit('history/run?id='+execution)
        page.get_by_text('Done',exact=True).first.wait_for()
        shot('run')
    visit('jobs')
    button('Letterpress orders').wait_for()
    shot('jobs')
    visit('connections?tab=destinations')
    page.get_by_text('Local archive',exact=True).first.wait_for()
    shot('archive')
    print(phase,'verified')


if __name__=='__main__':
    from browser import launch,sync_playwright
    import secrets
    with sync_playwright() as pw:
        b=launch(pw)
        page=b.new_page(locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2)
        base='http://127.0.0.1:6955/'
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
            if page.url.split('?')[0] in [base+'dashboard/jobs',base+'dashboard/connections']:
                page.screenshot(path='screens/error.png',mask=[page.locator('input,textarea,[role=dialog]')])
            raise
        finally:b.close()
