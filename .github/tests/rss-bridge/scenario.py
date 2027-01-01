def verify(page, phase, fixture, version):
    page.goto('/',wait_until='domcontentloaded')
    search=page.locator('#searchfield')
    def choose(term):
        search.fill('')
        search.press_sequentially(term)
        card=page.locator('section.bridge-card:visible').filter(has_text=term).first
        card.locator('label.showmore').click()
        return card
    assert version in page.locator('.version').inner_text()
    assert ('feeds@example.org' in page.locator('.footer').inner_text()) == (phase=='restart')
    card=choose('GitHub Releases')
    card.locator('[name=owner]').fill('RSS-Bridge')
    card.locator('[name=repo]').fill('rss-bridge')
    import xml.etree.ElementTree as ET
    atom=page.request.get('/?action=display&bridge=DemoBridge&testNumber=42&format=Atom')
    assert atom.ok and 'Awesome content' in atom.text()
    assert ET.fromstring(atom.body()).tag=='{http://www.w3.org/2005/Atom}feed'
