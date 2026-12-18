"""Test the shipped UI without sending coordinates or test traffic to map providers."""
import base64
import io
import struct
import sys
import zipfile
import zlib
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


# A vector tile generated with geojson-vt and vt-pbf. Twelve rectangular
# buildings, each 25 m tall, around the centre of tile 14/8592/5331.
BUILDINGS = base64.b64decode(
    'GtoCeAIKCGJ1aWxkaW5nKIAgEhgSAgAAGAMiEAmgHOIiGgCVAYYBAACWAQ8SGBICAAAYAyIQCbIe4iIa'
    'AJUBiAEAAJYBDxIYEgIAABgDIhAJxiDiIhoAlQGIAQAAlgEPEhgSAgAAGAMiEAnaIuIiGgCVAYYBAACW'
    'AQ8SGBICAAAYAyIQCaAcyiAaAJMBhgEAAJQBDxIYEgIAABgDIhAJsh7KIBoAkwGIAQAAlAEPEhgSAgAA'
    'GAMiEAnGIMogGgCTAYgBAACUAQ8SGBICAAAYAyIQCdoiyiAaAJMBhgEAAJQBDxIYEgIAABgDIhAJoBy0'
    'HhoAlQGGAQAAlgEPEhgSAgAAGAMiEAmyHrQeGgCVAYgBAACWAQ8SGBICAAAYAyIQCcYgtB4aAJUBiAEA'
    'AJYBDxIYEgIAABgDIhAJ2iK0HhoAlQGGAQAAlgEPGg1yZW5kZXJfaGVpZ2h0IgIoGQ=='
)


def terrain():
    def chunk(name, data):
        return struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data))

    header = struct.pack('>IIBBBBB', 256, 256, 8, 2, 0, 0, 0)
    rows = (b'\0' + b'\x80\x0a\0' * 256) * 256  # Terrarium RGB for 10 m above sea level
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b'')


def exercise(context, origin):
    errors = []
    page = context.new_page()
    page.set_default_timeout(90000)
    page.on('pageerror', lambda e: errors.append(str(e)))
    maps = 'https://tiles.openfreemap.org/planet'
    cors = {'Access-Control-Allow-Origin': '*'}

    def respond(route):
        url = route.request.url
        if url.startswith(origin + '/'):
            return route.continue_()
        if url == maps:
            return route.fulfill(json={'tiles': [maps + '/test/{z}/{x}/{y}.pbf']}, headers=cors)
        if url == maps + '/test/14/8592/5331.pbf':
            return route.fulfill(body=BUILDINGS, content_type='application/x-protobuf', headers=cors)
        if url.startswith('https://s3.amazonaws.com/elevation-tiles-prod/terrarium/'):
            return route.fulfill(body=terrain(), content_type='image/png', headers=cors)
        if url.startswith('https://photon.komoot.io/reverse?'):
            return route.fulfill(json={'type': 'FeatureCollection', 'features': []}, headers=cors)
        errors.append(urlsplit(url).hostname)
        route.abort()

    def download(selector):
        with page.expect_download() as dl:
            page.locator(selector).click()
        return dl.value.path().read_bytes()

    page.route('**/*', respond)
    page.goto('/')
    expect(page.locator('#welcome')).to_be_visible(timeout=60000)
    assert page.evaluate('window.isSecureContext && location.origin') == origin
    assert page.locator('#presets button').count() == 6
    assert not page.evaluate('navigator.serviceWorker.getRegistrations().then(rs => rs.length)')
    page.goto('/#lat=53.07423&lon=8.80005&km=0.3&ex=1')
    for _ in range(360):
        if page.evaluate('["ready","error"].includes(window.__yourPlace?.stage)'):
            break
        page.wait_for_timeout(250)
    assert page.evaluate('__yourPlace.stage') == 'ready', errors
    stats = page.evaluate('__yourPlace.stats()')
    assert stats['buildings'] == 12 and stats['tallest'] == 25, stats
    page.locator('#style-group [data-value=ramp]').click()
    expect(page.locator('#legend')).to_be_visible()
    page.locator('#share-btn').click()
    link = page.locator('#share-url').input_value()
    assert link.startswith(origin + '/#lat=53.07423') and 'st=ramp' in link
    page.locator('#poster-style-group [data-value=map]').click()
    page.locator('#map-palette-group [data-value=night]').click()
    png = download('#poster-btn')
    assert png.startswith(b'\x89PNG') and struct.unpack_from('>2I', png, 16) == (3200, 4000)
    page.locator('#share-btn').click()
    stl = download('#stl-btn')
    assert 84 + 50 * struct.unpack_from('<I', stl, 80)[0] == len(stl) > 5000
    page.locator('#print-colour').check()
    with zipfile.ZipFile(io.BytesIO(download('#stl-btn'))) as z:
        assert z.testzip() is None and b'<triangle ' in z.read('3D/3dmodel.model')
    page.goto('/about/')
    expect(page.locator('h1')).to_be_visible()
    assert not errors, errors
    print('Verified local loading, 12 buildings, height colours, share link, PNG, STL, 3MF and help page')


if __name__ == '__main__':
    dashboard = 'https://' + sys.argv[1]
    origin = dashboard + ':13033'
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=['--no-proxy-server', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        context = browser.new_context(base_url=origin, locale='en-US', viewport={'width': 1368, 'height': 720})
        api = context.request
        for path in ['/', '/about/', '/icon.svg']:
            assert api.get(path, max_redirects=0).status == 302, path
        assert api.post(dashboard + '/trpc/user.login', data={'password': sys.stdin.read().strip()},
                        headers={'Origin': dashboard}).ok
        exercise(context, origin)
        browser.close()
