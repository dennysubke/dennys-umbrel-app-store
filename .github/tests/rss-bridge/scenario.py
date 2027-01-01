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
    search.press_sequentially('GitHub')
    page.get_by_text('GitHub Releases',exact=True).first.wait_for()
    snap('catalog')
    card=choose('GitHub Releases')
    card.locator('[name=owner]').fill('RSS-Bridge')
    card.locator('[name=repo]').fill('rss-bridge')
    snap('release')
    card=choose('Wikipedia bridge')
    card.locator('[name=language]').select_option('en')
    snap('articles')
    import xml.etree.ElementTree as ET
    atom=page.request.get('/?action=display&bridge=DemoBridge&testNumber=42&format=Atom')
    assert atom.ok and 'Awesome content' in atom.text()
    assert ET.fromstring(atom.body()).tag=='{http://www.w3.org/2005/Atom}feed'
    browser.close()
