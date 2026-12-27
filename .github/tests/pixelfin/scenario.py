"""Save an artwork quality rule without requiring real Jellyfin credentials."""
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    expect(page).to_have_title('Pixelfin')
    assert page.request.get('/health').status == 200
    page.get_by_title('Settings', exact=True).click()
    page.locator('button[data-tab="rules"]').click()
    width = page.locator('#globalLowThresholdTable .global-thr-w').first
    height = page.locator('#globalLowThresholdTable .global-thr-h').first
    if phase == 'install':
        expect(width).not_to_have_value('737')
        width.fill('737')
        height.fill('1106')
        with page.expect_response('**/fresh/api/settings') as result:
            page.locator('button[onclick="saveGlobalThresholds()"]').click()
        assert result.value.ok
        page.reload()
        page.get_by_title('Settings', exact=True).click()
        page.locator('button[data-tab="rules"]').click()
    expect(width).to_have_value('737')
    expect(height).to_have_value('1106')
