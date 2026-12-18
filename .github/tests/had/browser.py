"""Use an isolated Home Assistant and the real Umbrel login on HTTPS."""
import asyncio
import json
from pathlib import Path
import secrets
import sys
from aiortc import RTCConfiguration, RTCPeerConnection, RTCSessionDescription
from playwright.async_api import async_playwright
from playwright.sync_api import expect, sync_playwright

host, phase, fixture = sys.argv[1:]
base = 'https://' + host
origin = base + ':13037'
secret = Path(fixture, 'ha-session')
expect.set_options(timeout=40000)
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(base_url=origin)
    client = ctx.request
    for path in ('/', '/api/config', '/api/ha/api/', '/api/ha/api/websocket'):
        response = client.get(path, max_redirects=0)
        assert response.status in (302, 303, 307, 308, 401, 403), (path, response.status)
    assert client.post(base + '/trpc/user.login', data={'password': sys.stdin.read()},
                       headers={'Origin': base}).ok
    assert client.get('/api/health').json()['storage']['writable']
    assert client.get('/api/public-config').json() == {'haUrl': origin + '/api/ha'}
    assert client.get('/api/config').status == 401
    assert client.get('/api/ha/api/onboarding').status == 404
    assert client.get('/api/ha/local/room.png').body() == b'fixture'
    assert client.post('/api/ha/local/room.png').status == 404
    assert client.get('/api/ha/local/index.html').status == 404

    if phase == 'install':
        # The fixture issues a short-lived access token. Exercise the same
        # bearer-token form as a wall display without storing a long-lived key.
        setup = client.post('http://127.0.0.1:8123/api/onboarding/users', data={
            'client_id': origin + '/', 'username': 'tester', 'name': 'Test',
            'password': secrets.token_urlsafe(24), 'language': 'en'})
        assert setup.ok, setup.status
        auth = client.post('/api/ha/auth/token', form={
            'client_id': origin + '/', 'grant_type': 'authorization_code',
            'code': setup.json()['auth_code']})
        assert auth.ok, auth.status
        secret.write_text(auth.json()['access_token'])
    token = secret.read_text()
    headers = {'Authorization': 'Bearer ' + token}
    assert client.get('/api/ha/api/', headers=headers).ok
    assert client.get('/api/cameras/status', headers=headers).json()['go2rtcOnline']
    print('Home Assistant token and camera relay verified')

    if phase == 'restart':
        saved = client.get('/api/config', headers=headers).json()
        assert 'test_lounge' in saved['config']['rooms']['favoriteAreas']
        print('Room preference survived a restart and server address change')

    page = ctx.new_page()
    # Keep demo photos and other optional third-party assets out of CI.
    page.route('**/*', lambda route: route.continue_()
               if route.request.url.startswith(origin + '/') else route.abort())
    messages = []

    def observe(socket):
        if socket.url == 'wss://' + host + ':13037/api/ha/api/websocket':
            socket.on('framereceived', lambda data: messages.append(json.loads(data)))

    page.on('websocket', observe)
    page.goto('/', wait_until='domcontentloaded')
    assert page.evaluate('window.isSecureContext')
    # On a fresh browser HAD reloads once when its service worker takes control.
    page.wait_for_function('''() => navigator.serviceWorker.controller !== null &&
        performance.getEntriesByType("navigation")[0].type === "reload"''', timeout=45000)
    expect(page.locator('#had-ha-url')).to_have_value(origin + '/api/ha')
    page.get_by_text('Long-Lived Token (LLAT)', exact=True).first.click()
    page.locator('#had-llat-token').fill(token)
    page.get_by_role('button', name='Connect with token').click()
    expect(page.locator('#had-llat-token')).to_be_hidden()
    for _ in range(120):
        if any(m.get('type') == 'auth_ok' for m in messages if isinstance(m, dict)):
            break
        page.wait_for_timeout(250)
    else:
        raise AssertionError('No Home Assistant auth_ok frame over WSS')
    page.close()
    print('HAD sign-in and Home Assistant WebSocket verified')

    if phase == 'install':
        camera = {'id': 'test', 'haEntityId': 'camera.test', 'rtspUrl': 'rtsp://127.0.0.1:18554/test'}
        result = client.post('/api/config', headers=headers, data={
            'partial': True, 'config': {'rooms': {'favoriteAreas': ['test_lounge']},
                                        'cameras': {'sources': {'test': camera}}}})
        assert result.ok, result.status
        assert 'test_lounge' in client.get('/api/config', headers=headers).json()['config']['rooms']['favoriteAreas']
        path = '/api/cameras/test/hls/'
        assert client.get(path + 'stream.m3u8?mp4').status == 401
        master = client.get(path + 'stream.m3u8?mp4', headers=headers)
        assert master.ok and 'avc1' in master.text(), master.status
        playlist = client.get(path + master.text().splitlines()[-1], headers=headers)
        segment = next(line for line in playlist.text().splitlines() if line.startswith('segment.m4s'))
        assert b'mdat' in client.get(path + 'hls/' + segment, headers=headers).body()
        print('RTSP test pattern received over HLS')
        session = ctx.storage_state()
    browser.close()


async def check_webrtc():
    # Use an H.264 decoder independent of the runner's browser build.
    async with async_playwright() as pw:
        client = await pw.request.new_context(base_url=origin, storage_state=session)
        peer = RTCPeerConnection(RTCConfiguration(iceServers=[]))
        try:
            receiver = peer.addTransceiver('video', direction='recvonly').receiver
            await peer.setLocalDescription(await peer.createOffer())
            answer = await client.post('/api/cameras/test/webrtc', headers=headers,
                                       data={'type': 'offer', 'sdp': peer.localDescription.sdp})
            assert answer.ok, answer.status
            description = await answer.json()
            assert ' 18556 typ host' in description['sdp']
            await peer.setRemoteDescription(RTCSessionDescription(**description))
            frame = await asyncio.wait_for(receiver.track.recv(), timeout=20)
            assert (frame.width, frame.height) == (320, 180)
            print('Decoded a WebRTC video frame from the RTSP test pattern')
        finally:
            await peer.close()


if phase == 'install':
    asyncio.run(check_webrtc())
