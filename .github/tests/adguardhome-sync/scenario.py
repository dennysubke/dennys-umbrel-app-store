from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    page.goto('/')
    expect(page.locator('h1')).to_have_text('AdGuard Home sync')
    with page.expect_response('**/api/v1/sync', timeout=60000) as response:
        page.locator('#sync').click()
    assert response.value.ok
    page.locator('#showLogs').click()
    expect(page.locator('#logs')).to_contain_text('Sync done', timeout=20000)
    expect(page.locator('#replica_0')).to_have_class('btn btn-success', timeout=15000)
