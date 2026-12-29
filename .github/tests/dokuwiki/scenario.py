import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    key = fixture / 'local-wiki'
    if phase == 'install':
        key.write_text(secrets.token_hex(18))
        key.chmod(0o600)
        page.goto('/install.php?l=en')
        page.locator('#acl').check()
        for field, value in {'title': 'Field Notes', 'superuser': 'editor', 'fullname': 'Field Editor',
                             'email': 'editor@example.org', 'password': key.read_text(), 'confirm': key.read_text()}.items():
            page.locator('#' + field).fill(value)
        page.locator('#policy').select_option('2')
        page.locator('#allowreg').uncheck()
        page.locator('#pop').uncheck()
        page.locator('button[name=submit]').click()
    page.goto('/doku.php?id=start&do=login')
    page.locator('input[name=u]').fill('editor')
    page.locator('input[name=p]').fill(key.read_text())
    page.locator('#dw__login button').click()
    expect(page.locator('body').first).to_contain_text('Field Editor')
    if phase == 'install':
        page.goto('/doku.php?id=start&do=edit')
        page.locator('#wiki__text').fill("""====== Alpine field guide ======
A shared notebook for the natural history team. Follow the links below to plan a survey or review the last expedition.

===== Summer surveys =====
^ Habitat ^ Species ^ Best time ^
| Limestone ridge | Alpine ibex | Sunrise |
| North meadow | Mountain arnica | Midday |
| Glacier lake | Common sandpiper | Dusk |

===== Before leaving =====
  * Check the [[weather|weather log]] for overnight frost.
  * Bring the [[equipment|field kit]] and spare batteries.
  * Record sightings in the [[journal|trip journal]].""")
        page.locator('#edit__summary').fill('Add the summer survey schedule')
        page.locator('#edbtn__save').click()
    page.goto('/doku.php?id=start')
    expect(page.locator('.page').first).to_contain_text('Alpine ibex')
    if phase == 'restart':
        page.set_viewport_size({'width': 1440, 'height': 704})
        for n, action in enumerate(['show', 'edit', 'admin'], 1):
            page.goto('/doku.php?id=start&do=' + action, wait_until='networkidle')
            page.screenshot(path=f'shots/{n}.png')
