import os


def verify(page, phase, fixture, version):
    api = page.request
    headers = {'Origin': page.evaluate('location.origin')}
    assert 0 < len(os.environ['SAFEBUCKET_TEST_PASS']) <= 72
    path = '/api/v1/buckets'
    assert api.get(path).status in (401, 403)
    login = api.post('/api/v1/auth/login', data={
        'email': 'admin@safebucket.local',
        'password': os.environ.pop('SAFEBUCKET_TEST_PASS'),
    })
    assert login.status == 200, login.status
    if phase == 'install':
        created = api.post(path, headers=headers, data={'name': 'Studio archive'})
        assert created.status == 201
        files = path + '/' + created.json()['id'] + '/files'
        slot = api.post(files, headers=headers, data={'name': 'Field notes.txt', 'size': 5})
        assert slot.status == 201
        item = slot.json()
        uploaded = page.evaluate("""async t => {
            let url, init;
            const file = new File(['hello'], 'Field notes.txt');
            if (t.method === 'post') {
                url = t.url;
                const body = new FormData();
                for (const fields of t.body) for (const [k,v] of Object.entries(fields)) body.append(k,v);
                body.append('file',file);
                init = {method:'POST',body};
            } else {
                url = t.parts[0].url;
                init = {method:'PUT',body:file,headers:t.parts[0].headers || {}};
            }
            if (new URL(url).origin !== location.origin) return 0;
            return (await fetch(url,init)).status;
        }""", item)
        assert 200 <= uploaded < 300, uploaded
        assert api.post(files + '/' + item['id'] + '/versions/' + item['version_id'] + '/confirm', headers=headers).status == 204
    assert 'Studio archive' in api.get(path).text()
    page.goto('/')
    page.get_by_text('Studio archive', exact=True).first.click()
    page.get_by_text('Field notes.txt', exact=True).first.wait_for()
    if phase == 'restart':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1600, 'height': 820})
        for name in ['Design studies', 'Travel journals', 'Winter photography']:
            assert api.post('/api/v1/buckets', headers=headers, data={'name': name}).status == 201
        for i, url in enumerate([None, '/', '/activity', '/admin/dashboard', '/settings/preferences'], 1):
            if url:
                page.goto(url)
            page.wait_for_timeout(1400)
            page.screenshot(path=path / f'{i}.png')
