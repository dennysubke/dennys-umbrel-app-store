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
    if phase == 'install':
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1570, 'height': 750})

        def shot(n):
            page.mouse.move(2, 2)
            page.wait_for_timeout(2300)
            assert not page.locator('input[type=password]').count()
            assert (fixture / 'owner').read_text().strip() not in page.locator('body').inner_text()
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        shot(2)
        page.goto('/me/new')
        page.locator('#writer').fill('# ' + title + '\n\n' + body)
        page.locator('#writer').press('Control+Home')
        page.locator('#writer').blur()
        shot(1)
        for name, text in [
            ('Postcards from the coast', 'A week of rain, a yellow lighthouse and the long walk back along the dunes.'),
            ('A garden after dark', 'At dusk, the jasmine opens and the stone path gives back the heat of the afternoon.'),
            ('A map of small bookstores', 'My favorite shop has no sign. Look for the blue bicycle leaning against the door.')]:
            page.evaluate("""async data => {
                const res = await fetch('/api/posts', {method:'POST', headers:{'Content-Type':'application/json'},
                    body:JSON.stringify(data)});
                if (!res.ok) throw new Error('Draft status ' + res.status);
            }""", dict(title=name, body=text, font='serif'))
        page.goto('/me/posts/')
        expect(page.locator('body')).to_contain_text('Postcards from the coast')
        shot(3)
