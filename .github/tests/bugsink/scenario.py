import json
import os
from urllib.parse import urlsplit
import time
import traceback
import uuid
from playwright.sync_api import expect


def send_error(api, key, operation, project=1):
    try:
        operation()
    except (ValueError, KeyError, ZeroDivisionError) as error:
        frames = [{'filename': os.path.basename(frame.filename), 'function': frame.name, 'lineno': frame.lineno,
                   'context_line': frame.line, 'in_app': True}
                  for frame in traceback.extract_tb(error.__traceback__)]
        event = {'event_id': uuid.uuid4().hex, 'timestamp': time.time(), 'platform': 'python',
                 'release': 'catalog@1.2.0', 'environment': 'staging', 'level': 'error',
                 'exception': {'values': [{'type': type(error).__name__, 'value': str(error),
                                           'stacktrace': {'frames': frames}}]}}
        data = '\n'.join([json.dumps({'event_id': event['event_id']}),
                          json.dumps({'type': 'event'}), json.dumps(event), ''])
        result = api.post(f'/api/{project}/envelope/', data=data, max_redirects=0, headers={
            'Content-Type': 'application/x-sentry-envelope',
            'X-Sentry-Auth': 'Sentry sentry_version=7, sentry_key=' + key})
        assert result.status == 200, result.status


def verify(page, phase, fixture, version):
    page.goto('/accounts/login/')
    page.fill('#id_username', 'admin@example.invalid')
    page.fill('#id_password', os.environ.pop('INITIAL_LOGIN'))
    page.locator('form[action*=login] button').click()
    page.wait_for_url(lambda url: '/accounts/login' not in url)
    if phase == 'install':
        page.goto('/projects/new/')
        page.fill('#id_name', 'Catalog')
        page.locator('button[name=action]').click()
        page.wait_for_url('**/projects/1/sdk-setup/**')
        dsn = page.locator('.js-copy-source').first.inner_text()
        key = urlsplit(dsn.strip()).username
        assert key
        client = page.context.browser.new_context(base_url=page.evaluate('location.origin'))
        try:
            for operation in [lambda: int('XL'), lambda: {}['sku'], lambda: 10 / 0]:
                send_error(client.request, key, operation)
        finally:
            client.close()
    for _ in range(15):
        page.goto('/issues/1/')
        if 'ZeroDivisionError' in page.locator('body').inner_text():
            break
        page.wait_for_timeout(1000)
    expect(page.locator('body')).to_contain_text('ZeroDivisionError')
    if phase == 'install':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1330, 'height': 637})

        def shoot(n):
            page.mouse.move(0, 0)
            page.wait_for_timeout(850)
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        warning = page.locator('form[action*="silence-email-system-warning"] button')
        warning.click()
        expect(warning).to_have_count(0)
        shoot(1)
        page.locator('a[href*="/issues/issue/"]').filter(has_text='ZeroDivisionError').first.click()
        page.wait_for_load_state('domcontentloaded')
        shoot(2)
        client = page.context.browser.new_context(base_url=page.evaluate('location.origin'))
        try:
            for i, name in enumerate(['Inventory Sync', 'Shipping', 'Checkout'], 2):
                page.goto('/projects/new/')
                page.fill('#id_name', name)
                page.locator('button[name=action]').click()
                page.wait_for_url(f'**/projects/{i}/sdk-setup/**')
                dsn = page.locator('.js-copy-source').first.inner_text()
                send_error(client.request, urlsplit(dsn.strip()).username, lambda: {}['sku'], i)
        finally:
            client.close()
        page.wait_for_timeout(2400)
        page.goto('/projects/')
        expect(page.get_by_text('Checkout', exact=True).first).to_be_visible()
        shoot(3)
