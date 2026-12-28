import os


def verify(page, phase, fixture, version):
    page.locator('input[name="login"]').fill('admin')
    password = page.locator('input[name="password"]')
    password.fill(os.environ.pop('READER_PASS'))
    password.press('Enter')
    page.locator('#feedTree').wait_for(state='visible')
    assert page.locator('#headlines-frame').count() == 1
    page.get_by_text('Weekend reading', exact=True).first.wait_for(state='visible')
    if phase == 'restart':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1320, 'height': 630})
        page.get_by_text('Weekend reading', exact=True).first.click()
        page.wait_for_timeout(2500)
        page.screenshot(path=path/'01.png')
        page.goto('/prefs.php')
        page.wait_for_timeout(3000)
        page.screenshot(path=path/'03.png')
        page.get_by_text('Filters', exact=True).first.click()
        page.wait_for_timeout(1500)
        page.get_by_text('Create filter', exact=False).first.click(timeout=6500)
        page.wait_for_timeout(1200)
        page.screenshot(path=path/'02.png')
