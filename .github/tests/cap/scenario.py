import os
import re


def verify(page, phase, fixture, version):
    page.goto('/', wait_until='domcontentloaded')
    page.locator('input[type=password]').first.fill(os.environ.pop('INITIAL_LOGIN'))
    with page.expect_navigation(wait_until='domcontentloaded'):
        page.locator('button[type=submit]').first.click()
    page.wait_for_function("!!localStorage.getItem('cap_auth')")
    site = page.evaluate("""async create => {
        const {token, hash} = JSON.parse(localStorage.getItem('cap_auth'));
        const headers = {Authorization: 'Bearer ' + btoa(JSON.stringify({token, hash})),
                         'Content-Type': 'application/json'};
        const name = 'Stadium tickets';
        if (create) {
            const res = await fetch('/server/keys', {method:'POST', headers, body:JSON.stringify({name})});
            if (!res.ok) throw Error('Could not create site: ' + res.status);
        }
        const list = await fetch('/server/keys', {headers});
        if (!list.ok) throw Error('Could not list sites: ' + list.status);
        return (await list.json()).find(k => k.name === name)?.siteKey;
    }""", phase == 'install')
    assert site and re.fullmatch('[a-f0-9]{10}', site)
    record = fixture / 'cap-site'
    if phase == 'install':
        record.write_text(site)
    assert record.read_text() == site
    page.goto('/')
    page.get_by_text('Stadium tickets', exact=True).first.wait_for(state='attached')
    if phase == 'install':
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1330, 'height': 637})

        def shoot(n):
            page.mouse.move(0, 0)
            page.wait_for_timeout(850)
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        for _ in range(10):
            assert page.request.post(f'/{site}/challenge').ok
            page.wait_for_timeout(470)
        page.wait_for_timeout(7500)
        for n, tab in enumerate(['activity', 'rules', 'events', 'account-settings'], 1):
            page.goto(f'/keys/{site}/{tab}')
            page.wait_for_timeout(1500)
            if page.get_by_text('Skip setup', exact=True).is_visible():
                page.get_by_text('Skip setup', exact=True).click()
            if 'sk-' in page.locator('body').inner_text():
                raise RuntimeError('Check view before capture')
            page.wait_for_timeout(4300)
            shoot(n)
        page.get_by_text('Instance settings', exact=True).first.click()
        page.wait_for_timeout(1800)
        if 'sk-' not in page.locator('body').inner_text():
            shoot(5)
