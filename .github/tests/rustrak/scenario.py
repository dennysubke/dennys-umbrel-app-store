import sys,secrets


def verify(page,phase,fixture,version):
    password=sys.stdin.readline().strip()
    assert password and version=='0.42.0'
    fresh=phase=='install'
    origin=page.evaluate('location.origin')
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
    # Keep dashboard redirects on the landing tab, sharing only its authenticated context.
    landing=page
    page=landing.context.new_page()
    page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') else r.abort())
    page.goto(origin+'/projects/1/issues')
    link=page.get_by_role('link',name='KeyError: map_tile')
    link.wait_for()
    link.click()
    page.get_by_role('heading',name='Stack Trace').wait_for()
    page.get_by_role('button',name='draw_route tiles.py:42').first.wait_for()
