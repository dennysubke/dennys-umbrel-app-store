"""Index a local example document, then search for it after restart."""
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    api = page.request
    assert api.get('/health').ok
    expect(page).to_have_title('Nogon')
    title = 'Restoring the salt marsh'
    if phase == 'install':
        expect(page.get_by_text('Add manually', exact=True).first).to_be_visible()
        entry = {'title': title, 'url': 'https://notes.invalid/marsh',
                 'text': 'A coastal marsh shelters migrating birds and young fish.'}
        result = api.post('/api/add', headers={'Origin': page.evaluate('location.origin')}, data=entry)
        assert result.status == 201
        page.reload()
    field = page.get_by_placeholder('Search...').first
    field.fill('coastal')
    field.press('Enter')
    expect(page.get_by_text(title, exact=True).first).to_be_visible()
