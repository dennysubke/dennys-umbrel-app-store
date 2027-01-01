from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    mode=sys.argv[2]
    assert page.request.get('/version').text().strip()=='2.39.0'
    assert page.request.get('/config/config.js').status==404
    page.goto('/')
    page.locator('.clock-hour-digital').first.wait_for()
    if mode=='world':
        page.locator('.clock-face').nth(2).wait_for()
        page.get_by_text('Tokyo',exact=True).wait_for()
    elif mode=='sky':
        page.locator('.moon').wait_for()
        page.locator('.sun').wait_for()
    else:
        page.locator('.compliments').wait_for()
    page.evaluate('document.fonts.ready')
    page.evaluate('Promise.all(document.getAnimations().filter(a=>a.effect.getTiming().iterations!==Infinity).map(a=>a.finished.catch(()=>{})))')
    page.screenshot(path='screens/'+mode+'.png',animations='disabled')
    browser.close()
