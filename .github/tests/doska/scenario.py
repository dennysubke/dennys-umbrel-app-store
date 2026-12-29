from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.evaluate("""() => {
        localStorage.setItem('onboarding-seen', '1');
        localStorage.setItem('whats-new-seen', '0.32.0');
    }""")
    page.reload()
    def button(name):
        return page.get_by_role('button', name=name, exact=True)
    def field(name):
        return page.get_by_role('textbox', name=name, exact=True)
    page.get_by_placeholder('Login', exact=True).fill('admin')
    page.get_by_placeholder('Password', exact=True).fill((fixture / 'owner').read_text().strip())
    button('Sign in').click()
    expect(page.locator('[data-slot="sidebar"]').get_by_text('admin', exact=True)).to_be_visible()
    board = 'Wildflower Journal'
    first = 'Illustrate the alpine meadow'
    if phase == 'install':
        page.goto('/')
        button('Create a board').click()
        page.wait_for_url('**/d/board-**')
        button('Empty').click()
        page.locator('header').get_by_text('Untitled board', exact=True).click()
        field('Board name').fill(board)
        field('Board name').press('Enter')
        def column(name):
            button('Add column').click()
            page.get_by_role('group', name='New column').get_by_text('New column').click()
            field('Rename New column').fill(name)
            field('Rename New column').press('Enter')
            expect(page.get_by_role('group', name=name)).to_be_visible()
        def card(name, title, notes):
            button('Add card to ' + name).click()
            field('Title').fill(title)
            field('Notes').fill(notes)
            button('Close card').click()
            expect(field('Title')).to_have_count(0)
            expect(page.get_by_text(title, exact=True).first).to_be_visible()
        column('Sketchbook')
        card('Sketchbook', first, '## Field notes\nLook for the purple bells along the ridge.\n\n- [x] Choose a viewpoint\n- [ ] Mix the watercolors\n- [ ] Add botanical labels')
        page.wait_for_timeout(3500)
    else:
        button(board).click()
    expect(page.get_by_text(first, exact=True).first).to_be_visible()
    if phase == 'install':
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1630, 'height': 780})
        def shot(n):
            page.mouse.move(2, 2)
            page.wait_for_timeout(1200)
            page.screenshot(path=path / f'{n}.png', animations='disabled')
        card('Sketchbook', 'Study the petals', 'Compare **gentian** and **bellflower** shapes.')
        column('In the field')
        card('In the field', 'Follow the woodland path', '## Morning walk\n- [x] Pack the hand lens\n- [ ] Photograph the moss\n- [ ] Record the birdsong')
        card('In the field', 'Gather color references', 'Pine green, warm ochre and pale lavender.')
        column('In print')
        card('In print', 'The spring collection', '## First edition\nTwelve botanical prints on cotton paper.')
        card('In print', 'Bind the journal', '- [x] Fold the sheets\n- [x] Stitch the spine')
        for idx, name in enumerate(['Sketchbook','In the field','In print']):
            expect(page.get_by_role('menu')).to_have_count(0)
            button(name + ' actions').click()
            page.locator('[data-slot="menu-sub-trigger"]').filter(has_text='Color').hover()
            page.get_by_role('menuitem', name=['Violet','Amber','Teal'][idx], exact=True).click()
            page.keyboard.press('Escape')
        page.wait_for_timeout(4800)
        page.get_by_role('group', name='Sketchbook').evaluate("el => el.scrollIntoView({inline:'start', block:'nearest'})")
        shot(1)
        page.get_by_text(first, exact=True).first.click()
        button('Close card').wait_for()
        shot(2)
        button('Close card').click()
        button('Show rows').click()
        expect(page.get_by_role('heading', name='No deadline')).to_be_visible()
        shot(3)
