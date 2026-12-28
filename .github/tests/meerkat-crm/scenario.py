def verify(page, phase, fixture, version):
    import os, re
    api = page.context.request
    password = os.environ.pop('APP_TEST_PASS')
    if phase == 'install':
        assert api.post('/api/v1/register', data=dict(username='journal', email='journal@example.com', password=password)).ok
        page.reload()
    page.get_by_label(re.compile('username or email', re.I)).fill('journal')
    page.get_by_label(re.compile('password', re.I)).first.fill(password)
    page.get_by_role('button', name=re.compile('login', re.I)).click()
    page.get_by_role('heading', name=re.compile('dashboard', re.I)).wait_for()
    if phase == 'install':
        assert api.post('/api/v1/contacts', data=dict(firstname='Lydia', lastname='Brooks', circles=['Friends'])).ok
    response = api.get('/api/v1/contacts?search=Lydia')
    assert response.ok and response.json()['contacts'][0]['lastname'] == 'Brooks'
