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
        key('Escape')
        key('Escape')
        page.mouse.move(640,350)
        page.mouse.wheel(0,-290)
        page.mouse.move(640,350)
        page.wait_for_timeout(2500)
        page.screenshot(path='shots/1.png')
        key('Tab')
        page.mouse.wheel(0,-360)
        page.wait_for_timeout(2000)
        page.screenshot(path='shots/a.png')
        key('Tab')
        chord('Shift','Alt','KeyZ')
        page.screenshot(path='shots/clean.png')
        for j in range(4):
            chord('Control','PageDown')
            page.wait_for_timeout(3000)
            page.screenshot(path=f'shots/{j+2}.png')
            if j in [0,2,3]:
                page.mouse.move(896,325)
                chord('Shift','Alt','KeyZ')
                page.screenshot(path=f'shots/v{j}.png')
