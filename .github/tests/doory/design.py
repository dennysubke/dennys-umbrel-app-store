"""Exercise the installed editor through Umbrel's HTTPS gateway on both architectures."""
import json
import os
import re
import secrets
import struct
import sys
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import expect, sync_playwright

state = Path(os.environ['RUNNER_TEMP']) / 'doory'
origin = os.environ['DOORY_ORIGIN']
credentials = json.loads((state / 'credentials.json').read_text())
project_file = state / 'project.json'
title = 'December concert poster'


def post(context, route, **kwargs):
    token = next(c['value'] for c in context.cookies() if c['name'] == 'csrftoken')
    response = context.request.post('/api/v1/' + route, headers={'X-CSRFToken': token, 'Origin': origin}, **kwargs)
    assert response.ok, f'{route}: HTTP {response.status}'
    return response.json()


def sign_in(browser, route, data):
    context = browser.new_context(base_url=origin, locale='en-US')
    assert context.request.get('/api/v1/auth/csrf/').status == 204
    assert post(context, route, data=data)['user']['email'] == data['email']
    session = next(c for c in context.cookies() if c['name'] == 'denny_doory_session')
    assert session['secure'] and session['httpOnly']
    return context


def open_editor(context, path):
    page = context.new_page()
    page.goto(path)
    expect(page.locator('[data-artboard] canvas').first).to_be_visible(timeout=60000)
    expect(page.get_by_test_id('collab-status')).to_have_attribute('data-state', 'live', timeout=45000)
    return page


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    owner = sign_in(browser, 'auth/login/', {'email': credentials['defaultUsername'], 'password': credentials['defaultPassword']})
    assert owner.request.get('/admin/', max_redirects=0).status == 200
    if sys.argv[1] == 'create':
        catalog = owner.request.get('/api/v1/templates/').json()
        assert catalog['count'] == 10
        thumb = owner.request.get(catalog['results'][0]['thumbnail_url'])
        assert thumb.ok and thumb.body()[:4] == b'RIFF'
        assert owner.request.get('/media/audio/index.json').ok
        design = post(owner, 'templates/bold-sale-announcement/use/', data={})
        design_id = design['id']
        link = post(owner, f'designs/{design_id}/share-links/', data={'role': 'edit'})
        assert link['url'] == f"{origin}/s/{link['token']}"
        collaborator = sign_in(browser, 'auth/register/', {'email': 'artist@example.test', 'password': secrets.token_urlsafe(24), 'display_name': 'Artist'})
        first = open_editor(owner, '/design/' + design_id)
        second = open_editor(collaborator, link['url'])
        name = first.get_by_test_id('ed-topbar-title')
        name.fill(title)
        name.press('Enter')
        expect(second.get_by_test_id('ed-topbar-title')).to_have_value(title, timeout=30000)
        first.get_by_test_id('ed-share').click()
        with first.expect_download(timeout=60000) as item:
            first.get_by_role('menuitem', name=re.compile('^PNG')).click()
        png = item.value.path().read_bytes()
        assert png[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack('>II', png[16:24]) == (design['width'], design['height'])
        asset = post(owner, 'assets/', multipart={'file': {'name': 'poster.png', 'mimeType': 'image/png', 'buffer': png}})
        project_file.write_text(json.dumps({'id': design_id, 'link': link['url'], 'media': asset['url']}))
        collaborator.close()
    else:
        project = json.loads(project_file.read_text())
        design = owner.request.get('/api/v1/designs/' + project['id'] + '/').json()
        assert design['title'] == title and design['document']['pages'][0]['objects']
        page = open_editor(owner, '/design/' + project['id'])
        expect(page.get_by_test_id('ed-topbar-title')).to_have_value(title)
        media = owner.request.get(urljoin(origin, project['media']))
        assert media.ok and media.headers['content-type'].startswith('image/') and len(media.body()) > 1000
        links = owner.request.get('/api/v1/designs/' + project['id'] + '/share-links/').json()
        assert any(link['url'] == project['link'] for link in links['results'])
    browser.close()
