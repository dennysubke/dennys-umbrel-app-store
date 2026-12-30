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
        page.mouse.click(1207,148,delay=150)
        page.wait_for_timeout(2400)
    if phase == 'restart':
        def tap(x,y):
            page.mouse.move(x,y)
            page.wait_for_timeout(350)
            page.mouse.click(x,y,delay=130)
            page.wait_for_timeout(1600)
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
        page.mouse.move(755,513)
        page.wait_for_timeout(3600)
        page.screenshot(path='shots/1.png')
        tap(399,230)
        key('d')
        page.wait_for_timeout(4100)
        page.screenshot(path='shots/2.png')
        key('l')
        page.wait_for_timeout(1800)
        tap(1137,484)
        page.mouse.move(645,549)
        page.wait_for_timeout(1700)
        page.screenshot(path='shots/3.png')
        tap(1207,148)
        page.mouse.move(696,475)
        page.wait_for_timeout(2400)
        page.screenshot(path='shots/light.png')
        page.mouse.dblclick(400,216,delay=130)
        page.wait_for_timeout(5000)
        page.screenshot(path='shots/develop.png')
