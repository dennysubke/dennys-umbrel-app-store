import json
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.goto('/', wait_until='domcontentloaded')
    if phase == 'install':
        page.locator('#page-name').fill('Studio')
        with page.expect_response(lambda r: r.url.endswith('/api/setup')) as setup:
            page.locator('#setup-submit').click()
        result = setup.value
        assert result.ok, ('setup', result.status, 'cross-origin' in result.text(),
                           'permission' in result.text().lower())
        page.locator('#editor-toggle').wait_for(state='attached')
        expect(page.locator('.editor-palette').first).to_be_visible(timeout=20000)
        page.locator('#editor-toggle').click()
        expect(page.locator('.editor-palette')).to_have_count(0)
        origin = page.evaluate('location.origin')

        def save(**body):
            response = page.context.request.post('/api/editor/config', data=body,
                                                 headers={'Origin': origin})
            assert response.ok, (body['op'], body.get('widgetType'), response.status)
            page.wait_for_timeout(1300)

        groups = [dict(title=name, links=[dict(title=t, url=u) for t, u in links])
                  for name, links in [
                      ('Design', [('Blender', 'https://www.blender.org/'), ('Inkscape', 'https://inkscape.org/'), ('Krita', 'https://krita.org/')]),
                      ('Development', [('Python', 'https://python.org/'), ('Git', 'https://git-scm.com/'), ('Rust', 'https://rust-lang.org/')]),
                      ('Library', [('Open Library', 'https://openlibrary.org/'), ('Gutenberg', 'https://www.gutenberg.org/'), ('Wikimedia', 'https://www.wikimedia.org/')]),
                  ]]
        save(op='addWidget', page=0, path=[0, 0], widgetType='search', fields={})
        save(op='addWidget', page=0, path=[0, 1], widgetType='bookmarks',
             fields={'title': 'Studio resources'}, rawFields={'groups': json.dumps(groups)})
        save(op='addColumn', page=0, index=1, size='small')
        save(op='addWidget', page=0, path=[1, 0], widgetType='clock',
             fields={'title': 'World clocks'}, rawFields={'timezones': json.dumps([
                 dict(timezone='Europe/Paris', label='Paris'), dict(timezone='Asia/Tokyo', label='Tokyo')])})
        save(op='addWidget', page=0, path=[1, 1], widgetType='calendar', fields={})
        page.goto('/', wait_until='domcontentloaded')
    expect(page.locator('body')).to_contain_text('Inkscape', timeout=20000)
    expect(page.locator('body')).to_contain_text('Tokyo', ignore_case=True)
    page.locator('#editor-toggle').click()
    expect(page.locator('.editor-palette').first).to_be_visible()
    if phase == 'install':
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1330, 'height': 637})

        def shoot(n):
            page.wait_for_timeout(850)
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        page.mouse.move(550, 310)
        shoot(2)
        page.locator('#editor-toggle').click()
        expect(page.locator('.editor-palette')).to_have_count(0)
        expect(page.locator('body')).to_contain_text('Inkscape')
        page.mouse.move(550, 310)
        shoot(1)
        page.locator('#editor-toggle').click()
        page.locator('.editor-styling-trigger').click()
        expect(page.locator('.editor-theme-picker')).to_be_visible()
        page.mouse.move(100, 310)
        shoot(3)
