import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

state = Path(os.environ['ESPO_TEST_STATE'])
origin = os.environ['ESPO_ORIGIN']
file_text = 'Notes from the EspoCRM installation test.\n'

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(base_url=origin)
    page.set_default_timeout(45_000)
    assert page.request.get('/api/v1/Contact').status == 401
    for path in ('/data/config-internal.php', '/data/config.php'):
        assert page.request.get(path).status in (403, 404)

    welcomes = []

    def listen(socket):
        url = urlsplit(socket.url)
        if url.scheme == 'wss' and url.netloc == urlsplit(origin).netloc and url.path == '/wss':
            def on_frame(payload):
                frame = json.loads(payload)
                if isinstance(frame, list) and frame[:1] == [0]:
                    welcomes.append(True)
            socket.on('framereceived', on_frame)

    page.on('websocket', listen)
    page.goto('/')
    page.locator('#field-userName').fill('admin')
    page.locator('#field-password').fill((state / 'password').read_text().strip())
    with page.expect_response(lambda response: '/api/v1/App/user' in response.url) as login:
        page.locator('#btn-login').click()
    assert login.value.ok and login.value.json()['user']['userName'] == 'admin'
    page.locator('#btn-login').wait_for(state='detached')
    for _ in range(90):
        if welcomes:
            break
        page.wait_for_timeout(500)
    assert welcomes, 'The authenticated browser did not receive a WebSocket welcome'

    def create(entity, data):
        return page.evaluate('([entity, data]) => Espo.Ajax.postRequest(entity, data)', [entity, data])['id']

    if sys.argv[1] == 'create':
        account = create('Account', {'name': 'Harbor Studio'})
        contact = create('Contact', {'firstName': 'Robin', 'lastName': 'Harbor', 'accountId': account})
        upload = page.evaluate('text => "data:text/plain;base64," + btoa(text)', file_text)
        attachment = create('Attachment', {'name': 'notes.txt', 'type': 'text/plain', 'parentType': 'Document',
                                           'field': 'file', 'file': upload})
        document = create('Document', {'name': 'Meeting notes', 'publishDate': '2026-01-15', 'fileId': attachment})
        (state / 'records.json').write_text(json.dumps([account, contact, attachment, document]))

    account, contact, attachment, document = json.loads((state / 'records.json').read_text())
    page.goto('/#Contact/view/' + contact)
    expect(page.locator('.page-header')).to_contain_text('Robin Harbor')
    record = page.evaluate('id => Espo.Ajax.getRequest("Contact/" + id)', contact)
    assert record['accountId'] == account and record['accountName'] == 'Harbor Studio'
    record = page.evaluate('id => Espo.Ajax.getRequest("Document/" + id)', document)
    assert record['fileId'] == attachment
    download = page.request.get('/?entryPoint=download&id=' + attachment)
    assert download.ok and download.body() == file_text.encode()
    browser.close()
