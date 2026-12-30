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
        page.screenshot(path='shots/start.png')
        key('Escape')
        chord('Control','KeyO')
        page.screenshot(path='shots/open.png')
        chord('Control','KeyL')
        page.keyboard.type('/exchange/coffee.png',delay=100)
        key('Enter')
        page.wait_for_timeout(3000)
        page.screenshot(path='shots/1.png')
        key('d')
        page.wait_for_timeout(3000)
        page.screenshot(path='shots/2.png')
        key('l')
        page.wait_for_timeout(1500)
        page.screenshot(path='shots/3.png')
