"""Exercise the dashboard launch, both TLS identities and a real shared pad across a restart."""
import base64
import hashlib
import http.client
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

root = Path(os.environ['RUNNER_TEMP'])
config = json.loads(re.search(r'return (\{.*\});', (root / 'cryptpad-config.js').read_text(), re.S)[1])
main, sandbox = config['httpUnsafeOrigin'], config['httpSafeOrigin']
assert urlsplit(main).hostname != urlsplit(sandbox).hostname
server_ip = urlsplit(sandbox).hostname
trust = ssl.create_default_context(cafile=str(root / 'cryptpad-ca.crt'))
for origin in (main, sandbox):
    url = urlsplit(origin)
    assert url.scheme == 'https' and url.port == 3790
    with socket.create_connection((server_ip, url.port), 10) as conn:
        with trust.wrap_socket(conn, server_hostname=url.hostname) as tls:
            certificate = ssl.DER_cert_to_PEM_cert(tls.getpeercert(binary_form=True)).encode()
public = subprocess.check_output(['openssl', 'x509', '-pubkey', '-noout'], input=certificate)
spki = subprocess.check_output(['openssl', 'pkey', '-pubin', '-outform', 'DER'], input=public)
trusted_key = base64.b64encode(hashlib.sha256(spki).digest()).decode()

mode = sys.argv[1]
marker = 'Shared notes survive a CryptPad restart'
link_file = root / 'cryptpad-test-link'
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=[
        '--no-proxy-server', f'--ignore-certificate-errors-spki-list={trusted_key}',
        f'--host-resolver-rules=MAP {urlsplit(main).hostname} {server_ip}',
    ])
    page = browser.new_page()
    page.on('requestfailed', lambda req: print('Request failed:', urlsplit(req.url).path, req.failure, flush=True))
    page.set_default_timeout(60000)
    for _ in range(90):
        conn = http.client.HTTPSConnection(server_ip, 3790, context=trust, timeout=3)
        try:
            conn.request('GET', '/api/config')
            if conn.getresponse().status == 200:
                break
        except OSError:
            pass
        finally:
            conn.close()
        time.sleep(2)
    else:
        raise RuntimeError('CryptPad did not become ready through the Umbrel gateway')
    page.goto(sandbox + '/umbrel-open.html')
    page.wait_for_url(main + '/')
    assert page.evaluate('isSecureContext')
    page.goto(main + '/code/' if mode == 'create' else link_file.read_text())
    inner = page.frame_locator('#sbox-iframe')
    create = inner.locator('.cp-creation-create button')
    editor = inner.locator('.CodeMirror')
    if mode == 'create':
        expect(create.or_(editor).first).to_be_visible(timeout=90000)
        if create.is_visible():
            create.click()
        editor.click()
        page.keyboard.insert_text(marker)
        page.wait_for_function("location.hash.length > 20")
        link_file.write_text(page.url)
        # A second client must actually receive the edit over the WebSocket.
        peer = browser.new_page()
        peer.goto(page.url)
        expect(peer.frame_locator('#sbox-iframe').locator('.CodeMirror-code')).to_contain_text(marker, timeout=60000)
    expect(inner.locator('.CodeMirror-code')).to_contain_text(marker, timeout=60000)
    frame = page.frame(name='sbox-iframe')
    assert frame.evaluate('location.origin') == sandbox and frame.evaluate('isSecureContext')
    browser.close()
