def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    frames = []
    page.on('websocket', lambda ws: ws.on('framereceived', lambda data: frames.append(len(data))))
    page.goto('/')
    page.wait_for_timeout(12000)
    page.mouse.move(655,336)
    page.wait_for_timeout(3000)
    print('Stream', len(frames), sum(frames), page.locator('canvas').count(),page.locator('video').count())
    assert sum(frames) > 16000, "No desktop stream"
    if phase == 'install':
        page.screenshot(path='shots/start.png')
        page.keyboard.press('Escape')
        page.wait_for_timeout(800)
        page.keyboard.type('cd /exchange', delay=100)
        page.keyboard.press('Enter')
        page.wait_for_timeout(1200)
        page.screenshot(path='shots/cd.png')
        page.keyboard.press('F7')
        page.wait_for_timeout(1000)
        page.keyboard.type('proofs', delay=100)
        page.keyboard.press('Enter')
        page.wait_for_timeout(1400)
    if phase == 'restart':
        def key(k):
            page.keyboard.press(k,delay=125)
            page.wait_for_timeout(1200)
        def chord(*keys):
            for k in keys[:-1]:
                page.keyboard.down(k)
                page.wait_for_timeout(120)
            key(keys[-1])
            for k in reversed(keys[:-1]):
                page.keyboard.up(k)
            page.wait_for_timeout(1000)
        key('Escape')
        for path in ['/exchange','/exchange/exports']:
            page.keyboard.type('cd '+path,delay=100)
            key('Enter')
            key('Tab')
        page.screenshot(path='shots/1.png')
        key('End')
        chord('Control','KeyM')
        page.screenshot(path='shots/2.png')
        key('Escape')
        chord('Alt','F7')
        page.screenshot(path='shots/3.png')
