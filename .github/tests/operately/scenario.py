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
    expect(field('project-page')).to_contain_text(project)
