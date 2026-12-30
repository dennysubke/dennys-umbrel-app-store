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
        page.screenshot(path='shots/1.png')
        page.keyboard.press('Escape')
        page.wait_for_timeout(3000)
        page.screenshot(path='shots/2.png')
        page.keyboard.press('Control+n')
        page.wait_for_timeout(4500)
        page.screenshot(path='shots/3.png')
