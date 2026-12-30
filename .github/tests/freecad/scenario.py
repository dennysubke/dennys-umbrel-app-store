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
        def load(name):
            chord('Control','KeyO')
            page.keyboard.type('/config/'+name,delay=100)
            page.wait_for_timeout(1000)
            key('Enter')
            page.wait_for_timeout(3900)
        page.screenshot(path='shots/start.png')
        key('Enter')
        page.wait_for_timeout(4000)
        for i,name in enumerate(['hub.step','bracket.step','ring.stl'],1):
            load(name)
            page.screenshot(path=f'shots/open{i}.png')
            key('Enter')
            page.wait_for_timeout(3000)
            tap(469,70)
            key('Home')
            page.keyboard.type('mesh' if i == 3 else 'part',delay=85)
            key('Enter')
            page.wait_for_timeout(2400)
            tap(680,409)
            key('0')
            key('v')
            key('f')
            if i == 2:
                key('2')
            page.screenshot(path=f'shots/{i}.png')
            if i == 3:
                key('v')
                key('3')
                page.screenshot(path='shots/wire.png')
