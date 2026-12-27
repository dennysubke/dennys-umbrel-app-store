"""Record a journey and confirm it survives an Umbrel restart."""
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    origin = urlsplit(page.url)
    assert origin.scheme == 'https'
    base = f'https://{origin.netloc}'
    page.goto(base + '/')
    page.locator('a[href="/map/world"].map-box').click()
    expect(page.locator('h1#title')).to_have_text('World')
    expect(page.locator('#share-button')).to_have_count(0)
    if phase == 'install':
        data = dict(type='world', code='IT', year='2024', url='', scratch=True)
        response = page.request.post(base + '/scratch', data=data)
        assert response.status == 200 and response.json()['status'] == 200
        page.reload()
    assert page.evaluate("scratchedObjects.some(v => v.code === 'IT' && v.year === '2024')")
    page.goto(base + '/')
    page.locator('.section-collapsible-button').filter(has_text='World').click()
    row = page.locator('tr').filter(has_text='Italy').filter(has_text='2024')
    expect(row).to_be_visible()
