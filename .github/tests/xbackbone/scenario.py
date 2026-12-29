import math
import secrets
import struct
import zlib
from playwright.sync_api import expect


def poster(n):
    def chunk(name, data):
        return struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data))
    raw = bytearray()
    sky = [(254, 163, 91), (65, 196, 206), (240, 114, 134), (129, 115, 211)][n]
    for y in range(260):
        raw.append(0)
        for x in range(400):
            c = tuple(int(v * (0.63 + y / 720)) for v in sky)
            if (x - 90 - n * 68)**2 + (y - 100)**2 < 43**2:
                c = (255, 242, 174)
            for i in range(3):
                if y > 135 + 33*i + 31*math.sin(x/51 + i + n) + 10*math.cos(x/19 + n):
                    c = (68 - 24*i + n*6, 90 - 30*i, 137 - 31*i)
            raw.extend(c)
    return (bytes.fromhex('89504e470d0a1a0a') + chunk(b'IHDR', struct.pack('>IIBBBBB', 400,260,8,2,0,0,0))
            + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def verify(page, phase, fixture, version):
    key = fixture / 'gallery-user'
    if phase == 'install':
        key.write_text(secrets.token_hex(18))
        key.chmod(0o600)
        origin = page.evaluate('location.origin')
        page.goto('/install/')
        page.locator('#base_url').fill(origin)
        page.locator('#email').fill('gallery@example.org')
        page.locator('#password').fill(key.read_text())
        page.locator('button[type=submit]:visible').first.click()
        page.wait_for_url(lambda url: '/install' not in url)
    page.goto('/login')
    page.locator('#username').fill('admin')
    page.locator('#password').fill(key.read_text())
    page.locator('button[type=submit]').click()
    page.wait_for_url('**/home**')
    if phase == 'install':
        page.goto('/upload')
        for i, name in enumerate(['Summit', 'Lagoon', 'Canyon', 'Twilight']):
            with page.expect_response('**/upload/web') as response:
                page.locator('input.dz-hidden-input').last.set_input_files({
                    'name': name + '.png', 'mimeType': 'image/png', 'buffer': poster(i)})
            assert response.value.ok
    page.goto('/home')
    expect(page.locator('body')).to_contain_text('Twilight.png')
    if phase == 'restart':
        page.set_viewport_size({'width': 1440, 'height': 704})
        for n, url in enumerate(['/home', '/upload', '/users'], 1):
            page.goto(url, wait_until='networkidle')
            page.screenshot(path=f'shots/{n}.png')
