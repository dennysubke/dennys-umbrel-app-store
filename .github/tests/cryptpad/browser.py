"""Exercise the dashboard launch, both TLS identities and a real shared pad across a restart."""
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

root = Path(os.environ['RUNNER_TEMP'])
config = json.loads(re.search(r'return (\{.*\});', (root / 'cryptpad-config.js').read_text(), re.S)[1])
main, sandbox = config['httpUnsafeOrigin'], config['httpSafeOrigin']
assert urlsplit(main).hostname != urlsplit(sandbox).hostname
server_ip = urlsplit(sandbox).hostname
for origin in (main, sandbox):
    url = urlsplit(origin)
    assert url.scheme == 'https' and url.port == 3790
    details = subprocess.check_output([
        'curl', '--silent', '--fail', '--noproxy', '*', '--tlsv1.2',
        '--cacert', str(root / 'cryptpad-ca.crt'), '--resolve', f'{url.hostname}:{url.port}:{server_ip}',
        '--connect-timeout', '3', '--max-time', '8', '--retry', '90', '--retry-delay', '2',
        '--retry-all-errors', '--retry-max-time', '180', '--output', '/dev/null',
        '--write-out', '%{certs}', origin + '/api/config',
    ])
    certificate = re.search(rb'-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----', details, re.S)[0]
public = subprocess.check_output(['openssl', 'x509', '-pubkey', '-noout'], input=certificate)
spki = subprocess.check_output(['openssl', 'pkey', '-pubin', '-outform', 'DER'], input=public)
trusted_key = base64.b64encode(hashlib.sha256(spki).digest()).decode()

mode = sys.argv[1]
marker = 'Shared notes survive a CryptPad restart'
link_file = root / 'cryptpad-test-link'


def writable_editor(tab):
    content = tab.frame_locator('#sbox-iframe').locator('.CodeMirror-code')
    expect(content).to_be_visible(timeout=90000)
    # CryptPad shows CodeMirror in read-only mode until it joins the encrypted channel.
    tab.frame(name='sbox-iframe').wait_for_function(
        "() => document.querySelector('.CodeMirror')?.CodeMirror?.getOption('readOnly') === false",
        timeout=90000,
    )
    return content


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=[
        '--no-proxy-server', f'--ignore-certificate-errors-spki-list={trusted_key}',
        f'--host-resolver-rules=MAP {urlsplit(main).hostname} {server_ip}',
    ])
    page = browser.new_page()
    page.on('requestfailed', lambda req: print('Request failed:', urlsplit(req.url).path, req.failure, flush=True))
    page.set_default_timeout(60000)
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
        author = writable_editor(page)
        page.wait_for_function("location.hash.length > 20")
        link_file.write_text(page.url)
        # Connect both anonymous clients before typing to verify live collaboration.
        peer = browser.new_page()
        peer.goto(page.url)
        reader = writable_editor(peer)
        page.bring_to_front()
        author.click()
        page.keyboard.insert_text(marker)
        expect(author).to_contain_text(marker, timeout=15000)
        expect(reader).to_contain_text(marker, timeout=60000)
    else:
        expect(writable_editor(page)).to_contain_text(marker, timeout=60000)
    frame = page.frame(name='sbox-iframe')
    assert frame.evaluate('location.origin') == sandbox and frame.evaluate('isSecureContext')
    browser.close()
