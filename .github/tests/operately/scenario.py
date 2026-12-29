import secrets
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    def field(name):
        return page.locator(f'[data-test-id="{name}"]')

    project = 'Design the summer collection'
    key = fixture / 'workspace'
    location = fixture / 'project'
    if phase == 'install':
        key.write_text(secrets.token_hex(10) + 'Az7!')
        key.chmod(0o600)
        page.goto('/setup')
        for name, value in [('company-name', 'Alpine Studio'), ('full-name', 'Alex Morgan'),
                            ('email', 'alex@example.org'), ('title', 'Design Lead'),
                            ('password', key.read_text()), ('password-confirmation', key.read_text())]:
            field(name).fill(value)
        field('submit-form').click()
        field('first-project-name').fill(project)
        field('create-first-project').click()
        field('project-page').wait_for()
        location.write_text(urlsplit(page.url).path)
    else:
        page.goto('/log_in')
        page.get_by_placeholder('your@email.com').fill('alex@example.org')
        page.locator('input[type=password]').fill(key.read_text())
        field('submit').click()
        field('login-page').wait_for(state='hidden')
        page.goto(location.read_text())
        field('project-page').wait_for()
    expect(page.get_by_text(project, exact=True).first).to_be_visible()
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
            assert key.read_text() not in page.locator('body').inner_text()
            page.screenshot(path=path / f'{n}.png', animations='disabled')

        shot(1)
        field('tab-tasks').click()
        for task in ['Choose a coastal color palette', 'Photograph the linen samples', 'Review the print proofs', 'Publish the lookbook']:
            page.get_by_role('button', name='New task', exact=True).first.click(timeout=9000)
            page.get_by_placeholder('Enter task title').fill(task)
            page.get_by_role('button', name='Create task', exact=True).click()
            page.get_by_text(task, exact=True).first.wait_for()
        shot(2)
        page.get_by_text('Review the print proofs', exact=True).first.click()
        shot(3)
