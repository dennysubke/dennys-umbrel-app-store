"""Exercise the browser-only editor, export and configuration restore."""
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    data = page.locator('#data')
    expect(data).to_be_visible()
    saved = fixture / 'sample.json'
    text = 'Workshop invitation'
    if phase == 'install':
        data.fill(text)
        page.locator('#dots-color').fill('#144488')
        page.wait_for_function("t => (localStorage.getItem('qrCodeConfig') || '').includes(t)", arg=text)
        with page.expect_download() as download:
            page.locator('#save-qr-code-config-button').click()
        download.value.save_as(saved)
        assert text in saved.read_text()
        page.reload()
        expect(page.locator('#dots-color')).to_have_value('#144488')
    else:
        with page.expect_file_chooser() as picker:
            page.locator('#load-qr-code-config-button').click()
        picker.value.set_files(saved)
        expect(data).to_have_value(text)
    expect(page.locator('#element-to-export')).to_be_visible()
    with page.expect_download() as image:
        page.locator('#download-qr-image-button-png').click()
    png = image.value.path().read_bytes()
    assert png.startswith(b'\x89PNG\r\n\x1a\n') and len(png) > 500
    page.get_by_text('Scan', exact=True).first.click()
    expect(page.get_by_text('Scan a QR Code or Barcode', exact=True)).to_be_visible()
