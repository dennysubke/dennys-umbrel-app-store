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

from playwright.sync_api import Error as BrowserError, expect, sync_playwright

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


def rich_text_body(page):
    inner = page.frame_locator('#sbox-iframe')
    controls = inner.locator('.cp-creation-create button:visible, iframe.cke_wysiwyg_frame:visible')
    controls.first.wait_for(timeout=90000)
    create = inner.locator('.cp-creation-create button')
    if create.is_visible():
        create.click()
    body = inner.frame_locator('iframe.cke_wysiwyg_frame').locator('body[contenteditable="true"]')
    expect(body).to_be_visible(timeout=90000)
    return body


def rich_text_without_workers(browser):
    page = browser.new_page()
    # Keep both browser APIs available, but make the actual bundle request fail asynchronously.
    # Fetching the same bundle as a normal script must still work in the tab.
    page.add_init_script("""
        window.failedWorkerTypes = [];
        for (const kind of ['SharedWorker', 'Worker']) {
            const NativeWorker = window[kind];
            if (!NativeWorker) continue;
            window[kind] = new Proxy(NativeWorker, {
                construct(target, args) {
                    if (new URL(args[0], location.href).pathname.startsWith('/common/worker.bundle')) {
                        window.failedWorkerTypes.push(kind);
                        args[0] = '/common/umbrel-ci-unavailable-worker.js';
                    }
                    return Reflect.construct(target, args);
                }
            });
        }
    """)
    saved_link = root / 'cryptpad-rich-text-link'
    page.goto(main + '/pad/' if mode == 'create' else saved_link.read_text())
    body = rich_text_body(page)
    assert page.evaluate('window.failedWorkerTypes') == ['SharedWorker', 'Worker']
    if mode == 'create':
        body.click()
        page.keyboard.insert_text(marker)
        expect(body).to_contain_text(marker)
        page.wait_for_function('location.hash.length > 20')
        saved_link.write_text(page.url)
        # A browser with working workers must see the rich-text edit from the fallback client.
        peer = browser.new_page()
        peer.goto(page.url)
        peer_body = peer.frame_locator('#sbox-iframe').frame_locator('iframe.cke_wysiwyg_frame').locator('body')
        expect(peer_body).to_contain_text(marker, timeout=60000)
        peer.close()
    else:
        expect(body).to_contain_text(marker, timeout=60000)
    page.close()


def local_certificate_session(pw):
    # This disposable namespace can reach only the test Umbrel. Both TLS identities
    # were verified above against that host's own CA before exercising Chrome's UI.
    browser = pw.chromium.launch(channel='chromium', args=[
        '--no-proxy-server', f'--host-resolver-rules=MAP {urlsplit(main).hostname} {server_ip}',
    ])
    tab = browser.new_page()
    for origin in (main, sandbox):
        try:
            tab.goto(origin + '/api/config')
        except BrowserError as error:
            if 'ERR_CERT_AUTHORITY_INVALID' not in str(error):
                raise
            tab.locator('#details-button').click(timeout=10000)
            tab.locator('#proceed-link').click(timeout=10000)
        expect(tab.locator('body')).to_contain_text('httpSafeOrigin')
    tab.on('console', lambda message: print('Drive startup:', message.text[:160], flush=True)
           if message.text.startswith(('CryptPad could not start', 'Failed to fetch a worker', 'Outer ready', 'Posting CONNECT')) else None)
    tab.goto(main + '/pad/')
    try:
        body = rich_text_body(tab)
    except Exception:
        # Compare with the native in-page store when the worker loaded but its network connection stalled.
        print('Checking the in-page store with the same browser certificate decisions.', flush=True)
        tab.evaluate("localStorage.setItem('CryptPad_noWorkers', '1')")
        tab.goto(main + '/pad/')
        body = rich_text_body(tab)
        print('The in-page store reached the editor.', flush=True)
        raise
    body.click()
    tab.keyboard.insert_text('Local rich text')
    expect(body).to_contain_text('Local rich text')
    browser.close()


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
    rich_text_without_workers(browser)
    browser.close()
    if mode == 'create':
        local_certificate_session(pw)
