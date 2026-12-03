"""Exercise the local OIDC flow, live updates and private media across a restart."""
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

state = Path(os.environ['RUNNER_TEMP']) / 'docs'
origin = (state / 'origin').read_text().strip()
creds = json.loads((state / 'credentials.json').read_text())
marker = 'The editorial team meets on Friday.'
attachment = b'The illustrated edition is ready for review.\n'


def sign_in(page):
    page.goto(origin)
    login = page.get_by_role('button', name=re.compile(r'^(start writing|sign in|proconnect login)$', re.I))
    login.or_(page.get_by_role('link', name='Sign in', exact=True)).first.click()
    page.locator('input[name="username"]').fill(creds['defaultUsername'])
    page.locator('input[name="password"]').fill(creds['defaultPassword'])
    page.locator('button[type="submit"],input[type="submit"]').first.click()
    page.wait_for_url(lambda url: url.startswith(origin + '/') and '/auth/' not in url and '/api/' not in url)
    response = page.request.get(origin + '/api/v1.0/users/me/')
    assert response.ok, response.status
    if response.json()['is_first_connection']:
        tour = page.get_by_test_id('onboarding-modal')
        expect(tour).to_be_visible()
        with page.expect_response(lambda r: '/users/onboarding-done/' in r.url) as finished:
            page.get_by_role('button', name=re.compile('skip', re.I)).click()
        assert finished.value.ok, finished.value.status
        expect(tour).to_be_hidden()


def check_attachment(context, url):
    response = context.request.get(url)
    assert response.ok and response.body() == attachment, response.status
    head = context.request.head(url)
    assert head.ok and int(head.headers['content-length']) == len(attachment), head.status


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=[f'--host-resolver-rules=MAP {urlsplit(origin).hostname} 127.0.0.1'])
    # host.sh verifies the certificate and hostname with the disposable Umbrel CA.
    context = browser.new_context(ignore_https_errors=True, locale='en-US')
    page = context.new_page()
    page.set_default_timeout(45000)
    sign_in(page)
    if sys.argv[1] == 'write':
        page.goto(origin + '/docs/new/?title=Editorial+calendar')
        page.wait_for_url(re.compile(r'/docs/[0-9a-f-]{36}/?'))
        document = page.url
        editor = page.locator('.ProseMirror[contenteditable="true"]').first
        expect(editor).to_be_visible(timeout=60000)
        editor.click()
        page.keyboard.insert_text(marker)
        # A second browser context uses its own IndexedDB and a separate socket.
        second = browser.new_context(ignore_https_errors=True, storage_state=context.storage_state(), locale='en-US')
        other = second.new_page()
        with other.expect_websocket(predicate=lambda ws: '/collaboration/ws/' in ws.url):
            other.goto(document)
        expect(other.locator('.ProseMirror').first).to_contain_text(marker, timeout=60000)
        second.close()
        doc_id = urlsplit(document).path.strip('/').split('/')[-1]
        converted = page.request.get(origin + f'/api/v1.0/documents/{doc_id}/formatted-content/?content_format=markdown')
        assert converted.ok and marker in converted.json()['content'], converted.status
        csrf = next(c['value'] for c in context.cookies() if c['name'] == 'csrftoken')
        upload = page.request.post(origin + f'/api/v1.0/documents/{doc_id}/attachment-upload/',
                                   headers={'X-CSRFToken': csrf, 'Origin': origin},
                                   multipart={'file': {'name': 'editorial-note.txt', 'mimeType': 'text/plain', 'buffer': attachment}})
        assert upload.status == 201, upload.status
        status_url = origin + upload.json()['file']
        for _ in range(60):
            status = page.request.get(status_url).json()
            if status['status'] == 'ready':
                break
            time.sleep(1)
        media = origin + status['file']
        (state / 'document.json').write_text(json.dumps({'document': document, 'media': media}))
    else:
        saved = json.loads((state / 'document.json').read_text())
        media = saved['media']
        page.goto(saved['document'])
        expect(page.locator('.ProseMirror').first).to_contain_text(marker, timeout=60000)
    check_attachment(context, media)
    guest = browser.new_context(ignore_https_errors=True)
    assert guest.request.get(media).status in {401, 403}, 'Private attachment was reachable as a guest'
    assert guest.request.get(origin + '/collaboration/create-ydoc/v1').status == 404
    if sys.argv[1] == 'read':
        page.goto(origin + '/auth/admin/docs/console/')
        expect(page.get_by_role('link', name='Users', exact=True)).to_be_visible(timeout=45000)
    browser.close()
