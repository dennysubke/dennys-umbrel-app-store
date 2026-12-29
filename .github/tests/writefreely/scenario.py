from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.goto('/login')
    page.locator('input[name=alias]').fill('journal')
    page.locator('input[name=pass]').fill((fixture / 'owner').read_text().strip())
    page.locator('input[name=pass]').press('Enter')
    page.wait_for_url(lambda url: '/login' not in url)
    title = 'The last letterpress on Maple Street'
    body = ('At seven each morning, the windows of the print shop turn gold. '
            'Behind the glass, a row of wooden drawers holds a city of tiny metal letters.\n\n'
            '## A line at a time\n\n'
            'June picks out the first capital and slides it into the composing stick. '
            'She reads the line upside down, checking each space with her thumb.\n\n'
            'The press comes to life. A sheet of cotton paper slips beneath the rollers '
            'and emerges with a sentence you can feel.')
    if phase == 'install':
        page.evaluate("""async data => {
            const res = await fetch('/api/collections/journal/posts', {
                method:'POST', headers:{'Content-Type':'application/json'},
                body:JSON.stringify(data)
            });
            if (!res.ok) throw new Error('Article status ' + res.status);
        }""", dict(title=title, body=body, font='serif'))
    page.goto('/')
    expect(page.locator('body')).to_contain_text(title)
