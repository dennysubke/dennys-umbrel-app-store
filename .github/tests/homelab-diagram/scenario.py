from browser import launch, sync_playwright
from playwright.sync_api import expect

with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(locale='en-US',viewport={'width':1500,'height':720},device_scale_factor=2)
    page.set_default_timeout(60000)
    expect.set_options(timeout=30000)
    origin='http://127.0.0.1:6952/'
    page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin) else r.abort())
    page.goto(origin)
    def click(name):
        page.get_by_role('button',name=name,exact=True).click()
    def shot(name):
        page.mouse.move(1,1)
        page.evaluate('document.fonts.ready')
        page.evaluate('new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done(true))))')
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    click('Load example lab')
    expect(page.locator('main.canvas-wrap')).to_contain_text('pfSense')
    shot('diagram')
    click('Export image')
    expect(page.get_by_role('dialog').get_by_role('button',name='SVG')).to_be_visible()
    shot('export')
    page.get_by_role('dialog').get_by_role('button',name='Close').click()
    click('Inventory')
    expect(page.locator('section.inventory')).to_contain_text('pfSense')
    shot('inventory')
    browser.close()
