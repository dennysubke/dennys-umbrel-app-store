def verify(page, phase, fixture, version):
    import os
    from datetime import date
    api = page.context.request
    assert api.get('/config').ok
    page.wait_for_function("document.title === 'SpendSpentSpent'")
    headers = {'x-version': version, 'x-timezone': 'UTC'}
    credentials = dict(email='robin@example.org', password=os.environ.pop('APP_TEST_PASS'))
    if phase == 'install':
        assert api.post('/SignUp', headers=headers, data=dict(**credentials, firstName='Robin', lastName='Lake')).ok
    login = api.post('/Login', headers=headers, data=credentials)
    assert login.ok
    token = login.text().strip().strip('"')
    headers['Authorization'] = 'Bearer ' + token
    def get(endpoint):
        response = api.get('/API/' + endpoint, headers=headers)
        assert response.ok, (endpoint, response.status)
        return response.json()
    def post(endpoint, data):
        response = api.post('/API/' + endpoint, headers=headers, data=data)
        assert response.ok, (endpoint, response.status)
    def category(icon):
        if not any(c['icon'] == icon for c in get('Category')):
            post('Category', dict(icon=icon))
        return next(c['id'] for c in get('Category') if c['icon'] == icon)
    if phase == 'install':
        post('Expense', dict(amount=24.75, note='Field guide', date=date.today().isoformat(), category=dict(id=category('books'))))
    assert any(e.get('note') == 'Field guide' and float(e['amount']) == 24.75 for e in get('Expense'))
    if phase == 'restart':
        from pathlib import Path
        from datetime import timedelta
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        for i,(icon,note,cost) in enumerate([('food','Lunch',14.25),('train','Rail tickets',46),('groceries_bag','Farmers market',55.80),('music','Concert',48),('gift','Birthday present',22),('gas','Fuel',36.50),('movies','Cinema',17),('electricity','Electric bill',72),('medicine','Pharmacy',19),('internet','Broadband',42),('camera','Film rolls',26),('cloth','Winter hat',21),('water','Water bill',18),('games','Board game',31),('furniture','Reading lamp',65)]):
            cid=category(icon)
            post('Expense',dict(amount=cost,note=note,date=(date.today()-timedelta(days=i//2)).isoformat(),category=dict(id=cid)))
        page.evaluate("""token=>{ for(const [k,v] of Object.entries({server_url:location.origin,token:token,token_type:'usernamePassword'})) localStorage.setItem('flutter.'+k,JSON.stringify(v)) }""",token)
        page.set_viewport_size(dict(width=1200,height=573))
        page.emulate_media(color_scheme='dark')
        page.reload()
        page.wait_for_timeout(12000)
        def shot(n):
            page.mouse.move(2,2)
            page.wait_for_timeout(2200)
            page.screenshot(path=path/f'0{n}.png')
        page.goto('/#/left-column')
        page.wait_for_timeout(4500)
        shot(1)
        page.mouse.click(510,529)
        shot(2)
        page.mouse.click(688,529)
        shot(3)
        page.mouse.click(600,529)
        page.wait_for_timeout(1100)
        page.mouse.click(390,128)
        shot(4)
