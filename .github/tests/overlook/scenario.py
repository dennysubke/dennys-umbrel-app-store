import sys, time, urllib.request
from browser import launch, sync_playwright
origin = sys.argv[1]
for _ in range(60):
    with urllib.request.urlopen(origin+'/snapshot',timeout=6) as result:
        if b'Archive mirror' in result.read():
            break
    time.sleep(2)
else:
    raise RuntimeError('No Gatus results')
with sync_playwright() as pw:
    browser = launch(pw)
    page = browser.new_page(locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block',color_scheme='dark')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    def snap(name):
        page.evaluate('document.fonts.ready')
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    page.goto(origin+'/')
    page.locator('a.nav[href="apps"]').wait_for()
    snap('overview')
    for area in ['storage','apps']:
        page.locator('a.nav[href="'+area+'"]').click()
        page.locator('a.nav[aria-current="page"][href="'+area+'"]').wait_for()
        page.wait_for_load_state('networkidle')
        snap(area)
    page.keyboard.press('Control+k')
    page.locator('#palette-q').wait_for()
    snap('launcher')
    browser.close()
