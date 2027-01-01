import re


def verify(page,phase,fixture,version):
    origin=page.evaluate('location.origin')
    api=page.context.request
    assert api.get(origin+'/api/v1/health').json()['version']==version
    def rpc(name,**args):
        res=api.post(origin+'/api/v1/invoke/'+name,data=args)
        assert res.ok,(name,res.status)
        return res.json()
    status=rpc('get_sync_status')
    assert status['has_server_token'] and status['e2ee_enabled'] and status['has_e2ee_passphrase']
    title='Prepare the page proofs'
    if phase=='install':
        prefs=rpc('get_preferences')
        prefs['language']='en'
        assert rpc('update_preferences',prefs=prefs)['language']=='en'
        rpc('save_task',cmd=dict(title=title,estimated_mins=30))
        rpc('start_focus',cmd=dict(intention=title,notes='',duration_mins_override=25,skip_breathing=True))
        page.reload(wait_until='domcontentloaded')
        page.get_by_role('button',name=re.compile('^Pause$',re.I)).click()
        page.get_by_role('button',name=re.compile('^Resume$',re.I)).wait_for()
        rpc('abandon_session')
    assert any(item['task']['title']==title for item in rpc('list_tasks'))
    assert 'applied' in rpc('sync_now')
    page.reload(wait_until='domcontentloaded')
    page.locator('aside').get_by_role('button',name='Tasks',exact=True).click()
    page.get_by_text(title,exact=True).first.wait_for()
