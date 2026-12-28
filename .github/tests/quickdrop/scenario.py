"""Check first-run protection and verify the actual downloaded bytes."""
import secrets
import time
from urllib.parse import urlsplit
from uuid import UUID, uuid4
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    marker = fixture / 'transfer-id'
    data = b'Blue hour at the harbor.'
    if phase == 'install':
        page.goto('/admin/setup')
        password = secrets.token_hex(18) + '!Aa9'
        page.locator('#adminPassword').fill(password)
        page.locator('#confirmPassword').fill(password)
        with page.expect_response(lambda r: r.request.method == 'POST' and r.url.endswith('/admin/setup')) as setup:
            page.locator('#setupForm button[type=submit]').click()
        assert setup.value.status in (302, 303)
        page.goto('/file/upload')
        expect(page.locator('#dropZone')).to_be_visible()
        token = page.locator('input[name=_csrf]').first.input_value()
        u = urlsplit(page.url)
        uid = str(uuid4())
        response = api.post('/api/file/upload-chunk', headers={'X-XSRF-TOKEN': token, 'Origin': f'{u.scheme}://{u.netloc}'},
                            multipart={'file': {'name': 'harbor.txt', 'mimeType': 'text/plain', 'buffer': data},
                                       'fileName': 'harbor.txt', 'chunkNumber': '0', 'totalChunks': '1',
                                       'fileSize': str(len(data)), 'uploadId': uid})
        assert response.status == 202, response.status
        for _ in range(25):
            job = api.get('/api/file/upload-status/' + uid).json()
            if job['status'] != 'processing':
                break
            time.sleep(1)
        assert job['status'] == 'complete'
        marker.write_text(str(UUID(job['uuid'])))
    assert api.get('/admin/setup', max_redirects=0).status in (302, 303)
    download = api.get('/file/download/' + marker.read_text())
    assert download.ok and download.body() == data
