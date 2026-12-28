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
    page.wait_for_function("() => document.querySelector('video')?.videoWidth === 960", timeout=60000)
    video.evaluate('(v) => { v.muted = true; return v.play() }')
    page.wait_for_function("() => document.querySelector('video').currentTime > 0.3")
    video.evaluate('(v) => v.pause()')

    if phase == 'restart':
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        origin = page.evaluate('location.origin')
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(origin + '/') else r.abort())
        page.set_viewport_size({'width': 1440, 'height': 690})
        video.evaluate('(v) => {v.currentTime = 2.4}')
        page.wait_for_timeout(900)
        page.mouse.move(840, 620)
        page.screenshot(path=path / '02.png')
        page.goto('/')
        page.locator('#url').fill('Wildlife photography for beginners')
        page.locator('#url').blur()
        page.screenshot(path=path / '01.png')
