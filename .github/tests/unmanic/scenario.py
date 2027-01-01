def verify(page,phase,fixture,version):
    origin=page.evaluate('location.origin')
    api=page.context.request
    url=origin+'/unmanic/api/v2/'
    def read():
        rows=api.get(url+'settings/libraries').json()['libraries']
        assert rows and rows[0]['id']==1
        return api.post(url+'settings/library/read',data={'id':1}).json()['library_config']
    config=read()
    if phase=='install':
        config.update(name='Harbour films',enable_scanner=True)
        write=api.post(url+'settings/library/write',data={'library_config':config,'plugins':{'enabled_plugins':[]}})
        print('Library update',write.status,flush=True)
        assert write.ok
    result=read()
    assert result['name']=='Harbour films' and result['enable_scanner'] and result['path']=='/library'
    assert api.post(url+'pending/rescan').ok
    assert api.get(url+'pending/rescan/status').ok
    import time
    deadline=time.monotonic()+80
    while time.monotonic()<deadline:
        state=api.get(url+'pending/rescan/status').json()
        if state['state']=='idle' and state['can_rescan']:break
        time.sleep(0.5)
    else: raise AssertionError('Scan did not complete')
    if phase=='install':
        data=dict(id=0,locked=False,name='Night shift',number_of_workers=1,worker_event_schedules=[],tags=[])
        assert api.post(url+'settings/worker_group/write',data=data).ok
    groups=api.get(url+'settings/worker_groups').json()['worker_groups']
    assert any(g['name']=='Night shift' and g['number_of_workers']==1 for g in groups)
    page.goto('/unmanic/ui/settings-library')
    page.get_by_text('Harbour films',exact=False).first.wait_for()
    actual=api.get(url+'version/read').json()['version']
    assert actual.split('~',1)[0]==version
    page.locator('a.footer-link[href$="/unmanic/unmanic/releases"]:visible').filter(has_text=version).wait_for()
    page.goto('/unmanic/ui/settings-workers')
    page.get_by_text('Night shift',exact=False).first.wait_for()
