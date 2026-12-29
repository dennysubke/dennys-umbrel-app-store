from datetime import date, timedelta
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    title = 'The neighbourhood garden exchange'
    if phase == 'install':
        cdp = page.context.new_cdp_session(page)
        cdp.send('WebAuthn.enable')
        cdp.send('WebAuthn.addVirtualAuthenticator', {'options': {
            'protocol': 'ctap2', 'transport': 'internal', 'hasResidentKey': True,
            'hasUserVerification': True, 'isUserVerified': True,
            'automaticPresenceSimulation': True,
        }})
        page.goto('/login')
        page.locator('input[name=name]').fill('Green Street')
        page.locator('input[name=email]').fill('garden@example.org')
        page.locator('form[action$="/auth/create-user"] button').click()
        page.locator('#register-form button').click()
        page.wait_for_url('**/')
        page.goto('/logout')
        page.goto('/login')
        page.locator('#login-form button').click()
        page.wait_for_url('**/')
        page.goto('/new')
        expect(page.locator('form[action$="/create"]')).to_have_count(1)
        entries = [(title, 'Bring seedlings to swap and meet the gardeners behind the new orchard.', 'The Glasshouse'),
                   ('Wildflower walk', 'Identify native plants along the canal with a local botanist.', 'South Gate'),
                   ('Build a balcony planter', 'A practical workshop on growing herbs in small spaces.', 'Potting Shed')]
        for i, (name, summary, place) in enumerate(entries):
            when = date.today() + timedelta(days=4 + 7 * i)
            result = page.evaluate("""async data => {
                const form = new URLSearchParams(data);
                form.set('_token', document.querySelector('meta[name=csrf-token]').content);
                const res = await fetch('/create', {method:'POST', body:form});
                return res.status;
            }""", dict(name=name, summary=summary, description=summary, location_name=place,
                       start_date=when.isoformat(), start_time='10:00', end_time='12:00',
                       timezone='Europe/London', status='confirmed'))
            assert result == 200, ('create', result)
    page.goto('/')
    expect(page.locator('body')).to_contain_text(title)
    if phase == 'install':
        import os
        from pathlib import Path
        path = Path(os.environ['RUNNER_TEMP']) / 'diary'
        path.mkdir(exist_ok=True)
        page.set_viewport_size({'width': 1250, 'height': 598})
        detail = page.get_by_text(title, exact=True).first.locator('xpath=ancestor-or-self::a[1]').get_attribute('href')
        for n, url in enumerate(['/', detail, '/new'], 1):
            page.goto(url)
            page.wait_for_timeout(1600)
            page.screenshot(path=path / f'{n}.png', animations='disabled')
