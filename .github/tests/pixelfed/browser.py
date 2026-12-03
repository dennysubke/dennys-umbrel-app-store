"""Exercise the normal HTTPS login, photo API and authenticated web views."""
import json
import mimetypes
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

state = Path(os.environ['RUNNER_TEMP']) / 'pixelfed-test'
origin = (state / 'origin').read_text().strip()
creds = json.loads((state / 'app.json').read_text())['credentials']
screens = state / 'screens'
posts = [
    ('The view from orbit. #Spaceflight', [('astronaut.png', 'NASA astronaut Eileen Collins in her flight suit')]),
    ('Thousands of galaxies in one patch of sky. #DeepSpace', [('hubble_deep_field.jpg', 'Distant galaxies in the Hubble deep field')]),
    ('From the launchpad to the lunar surface. #Spaceflight', [('rocket.jpg', 'Falcon 9 lifting off into the evening sky'), ('moon.png', 'Craters across the lunar surface')]),
]

def check(reply):
    assert reply.ok, (reply.status, reply.url, reply.text()[:400])
    return reply.json()

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 820}, device_scale_factor=1, ignore_https_errors=True, locale='en-US')
    page.set_default_timeout(45000)
    try:
        page.goto(origin + '/login')
        page.locator('input[name=email]').fill(creds['defaultUsername'])
        page.locator('input[name=password]').fill(creds['defaultPassword'])
        page.locator('form:has(input[name=password]) button[type=submit]').click()
        page.wait_for_url('**/i/web**', timeout=45000)
        csrf = page.locator('meta[name=csrf-token]').get_attribute('content')
        headers = {'Origin': origin, 'Referer': origin + '/i/web', 'Accept': 'application/json', 'X-CSRF-TOKEN': csrf}
        user = check(page.request.get(origin + '/api/v1/accounts/verify_credentials', headers=headers))
        assert user['username'] == 'photoadmin', user['username']
        avatar = page.request.get(user['avatar'])
        assert avatar.ok and avatar.headers['content-type'].startswith('image/'), (avatar.status, user['avatar'])
        if sys.argv[1] == 'create':
            check(page.request.post(origin + '/api/v1/accounts/update_credentials', headers=headers, multipart={
                'display_name': 'Orbit Journal', 'note': 'Field notes from the launchpad and beyond.',
                'avatar': {'name': 'moon.png', 'mimeType': 'image/png', 'buffer': (state / 'moon.png').read_bytes()},
            }))
            ids = []
            for caption, files in posts:
                media = []
                for name, alt in files:
                    file = {'name': name, 'mimeType': mimetypes.guess_type(name)[0], 'buffer': (state / name).read_bytes()}
                    upload = check(page.request.post(origin + '/api/v1/media', headers=headers, multipart={'file': file, 'description': alt}))
                    media.append(str(upload['id']))
                item = check(page.request.post(origin + '/api/v1/statuses', headers=headers, data={'status': caption, 'visibility': 'public', 'media_ids': media}))
                ids.append(str(item['id']))
            (state / 'posts.json').write_text(json.dumps(ids))
        ids = json.loads((state / 'posts.json').read_text())
        album = check(page.request.get(origin + '/api/v1/statuses/' + ids[-1], headers=headers))
        assert 'lunar surface' in album['content'] and len(album['media_attachments']) == 2
        for attachment in album['media_attachments']:
            url = attachment['url']
            assert url.startswith(origin + '/'), url
            response = page.request.get(url)
            assert response.ok and response.headers['content-type'].startswith('image/') and len(response.body()) > 8192
        for view, path in [('album', '/p/photoadmin/' + ids[-1] + '?fs=1'), ('profile', '/i/web/profile/' + str(user['id'])), ('feed', '/i/web/timeline/local')]:
            page.goto(origin + path, wait_until='domcontentloaded')
            page.wait_for_function("""() => [...document.images].some(i => i.complete && i.naturalWidth >= 200 && i.getBoundingClientRect().width > 120 && i.src.includes('/storage/'))""")
            page.mouse.move(1, 1)
            page.evaluate('document.fonts.ready')
            page.wait_for_function("""() => [...document.images].filter(i => i.getBoundingClientRect().width > 12 && i.src.includes('/storage/')).every(i => i.complete && i.naturalWidth > 0)""")
            page.screenshot(path=str(screens / (view + '.png')), animations='disabled')
        print('Administrator login, published album, media and browser views verified.')
    except Exception:
        page.screenshot(path=str(screens / 'diagnostic.png'))
        print('Last browser URL:', page.url)
        raise
    finally:
        browser.close()
