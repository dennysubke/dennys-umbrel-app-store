import os
import secrets
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright


origin = (Path(os.environ['RUNNER_TEMP']) / 'yuvomi/origin').read_text().strip()
username = 'household-admin'
password = secrets.token_urlsafe(24)
list_name = 'Saturday farmers market'

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    context = browser.new_context(base_url=origin, ignore_https_errors=True, locale='en-US')
    page = context.new_page()
    page.goto('/')
    form = page.locator('#setup-form')
    form.locator('#username').fill(username)
    form.locator('#display_name').fill('Household Admin')
    form.locator('#password').fill(password)
    form.locator('#confirm_password').fill(password)
    with page.expect_response(lambda r: r.url.endswith('/api/v1/auth/login') and r.request.method == 'POST') as logged_in:
        form.locator('button[type=submit]').click()
    assert logged_in.value.ok
    page.wait_for_url(origin + '/')
    assert page.evaluate('window.isSecureContext')
    session = next(c for c in context.cookies() if c['name'] == 'yuvomi.sid')
    assert session['secure'] and session['httpOnly']
    me = context.request.get('/api/v1/auth/me')
    assert me.ok and me.json()['user']['role'] == 'admin'
    response = context.request.post('/api/v1/shopping', data={'name': list_name},
                                    headers={'X-CSRF-Token': logged_in.value.json()['csrfToken']})
    assert response.status == 201, response.status
    list_id = response.json()['data']['id']

    subprocess.run(['bash', '.github/tests/yuvomi/host.sh', 'restart'], check=True)
    lists = context.request.get('/api/v1/shopping')
    assert lists.ok and any(row['id'] == list_id and row['name'] == list_name for row in lists.json()['data'])
    context.close()

    fresh = browser.new_context(base_url=origin, ignore_https_errors=True, locale='en-US')
    page = fresh.new_page()
    page.goto('/')
    login = page.locator('#login-form')
    login.locator('#username').fill(username)
    login.locator('#password').fill(password)
    login.locator('button[type=submit]').click()
    page.wait_for_url(origin + '/')
    assert fresh.request.get('/api/v1/auth/me').json()['user']['username'] == username
    browser.close()
