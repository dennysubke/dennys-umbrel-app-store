from browser import launch,sync_playwright
import sys,secrets
origin=sys.argv[1]
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(base_url=origin,locale='en-US',viewport={'width':1440,'height':692},device_scale_factor=2,reduced_motion='reduce',service_workers='block')
    page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
    page.goto('/',wait_until='domcontentloaded')
    search=page.locator('#searchfield')
    def choose(term):
        search.fill('')
        search.press_sequentially(term)
        card=page.locator('section.bridge-card:visible').filter(has_text=term).first
        card.locator('label.showmore').click()
        return card
    def snap(name):
        page.evaluate('document.fonts.ready')
        page.screenshot(path='screens/'+name+'.png',animations='disabled')
    card=choose('FeedMerge')
    card.locator('[name=feed_name]').fill('Morning Edition')
    card.locator('[name=feed_1]').fill('https://example.org/science.xml')
    card.locator('[name=feed_2]').fill('https://example.org/nature.xml')
    card.evaluate('el => el.scrollIntoView({block:"start"})')
    snap('combined')
    browser.close()
