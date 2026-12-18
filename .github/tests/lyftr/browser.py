"""Exercise the packaged Lyftr UI and native-client API via the HTTPS gateway."""
from datetime import datetime, timezone
from pathlib import Path
import secrets
import sys
import uuid

from playwright.sync_api import expect, sync_playwright

domain, phase, fixture = sys.argv[1:]
origin = f'https://{domain}:13040'
invite = sys.stdin.read().strip()
password_file = Path(fixture, 'lyftr-password')
token_file = Path(fixture, 'lyftr-token')
fresh = phase == 'install'
if fresh:
    password_file.write_text(secrets.token_hex(18))
password = password_file.read_text()
account = {'email': 'training@example.org', 'password': password}
expect.set_options(timeout=30000)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(base_url=origin, locale='en-US')
    api = ctx.request
    info = api.get('/api/v1/info').json()['data']
    assert info['name'] == 'lyftr' and info['version'] == 'v0.1.0-beta.15'
    assert info['invite_required'] and not info['demo_mode']
    assert info['registration_open'] == fresh
    assert api.get('/api/v1/me').status == 401
    assert api.get('/api/v1/export').status == 401
    assert api.get('/api/v1/info', headers={'Origin': 'https://other.invalid'}).status == 403
    if fresh:
        refused = api.post('/api/v1/auth/register', data=account)
        assert refused.status == 403 and refused.json()['code'] == 'INVITE_CODE_INVALID'
    else:
        previous = api.get('/api/v1/me', headers={'Authorization': 'Bearer ' + token_file.read_text()})
        assert previous.ok and previous.json()['data']['email'] == account['email']

    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(e.name))
    page.goto('/')
    assert page.evaluate('window.isSecureContext')
    if fresh:
        page.get_by_text('Create account', exact=True).first.click()
        page.locator('#invite-code').fill(invite)
        page.locator('#password-confirm').fill(password)
    page.locator('#email').last.fill(account['email'])
    page.locator('#password').last.fill(password)
    action = 'Create account' if fresh else 'Sign in'
    page.get_by_role('button', name=action, exact=True).click()
    expect(page.get_by_text('Home', exact=True).first).to_be_visible()
    assert not api.get('/api/v1/info').json()['data']['registration_open']
    second = api.post('/api/v1/auth/register', data={
        **account, 'email': 'another@example.org', 'invite_code': invite})
    assert second.status == 403 and second.json()['code'] == 'REGISTRATION_CLOSED'

    # An Android client sends no browser Origin or Umbrel login cookie.
    native = pw.request.new_context(base_url=origin)
    login = native.post('/api/v1/auth/login', data=account)
    assert login.ok
    token = login.json()['data']['token']
    token_file.write_text(token)
    auth = {'Authorization': 'Bearer ' + token}

    def create(route, data):
        result = native.post('/api/v1/' + route, headers=auth, data=data)
        assert result.status == 201, (route, result.status)
        return result.json()['data']

    if fresh:
        exercise = create('exercises', {'name': 'Bench test', 'muscle_group': 'chest'})
        create('workouts', {
            'name': 'Morning session', 'duration': 600,
            'started_at': datetime.now(timezone.utc).isoformat(),
            'exercises': [{'exercise_id': exercise['id'],
                           'sets': [{'set_number': 1, 'reps': 8, 'weight': 45}]}]})
        create('weight', {'weight': 170.5})
        meal = {'name': 'Rolled oats', 'meal': 'breakfast', 'calories': 240,
                'servings': 1, 'client_id': str(uuid.uuid4())}
        create('food', meal)
        repeated = native.post('/api/v1/food', headers=auth, data=meal)
        assert repeated.ok

    export = native.get('/api/v1/export?format=json', headers=auth).json()
    assert len(export['food_logs']) == 1 and export['food_logs'][0]['name'] == 'Rolled oats'
    assert export['weight_logs'][0]['weight'] == 170.5
    assert export['workouts'][0]['exercises'][0]['sets'][0]['reps'] == 8
    assert 'Bench test' in native.get('/api/v1/export?format=csv', headers=auth).text()
    page.goto('/workouts')
    expect(page.get_by_text('Morning session', exact=True).first).to_be_visible()
    page.goto('/nutrition')
    expect(page.get_by_text('Rolled oats', exact=True).first).to_be_visible()
    assert not errors, errors
    native.dispose()
    browser.close()
    print('Passed HTTPS, registration, login, workout, meal retry, weight and exports after', phase)
