from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    import os
    password=os.environ.pop('pass')
    fresh=True
    def snap(name):
        page.evaluate('document.fonts.ready')
        assert all(x not in page.locator('body').inner_text() for x in [password,key,'172.26.31.10'])
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    import json,time,urllib.parse
    api=page.context.request
    headers={'Origin':origin}
    assert api.post(origin+'/auth/login',data={'email':'admin@example.org','password':password},headers=headers).ok
    def envelope(kind,message):
        eid=secrets.token_hex(16)
        event=dict(event_id=eid,platform='python',level='error',environment='production',release='atlas@1.2.0',exception={'values':[{'type':kind,'value':message,'stacktrace':{'frames':[dict(filename='tiles.py',function='draw_route',lineno=42)]}}]})
        return '\n'.join(json.dumps(x) for x in [{'event_id':eid},{'type':'event'},event])
    if fresh:
        project=api.post(origin+'/api/projects',data={'name':'Trail Atlas','platform':'python'},headers=headers)
        assert project.status==201
        obj=project.json()
        key=urllib.parse.urlsplit(obj['dsn']).username
        assert key and str(obj['id'])=='1'
        for kind,msg in [('TimeoutError','Elevation lookup exceeded 8s'),('ValueError','Unknown trail marker'),('KeyError','map_tile')]:
            data=envelope(kind,msg)
            assert api.post(origin+'/api/1/envelope/',headers={'Content-Type':'application/x-sentry-envelope','X-Sentry-Auth':'Sentry sentry_version=7, sentry_key='+key},data=data).ok
            for attempt in range(60):
                if api.get(origin+'/api/projects/1/events/sentry/'+json.loads(data.splitlines()[0])['event_id']).ok:break
                time.sleep(.5)
            else:raise AssertionError(kind)
    page.goto(origin+'/projects/1/issues')
    link=page.get_by_role('link',name='KeyError: map_tile')
    link.wait_for()
    snap('issues')
    link.click()
    page.get_by_role('heading',name='Stack Trace').wait_for()
    page.get_by_role('button',name='draw_route tiles.py:42').first.wait_for()
    snap('stack')
    page.goto(origin+'/projects/1/alerts/new?type=new_issue')
    page.get_by_role('textbox').first.wait_for()
    snap('alerts')
