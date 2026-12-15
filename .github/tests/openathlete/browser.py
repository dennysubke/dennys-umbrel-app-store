"""Check the real HTTPS entry point with a synthetic athlete and GPS track."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import re
import secrets
import sys

from playwright.sync_api import expect, sync_playwright

domain, phase, folder = sys.argv[1:]
origin = f'https://{domain}:18286'
first = phase == 'install'
state = Path(folder) / 'athlete.json'
email = 'runner@example.com'
password = secrets.token_hex(18) if first else json.loads(state.read_text())['password']
expect.set_options(timeout=30000)


def track():
    start = datetime(2024, 5, 2, 7)
    samples = ''.join(
        f'<trkpt lat="{48.01 + i * 0.00023:.6f}" lon="7.810000"><ele>{25 + i}</ele>'
        f'<time>{(start + timedelta(seconds=i * 10)).isoformat()}Z</time></trkpt>'
        for i in range(61)
    )
    return ('<?xml version="1.0" encoding="UTF-8"?>'
            '<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">'
            '<trk><name>Test run</name><type>running</type><trkseg>' + samples +
            '</trkseg></trk></gpx>').encode()


def check(response, status=200):
    assert response.status == status, (response.url.split('?')[0], response.status, status)
    return response.json()


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--no-proxy-server'])
    ctx = browser.new_context(base_url=origin, locale='en-US', timezone_id='UTC')
    api = ctx.request
    assert check(api.get('/api/health'))['status'] == 'ok'
    info = check(api.get('/api/instance', headers={'Origin': origin}))
    assert info['signup'] == ('open' if first else 'invite')
    assert api.get('/api/user/me').status == 401
    page = ctx.new_page()
    page.goto('/auth/create-account' if first else '/auth/login', wait_until='domcontentloaded')
    expect(page.locator('meta[name=openathlete-api-base-url]')).to_have_attribute('content', '/api')
    page.fill('input[name=email]', email)
    page.fill('input[name=password]', password)
    if first:
        page.fill('input[name=firstName]', 'Test')
        page.fill('input[name=lastName]', 'Runner')
    with page.expect_response(lambda r: r.url == origin + '/api/auth/login' and r.request.method == 'POST') as login:
        page.click('button[type=submit]')
    tokens = check(login.value, 201)
    page.wait_for_url(re.compile(r'/dashboard(/|$)'))
    headers = {'Authorization': 'Bearer ' + tokens['accessToken'], 'Origin': origin}
    if first:
        assert check(api.get('/api/instance'))['signup'] == 'invite'
        response = api.post('/api/user', data=dict(email='another@example.com', password=password,
                            firstName='Another', lastName='Runner', language='EN'))
        assert response.status == 403, response.status
        response = api.post('/api/user/complete-onboarding', headers=headers,
                            data=dict(roles=['ATHLETE'], gender='MALE', hrMax=190, hrRest=50))
        assert response.status == 201, response.status
        start = datetime.now(timezone.utc) + timedelta(days=1)
        plan = dict(name='Morning intervals', type='TRAINING', sport='RUNNING', description='',
                    startDate=start.isoformat().replace('+00:00', 'Z'),
                    endDate=(start + timedelta(minutes=30)).isoformat().replace('+00:00', 'Z'),
                    workout={'steps': [dict(stepType='WARMUP', durationType='TIME', durationValue=600),
                                       dict(stepType='STEADY', durationType='TIME', durationValue=1200)]})
        workout = check(api.post('/api/event', headers=headers, data=plan), 201)
        assert len(workout['workout']['steps']) == 2
        run = check(api.post('/api/activity-import/gpx', headers=headers, multipart={
            'file': {'name': 'run.gpx', 'mimeType': 'application/gpx+xml', 'buffer': track()},
            'name': 'Trail run', 'sport': 'TRAIL_RUNNING'}), 201)
        assert run['alreadyImported'] is False
        state.write_text(json.dumps(dict(password=password, training=workout['eventId'], run=run['eventId'])))
    saved = json.loads(state.read_text())
    for key, name in [('training', 'Morning intervals'), ('run', 'Trail run')]:
        event = check(api.get(f"/api/event/{saved[key]}", headers=headers))
        assert event['name'] == name
    secret = api.get('/api/event/ical/secret', headers=headers)
    assert secret.status == 200
    feed = api.get('/api/event/ical', params={'calendar': secret.text()})
    assert feed.status == 200 and 'SUMMARY:Morning intervals' in feed.text()
    page.goto('/dashboard/calendar', wait_until='domcontentloaded')
    expect(page.get_by_text('Calendar', exact=True).first).to_be_visible()
    print('Browser sign-in, training, GPX and calendar feed passed:', phase)
    browser.close()
