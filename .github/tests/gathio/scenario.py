"""Exercise the editor and reopen the guest page after an Umbrel restart."""
from datetime import date, timedelta
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    saved = fixture / 'guest-path'
    origin = urlsplit(page.url)
    base = f'{origin.scheme}://{origin.netloc}'
    assert origin.scheme == 'https'
    if phase == 'install':
        page.goto(base + '/new')
        page.locator('#showNewEventFormButton').click()
        day = (date.today() + timedelta(days=14)).isoformat()
        for field, value in [('eventName', 'Lantern picnic'), ('eventLocation', 'South lawn'),
                             ('eventStart', day + 'T13:00'), ('eventEnd', day + 'T15:00'),
                             ('eventDescription', 'Bring a blanket'), ('hostName', 'River'),
                             ('creatorEmail', 'river@example.org')]:
            page.locator('#' + field).fill(value)
        page.locator('#timezone').select_option('Europe/Berlin', force=True)
        page.locator('#newEventFormSubmit').click()
        expect(page.locator('.p-name').first).to_have_text('Lantern picnic')
        url = urlsplit(page.url)
        assert url.netloc == origin.netloc and url.path != '/new'
        saved.write_text(url.path)
    page.goto(base + saved.read_text())
    expect(page.locator('.p-name').first).to_have_text('Lantern picnic')
    expect(page.locator('.p-location').first).to_have_text('South lawn')
    expect(page.locator('.p-summary').first).to_contain_text('Bring a blanket')
    expect(page.locator('#exportICS')).to_be_visible()
