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
    page.keyboard.press('Escape')
    page.wait_for_timeout(1000)
    def field(x,y,value):
        page.mouse.click(x,y)
        page.keyboard.press('Control+a')
        page.keyboard.type(value,delay=125)
        page.wait_for_timeout(300)
    field(245,276,'/exchange')
    page.keyboard.press('Enter')
    page.wait_for_timeout(1000)
    field(105,131,'127.0.0.1')
    field(660,131,'2121')
    page.mouse.click(767,130)
    page.wait_for_timeout(2400)
    page.keyboard.press('Enter')
    page.wait_for_timeout(4200)
    if phase == 'install':
        page.mouse.dblclick(52,511,delay=85)
        page.wait_for_timeout(2400)
    for i, key in enumerate([None,'Control+s','F3'],1):
        if key:
            page.keyboard.press(key)
            page.wait_for_timeout(1400)
        page.screenshot(path=f'shots/{i}.png')
        if key:
            page.keyboard.press('Escape')
            page.wait_for_timeout(750)
