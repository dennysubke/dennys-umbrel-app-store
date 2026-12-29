from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width': 1440, 'height': 704})
    page.goto('/?folder=/config/workspace')
    entry = page.locator('.monaco-list-row').filter(has_text='reef.js').first
    expect(entry).to_be_visible(timeout=90000)
    page.keyboard.press('Escape')
    entry.dblclick()
    editor = page.locator('.editor-instance .monaco-editor .view-lines').first
    expect(editor).to_contain_text('coral', timeout=30000)
    if phase == 'install':
        editor.locator('.view-line').first.click()
        page.keyboard.press('Control+Home')
        page.keyboard.press('End')
        page.keyboard.insert_text('  // Reef survey log')
        page.keyboard.press('Control+s')
        expect(page.locator('.tab.dirty')).to_have_count(0)
        page.wait_for_timeout(1200)
    expect(editor).to_contain_text('Reef survey log')
    if phase == 'restart':
        page.mouse.move(10, 620)
        page.keyboard.press('Escape')
        page.keyboard.press('Control+Alt+b')
        page.wait_for_timeout(1200)
        page.screenshot(path='shots/1.png')
        page.keyboard.press('Control+Shift+f')
        page.keyboard.insert_text('coral')
        page.keyboard.press('Enter')
        page.get_by_text('Open in editor', exact=False).first.click()
        page.wait_for_timeout(1500)
        page.screenshot(path='shots/2.png')
        page.keyboard.press('Control+,')
        page.wait_for_timeout(1800)
        page.screenshot(path='shots/3.png')
