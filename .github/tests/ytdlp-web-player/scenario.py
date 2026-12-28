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

    if phase == 'restart':
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        origin = page.evaluate('location.origin')
        page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(origin + '/') else r.abort())
        page.set_viewport_size({'width': 1440, 'height': 690})
        page.wait_for_timeout(4500)
        print('Formats',media.json()['formats'])
        page.screenshot(path=path / '02.png')
        page.mouse.click(720, 345)
        page.wait_for_timeout(1600)
        page.mouse.move(900, 640)
        page.screenshot(path=path / '03.png')
        print('Playback',page.evaluate('Array.from(document.querySelectorAll("video"), v=>[v.videoWidth,v.currentTime,v.error?.code])'))
        page.goto('/raw?url='+source)
        page.wait_for_timeout(5500)
        page.screenshot(path=path / '05.png')
        print('Raw',page.evaluate('Array.from(document.querySelectorAll("video"), v=>[v.videoWidth,v.currentTime,v.error?.code])'))
        page.goto('/')
        page.locator('#url').fill('Wildlife photography for beginners')
        page.locator('#url').blur()
        page.screenshot(path=path / '01.png')
        page.locator('#expand-button').click()
        page.wait_for_timeout(650)
        page.screenshot(path=path / '04.png')
