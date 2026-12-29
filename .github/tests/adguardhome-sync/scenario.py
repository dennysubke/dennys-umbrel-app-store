from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.set_viewport_size({'width':1440,'height':704})
    page.goto('/')
    expect(page.locator('h1')).to_have_text('AdGuard Home sync')
    if phase == 'install':
        page.wait_for_timeout(1200)
        page.screenshot(path='shots/1.png')
    with page.expect_response('**/api/v1/sync', timeout=60000) as response:
        page.locator('#sync').click()
    assert response.value.ok
    page.locator('#showLogs').click()
    expect(page.locator('#logs')).to_contain_text('Sync done', timeout=20000)
    expect(page.locator('#replica_0')).to_have_class('btn btn-success', timeout=15000)
    page.wait_for_timeout(1200)
    if phase == 'install':
        page.locator('.dropdown-toggle').click()
        page.wait_for_timeout(400)
        page.screenshot(path='shots/3.png')
    else:
        page.reload()
        expect(page.locator('#dnsQueriesChart')).to_be_visible()
        page.wait_for_timeout(1800)
        page.screenshot(path='shots/2.png')
