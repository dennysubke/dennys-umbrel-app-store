import json
import os
import sys
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import expect, sync_playwright

state = Path(os.environ['MEMTLY_TEST_STATE'])
origin = os.environ['MEMTLY_TEST_ORIGIN']
phase = sys.argv[1]
credentials = json.loads((state / 'credentials.json').read_text())

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv('MEMTLY_TEST_BROWSER'))
    admin = browser.new_page(viewport={'width': 820, 'height': 820})
    admin.goto(origin + '/Account/Login', wait_until='networkidle')
    admin.locator('.input-username').fill(credentials['defaultUsername'])
    admin.locator('.input-password').fill(credentials['defaultPassword'])
    admin.locator('#btnLogin').click()
    admin.wait_for_url(origin + '/Account')
    admin.goto(origin + '/Account?tab=Galleries', wait_until='networkidle')
    invitation = admin.locator('tr[data-gallery-identifier="default"] .btnOpenGallery').get_attribute('data-url')
    assert urlsplit(invitation).scheme == 'https' and urlsplit(invitation).netloc == urlsplit(origin).netloc
    assert 'key=' in urlsplit(invitation).query

    guest = browser.new_page()
    guest.goto(origin + '/Account', wait_until='networkidle')
    expect(guest.locator('#frmLogin')).to_be_visible()
    guest.goto(origin + '/Gallery?identifier=default', wait_until='networkidle')
    expect(guest.locator('#gallery-key')).to_be_visible()
    if phase == 'upload':
        guest.goto(invitation, wait_until='networkidle')
        qr_link = guest.locator('.qrcode-wrapper').get_attribute('data-value')
        assert qr_link.startswith(origin + '/') and 'key=' in urlsplit(qr_link).query
        (state / 'invitation').write_text(qr_link)
        guest.goto(qr_link, wait_until='networkidle')
        assert guest.evaluate('window.isSecureContext && typeof crypto.randomUUID === "function"')
        with guest.expect_response(lambda r: r.url.endswith('/Gallery/UploadCompleted'), timeout=60000) as completed:
            guest.locator('input.upload-input').set_input_files([state / 'party.png', state / 'clip.mp4'])
        assert completed.value.ok and completed.value.json()['success']
        admin.goto(origin + '/Account?tab=Reviews', wait_until='networkidle')
        pending = admin.locator('.pending-approval')
        expect(pending).to_have_count(2)
        for image in pending.locator('.media-viewer-item > img').all():
            src = image.get_attribute('src')
            response = admin.request.get(origin + '/' + src.lstrip('/'))
            assert '/thumbnails/' in src and response.ok and len(response.body()) > 100
        for _ in range(2):
            with admin.expect_response(lambda r: r.url.endswith('/Account/ReviewPhoto')) as review:
                admin.locator('.btnReviewApprove').first.click()
            assert review.value.json()['success']
        expect(pending).to_have_count(0)

    guest.goto((state / 'invitation').read_text(), wait_until='networkidle')
    media = guest.locator('.image-group a.media-viewer-item')
    expect(media).to_have_count(2)
    originals = [guest.request.get(urljoin(origin, link.get_attribute('href'))) for link in media.all()]
    assert all(r.ok for r in originals)
    assert {r.body() for r in originals} == {(state / 'party.png').read_bytes(), (state / 'clip.mp4').read_bytes()}
    guest.goto((state / 'invitation').read_text() + '&mode=Slideshow', wait_until='networkidle')
    expect(guest.locator('#gallery-slideshow img.slideshow-slide-img')).to_have_count(1)
    expect(guest.locator('#gallery-slideshow video source')).to_have_count(1)
    print(f'{phase} passed for guest invitations, photo, video and slideshow')
    browser.close()
