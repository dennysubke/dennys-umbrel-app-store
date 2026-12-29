import json
import os
import uuid
from datetime import datetime, timezone
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    origin = page.evaluate('location.origin')
    client = page.context.browser.new_context(base_url=origin)
    try:
        admin = '/api/v1/admin/instances'
        assert client.request.get(admin, max_redirects=0).status in (301, 302, 303, 307, 308)
        if phase == 'install':
            instance = str(uuid.uuid4())
            metrics = {'forecasts': 724, 'stations': 18, 'alerts': 32,
                       'sys_os': 'linux', 'sys_cpu': 12, 'sys_memory': 256}
            activation = json.dumps({'instance_id': instance})
            snapshot = json.dumps({'instance_id': instance, 'metrics': metrics,
                                   'timestamp': datetime.now(timezone.utc).isoformat()})
            # Keep the temporary private key inside WebCrypto.
            public, activate, upload = page.evaluate("""async messages => {
                const k = await crypto.subtle.generateKey('Ed25519', false, ['sign','verify']);
                const hex = b => Array.from(new Uint8Array(b), v => v.toString(16).padStart(2,'0')).join('');
                const out = [hex(await crypto.subtle.exportKey('raw', k.publicKey))];
                for (const msg of messages) {
                    const data = new TextEncoder().encode(msg);
                    out.push(hex(await crypto.subtle.sign('Ed25519', k.privateKey, data)));
                }
                return out;
            }""", [activation, snapshot])
            registration = {'instance_id': instance, 'public_key': public, 'app_name': 'Weather relay',
                            'app_version': '1.2.0', 'deployment_mode': 'docker',
                            'environment': 'staging', 'os_arch': 'linux/arm64'}
            assert client.request.post('/v1/register', data=registration, max_redirects=0).status == 201
            for path, body, signature, code in [('activate', activation, activate, 200),
                                                ('snapshot', snapshot, upload, 202)]:
                headers = {'Content-Type': 'application/json', 'X-Instance-ID': instance,
                           'X-Signature': signature}
                result = client.request.post('/v1/' + path, headers=headers, data=body, max_redirects=0)
                assert result.status == code, (path, result.status)
    finally:
        client.close()
    result = page.request.get(admin)
    assert result.ok and 'Weather relay' in result.text() and '724' in result.text()
    page.goto('/', wait_until='domcontentloaded')
    expect(page.locator('h2').filter(has_text='Weather relay').first).to_be_visible()
    if phase == 'install':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1330, 'height': 637})

        def shoot(n):
            page.mouse.move(0, 0)
            page.wait_for_timeout(850)
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        shoot(1)
        page.locator('tr').filter(has_text='1.2.0').first.click()
        page.locator('#drawer-title').wait_for()
        shoot(2)
        page.reload(wait_until='domcontentloaded')
        page.get_by_label('Edit application settings').first.click()
        page.get_by_text('Edit Application', exact=True).first.wait_for()
        shoot(3)
