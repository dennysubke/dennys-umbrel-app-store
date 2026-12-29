import base64
import hashlib
import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    def rpc(method, *args):
        r = page.request.post('/json', data={'method': method, 'params': list(args), 'id': 5}).json()
        assert not r['error'], method
        return r['result']

    assert rpc('auth.login', os.environ.pop('INITIAL_LOGIN'))
    if not rpc('web.connected'):
        host = rpc('web.get_hosts')[0][0]
        assert rpc('web.connect', host)
    assert rpc('core.get_config')['download_location'] == '/downloads'
    if phase == 'install':
        for name in ['Ocean Atlas.pdf', 'Coastal Map.png', 'Tide Tables.csv', 'Island Survey.zip']:
            # Local, trackerless, private test metadata. Never start a transfer.
            filename = name.encode()
            info = b'd6:lengthi1e4:name%d:' % len(filename) + filename
            info += b'12:piece lengthi16384e6:pieces20:' + hashlib.sha1(b'x').digest() + b'7:privatei1ee'
            data = base64.b64encode(b'd4:info' + info + b'e').decode()
            assert rpc('core.add_torrent_file', name + '.torrent', data, {'add_paused': True})
    page.set_viewport_size({'width': 1440, 'height': 704})
    page.reload()
    expect(page.get_by_text('Ocean Atlas.pdf', exact=True).first).to_be_visible(timeout=45000)
    assert len(rpc('core.get_torrents_status', {'state': 'Paused'}, ['name'])) == 4
    if phase == 'restart':
        page.get_by_text('Ocean Atlas.pdf', exact=True).first.click()
        page.wait_for_timeout(1400)
        page.screenshot(path='shots/1.png')
        page.get_by_role('button', name='Add', exact=True).first.click()
        page.wait_for_timeout(800)
        page.screenshot(path='shots/2.png')
        page.keyboard.press('Escape')
        page.reload()
        page.get_by_text('Preferences', exact=True).first.click()
        page.get_by_text('Bandwidth', exact=True).first.click()
        page.wait_for_timeout(800)
        page.screenshot(path='shots/3.png')
