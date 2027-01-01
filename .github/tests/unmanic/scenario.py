from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    phase='install'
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
    for name,label in [('settings-library','Harbour films'),('dashboard','Pending Tasks'),('settings-workers','Night shift')]:
        page.goto('/unmanic/ui/'+name)
        try:
            page.get_by_text(label,exact=False).first.wait_for(timeout=20000)
            page.locator('.q-inner-loading:visible').first.wait_for(state='hidden')
            page.locator('.q-notification:visible').first.wait_for(state='hidden')
            if name=='dashboard':page.get_by_text('There are no workers',exact=False).first.wait_for(state='hidden')
            page.evaluate('document.fonts.ready')
            page.screenshot(path='screens/'+name+'.png',animations='disabled')
        except Exception:
            print('not ready',name,flush=True)
            if not page.locator('input').count():page.screenshot(path='screens/check-'+name+'.png')
