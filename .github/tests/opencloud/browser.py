"""Exercise the normal OpenCloud web login and personal WebDAV storage through Umbrel."""
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

root = Path(os.environ['RUNNER_TEMP']) / 'opencloud-test'
app = json.loads((root / 'app.json').read_text())
discovery = json.loads((root / 'discovery.json').read_text())
origin = discovery['issuer']
mode = sys.argv[1]
marker = 'OpenCloud persistence test on Umbrel\n'

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(args=[f'--host-resolver-rules=MAP {urlsplit(origin).hostname} 127.0.0.1'])
    # The host smoke test validates the same endpoint against Umbrel's public CA.
    page = browser.new_page(ignore_https_errors=True)
    page.set_default_timeout(60000)
    entry = 'https://127.0.0.1:8845/' + (app['path'] or '').lstrip('/')
    page.goto(entry, wait_until='domcontentloaded')
    page.locator('#oc-login-username').fill(app['credentials']['defaultUsername'])
    password = page.locator('#oc-login-password')
    password.fill(app['credentials']['defaultPassword'])
    with page.expect_response(lambda response: response.url == discovery['token_endpoint'] and
                              response.request.method == 'POST') as exchange:
        password.press('Enter')
    assert exchange.value.ok, 'The web login could not exchange its OIDC authorization code.'
    token = exchange.value.json()['access_token']
    page.get_by_text('Personal', exact=True).first.wait_for()

    # Fetch through the actual browser origin, without handing its bearer token to another host.
    result = page.evaluate('''async ({token, mode, marker, origin}) => {
      const headers = {Authorization: 'Bearer ' + token};
      const graph = await fetch('/graph/v1.0/me/drives', {headers});
      if (!graph.ok) throw Error('List drives returned ' + graph.status);
      const drive = (await graph.json()).value.find(d => d.driveType === 'personal');
      const file = new URL(drive.root.webDavUrl.replace(/\\/$/, '') + '/ci-umbrel-install.txt');
      if (file.origin !== origin) throw Error('Personal drive advertised an unexpected origin');
      if (mode === 'write') {
        const upload = await fetch(file, {method: 'PUT', headers, body: marker});
        if (!upload.ok) throw Error('WebDAV upload returned ' + upload.status);
      }
      const download = await fetch(file, {headers, cache: 'no-store'});
      if (!download.ok) throw Error('WebDAV download returned ' + download.status);
      return await download.text();
    }''', {'token': token, 'mode': mode, 'marker': marker, 'origin': origin})
    assert result == marker, 'The downloaded file differs from the original.'
    browser.close()
