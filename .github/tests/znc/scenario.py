import os
import socket
import ssl
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    password = os.environ.pop('INITIAL_LOGIN')
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    tls.check_hostname = False  # Trust only the public certificate copied from this test instance.
    tls.load_verify_locations(cafile=str(fixture / 'znc.crt'))
    with socket.create_connection((os.environ['IRC_HOST'], 6831), timeout=12) as raw:
        with tls.wrap_socket(raw) as sock:
            sock.sendall(f'PASS admin:{password}\r\nNICK atlas\r\nUSER admin 0 * :Atlas\r\n'.encode())
            data = b''
            while b' 001 ' not in data:
                chunk = sock.recv(4096)
                if not chunk or len(data) > 65536:
                    raise RuntimeError('No IRC welcome')
                data += chunk
            sock.sendall(b'QUIT :Done\r\n')
    page.set_viewport_size({'width':1280,'height':626})
    page.goto('/')
    page.locator('#user').fill('admin')
    page.locator('#pass').fill(password)
    page.locator('#pass').press('Enter')
    expect(page.get_by_text('Logout', exact=True).first).to_be_visible(timeout=20000)
    page.goto('/mods/global/webadmin/listusers')
    expect(page.locator('body')).to_contain_text('admin')
    page.goto('/mods/global/webadmin/traffic')
    expect(page.locator('body')).to_contain_text('Uptime')
    if phase == 'restart':
        page.screenshot(path='shots/3.png')
        page.goto('/mods/global/webadmin/listusers')
        page.screenshot(path='shots/2.png')
        page.goto('/mods/global/webadmin/addnetwork?user=admin')
        page.locator('#name').fill('Workshop')
        page.locator('#nick').fill('atlas')
        page.locator('#realname').fill('Atlas Field Station')
        page.screenshot(path='shots/1.png')
