"""Check privacy defaults and a real generated album after restart."""
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    expect(page).to_have_title('Fussel Gallery')
    expect(page.get_by_role('link', name='Photos', exact=True).first).to_be_visible()
    root = '/static/_gallery/data/'
    settings = page.request.get(root + 'site.json').json()
    assert settings['allow_download'] is False
    assert settings['people_enabled'] is False
    photos = page.request.get(root + 'photos.json').json()
    if phase == 'install':
        assert not photos
    else:
        assert len(photos) == 1 and photos[0]['albumSlug'] == 'coast'
        image = page.request.get(photos[0]['src'])
        assert image.ok and image.headers['content-type'].startswith('image/')
        page.get_by_text('Coast', exact=True).first.click()
        expect(page.locator('img').nth(1)).to_be_visible()
