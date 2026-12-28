def verify(page, phase, fixture, version):
    api = page.context.request
    page.goto('/')
    page.locator('#url').wait_for()
    assert api.get('/manifest.json').json()['name'] == 'YT-DLP Web Player'
    assert api.get('/info').status == 400
    # MDN's silent CC0 flower clip; no third-party accounts or local network URLs.
    source = 'https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4'
    media = api.get('/info', params={'url': source}, timeout=60000)
    assert media.ok and 'flower' in media.json()['title'].lower()
    page.goto('/watch?url=' + source)
    page.locator('video').first.wait_for(state='attached')
    video = page.locator('video').first
    # Some headless Chromium builds ship without an H.264 decoder.
    if not video.evaluate("v => v.canPlayType('video/mp4; codecs=\"avc1.42E01E\"')"):
        print('No browser AVC codec; verifying the same stream with the app decoder')
        data = api.get('/download', params={'url': source}, timeout=60000)
        assert data.ok and data.body()[4:8] == b'ftyp'
        return
    page.wait_for_function("() => document.querySelector('video')?.videoWidth === 960", timeout=60000)
    video.evaluate('(v) => { v.muted = true; return v.play() }')
    page.wait_for_function("() => document.querySelector('video').currentTime > 0.3")
    video.evaluate('(v) => v.pause()')
