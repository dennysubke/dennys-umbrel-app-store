"""Run setup, model streaming and persistence checks through the Umbrel HTTPS gateway."""
import os
import sys
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import Error as BrowserError, sync_playwright

root = Path(os.environ['RUNNER_TEMP']) / 'overtchat-test'
origin = (root / 'origin').read_text().strip()
creating = sys.argv[1] == 'create'
reply = 'OvertChat streamed this reply from the test model.'
password = 'disposable-browser-test-password'

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(args=[f'--host-resolver-rules=MAP {urlsplit(origin).hostname} 127.0.0.1'])
    page = browser.new_page(ignore_https_errors=True, locale='en-US')
    page.set_default_timeout(60000)
    # The shell check already verifies the certificate chain against Umbrel's own CA.
    # Recreating Docker's bridge briefly changes Chromium's host network interfaces.
    for attempt in range(3):
        try:
            page.goto('http://127.0.0.1:4718/', wait_until='domcontentloaded')
            break
        except BrowserError as error:
            if 'net::ERR_NETWORK_CHANGED' not in str(error) or attempt == 2:
                raise
            time.sleep(1)
    expected_setup = page.evaluate('async () => (await fetch("/api/setup")).json()')
    assert expected_setup == {'required': creating}
    if creating:
        page.locator('#setup-code').fill((root / 'code').read_text().strip())
        page.locator('#name').fill('Store Tester')
    page.locator('#email').fill('tester@example.invalid')
    page.locator('#password').fill(password)
    endpoint = '/api/auth/setup-admin' if creating else '/api/auth/sign-in/email'
    with page.expect_response(lambda r: r.url == origin + endpoint and r.request.method == 'POST') as exchange:
        page.locator('button[type=submit]').click()
    assert exchange.value.ok, f'Authentication returned {exchange.value.status}'
    page.wait_for_url(origin + '/')

    def api(path, body=None, stream=False):
        return page.evaluate('''async ({path, body, stream}) => {
          const response = await fetch(path, body ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)} : {});
          if (!response.ok) throw Error(path + ' returned ' + response.status);
          return stream ? response.text() : response.json();
        }''', {'path': path, 'body': body, 'stream': stream})

    assert api('/api/setup') == {'required': False}
    assert api('/api/auth/get-session')['user']['role'] == 'admin'
    if creating:
        project = api('/api/projects', {'name': 'Umbrel install test'})['project']
        model = api('/api/model-configs', {
            'label': 'Test model', 'providerId': 'custom', 'apiFormat': 'openai-chat',
            'baseUrl': 'http://ollama_ollama_1:11434/v1', 'model': 'umbrel-test-model',
            'toolCallingEnabled': False,
        })['modelConfig']
        chat_id = str(uuid.uuid4())
        events = api('/api/chat', {
            'chatId': chat_id, 'modelConfigId': model['id'], 'projectId': project['id'],
            'webSearchEnabled': False, 'messages': [{'id': str(uuid.uuid4()), 'role': 'user',
                'parts': [{'type': 'text', 'text': 'Confirm the model connection.'}]}],
        }, stream=True)
        assert reply in events, 'The browser did not receive the model reply over the chat stream.'
        (root / 'chat').write_text(chat_id)
    chat_id = (root / 'chat').read_text().strip()
    messages = api(f'/api/chat/{chat_id}/messages')['messages']
    assert any(msg['role'] == 'assistant' and any(part.get('text') == reply for part in msg['parts']) for msg in messages)
    assert any(project['name'] == 'Umbrel install test' for project in api('/api/projects')['projects'])
    page.goto(origin + '/chat/' + chat_id, wait_until='domcontentloaded')
    page.get_by_text(reply, exact=True).first.wait_for()
    browser.close()
