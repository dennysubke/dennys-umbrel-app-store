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
        import base64, os
        os.makedirs('shots',exist_ok=True)
        def safe(name):
            img = page.screenshot()
            changes = page.evaluate("""async data => {
                const im = new Image(); im.src='data:image/png;base64,'+data;await im.decode();
                const c=document.createElement('canvas');c.width=1440;c.height=704;
                const ctx=c.getContext('2d');ctx.drawImage(im,0,0);
                const p=ctx.getImageData(500,32,440,380).data;
                let m=0;for(let i=4;i<p.length;i+=4) if(Math.abs(p[i]-p[i-4])>90)m++;
                return m;
            }""",base64.b64encode(img).decode())
            print('Edge count', name,changes)
            if changes<2600:
                with open('shots/'+name+'.png','wb') as f: f.write(img)
        safe('1')
        tap(721,476)
        page.wait_for_timeout(2100)
        key('Enter')
        page.wait_for_timeout(1200)
        safe('2')
        tap(1370,60)
        safe('3')
        tap(685,225)
        safe('a')
