import os
import re


def verify(page, phase, fixture, version):
    page.get_by_text(re.compile('Sign in to RSSMonster|Create your account')).first.wait_for()
    api = page.context.request
    password = os.environ.pop('APP_TEST_PASS')
    user = {'username': 'riverreader', 'password': password}
    if phase == 'install':
        assert api.post('/api/auth/register', data=dict(user, password_repeat=password)).ok
    response = api.post('/api/auth/login', data=user)
    assert response.ok
    auth = {'Authorization': 'Bearer ' + response.json()['token']}
    folder = {'name': 'Garden notes', 'query': 'garden'}
    if phase == 'install':
        assert api.post('/api/smartfolders', headers=auth, data={'smartFolders': [folder]}).ok
    result = api.get('/api/smartfolders', headers=auth)
    assert result.ok and 'Garden notes' in result.text()
