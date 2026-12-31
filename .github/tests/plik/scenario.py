from playwright.sync_api import expect
import re

def capture(p,mode,shot):
    p.get_by_text('Drop, paste or click to select files').wait_for()
    word=p.locator('.plik-logo-text:visible').first
    expect(word).to_have_text('Plik')
    p.evaluate('document.fonts.ready')
    temp=p.context.new_cdp_session(p)
    box=word.bounding_box()
    import base64
    data=temp.send('Page.captureScreenshot',{'format':'png','clip':dict(box,scale=10)})
    with open('shots/mark.png','wb') as f:f.write(base64.b64decode(data['data']))
    p.get_by_text('Paste text',exact=True).click()
    p.locator('.cm-content, textarea').first.fill('Harbor walk | Saturday\n\n08:15  Meet by the old fish market\n09:00  Board the ferry to West Pier\n10:30  Sketch the lighthouse from the dunes\n12:00  Picnic at the rowing club\n\nPack a windbreaker, a pencil and a thermos.')
    p.get_by_placeholder('paste.txt').fill('Itinerary.txt')
    p.mouse.move(15,15)
    shot('2')
    p.get_by_role('button',name='Add',exact=True).click()
    expect(p.get_by_text('Itinerary.txt',exact=True).first).to_be_visible()
    names=['Ferry times.csv','Harbor guide.md','Packing list.txt']
    p.locator('input[type=file]').set_input_files([dict(name=n,mimeType='text/plain',buffer=d.encode()) for n,d in zip(names,['Pier,Time\nWest,09:00\nSouth,12:15','# West Pier\nFollow the blue trail to the dune path.','Notebook, camera and a spare pair of socks.'])])
    p.get_by_text('Packing list.txt',exact=True).first.wait_for()
    shot('1')
    with p.expect_response(lambda r:r.url.endswith('/upload') and r.request.method=='POST') as event:
        p.get_by_role('button',name='Upload',exact=True).click()
    link=p.get_by_role('link',name='Itinerary.txt')
    expect(link.first).to_be_visible()
    identifier=event.value.json()['id']
    assert re.fullmatch('[A-Za-z0-9_-]+',identifier)
    p.evaluate('localStorage.clear();sessionStorage.clear()')
    p.goto('about:blank')
    p.context.clear_cookies()
    p.goto('/#/?id='+identifier)
    expect(p.get_by_role('link',name='Packing list.txt').first).to_be_visible()
    assert 'uploadToken' not in p.locator('body').inner_text()
    shot('3')
