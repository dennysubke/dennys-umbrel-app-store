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
