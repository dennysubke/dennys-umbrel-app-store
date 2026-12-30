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
        page.wait_for_timeout(6500)
        def tap(x,y):
            page.mouse.move(x,y)
            page.wait_for_timeout(350)
            page.mouse.click(x,y,delay=130)
            page.wait_for_timeout(1600)
        page.mouse.dblclick(914,23,delay=90)
        page.wait_for_timeout(1200)
        page.screenshot(path='shots/start.png')
        tap(962,472)
        page.screenshot(path='shots/1.png')
        tap(727,442)
        page.screenshot(path='shots/2.png')
        tap(1220,656)
        page.screenshot(path='shots/3.png')
