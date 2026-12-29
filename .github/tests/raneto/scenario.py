import os
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    login = api.post('/rn-login', form={'username': 'editor', 'password': os.environ.pop('INITIAL_LOGIN')})
    assert login.json()['status'] == 1
    if phase == 'install':
        create = api.post('/rn-add-page', form={'category': 'usage', 'name': 'catalog'})
        assert create.json()['status'] == 0
        article = """## Build a reference library

Use one Markdown file per guide. Group related articles into folders so readers can browse by topic or search across the entire collection.

## Organize your cards

1. Choose a short, descriptive title.
2. Add a description that explains when the guide is useful.
3. Link to the next guide with a relative path.

## Navigation

See [Creating pages](/usage/creating-pages) for more examples."""
        saved = api.post('/rn-edit', form={'file': 'usage/catalog.md', 'content': article,
                         'meta_title': 'Library catalog', 'meta_description': 'Organize your guides', 'meta_sort': '1'})
        assert saved.json()['status'] == 0
    page.goto('/usage/catalog')
    expect(page.locator('body')).to_contain_text('Organize your cards')
    if phase == 'restart':
        page.set_viewport_size({'width': 1440, 'height': 704})
        for n, url in enumerate(['/', '/usage/catalog', '/?search=configuration'], 1):
            page.goto(url, wait_until='networkidle')
            page.screenshot(path=f'shots/{n}.png')
