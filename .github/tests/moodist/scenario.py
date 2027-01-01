from playwright.sync_api import expect


def verify(page,phase,fixture,version):
    assert version=='3.1.1' and phase in ('install','restart')
    page.locator('astro-island:not([ssr]) [aria-label="Waves sound"]').wait_for()
    if phase=='restart':
        page.locator('[aria-label="Menu"]').click()
        page.locator('[aria-label="Your Presets"]').click()
        expect(page.get_by_placeholder('Untitled')).to_have_value('Bonfire by the sea')
        assert page.evaluate("JSON.parse(localStorage.getItem('moodist-presets')).state.presets.length") == 1
        return
    for label in ('Waves','Campfire'):
        page.locator('[aria-label="'+label+' sound"]').press('Enter')
        page.locator('[aria-label="Oscillate '+label+' volume"]').wait_for()
    page.locator('[aria-label="Oscillate Waves volume"]').click()
    expect(page.locator('[aria-label="Oscillate Waves volume"]')).to_have_attribute('aria-pressed','true')
    page.get_by_text('Pause',exact=True).wait_for()
    for sound in ('waves','campfire'):
        response=page.request.get('/sounds/nature/'+sound+'.mp3',max_redirects=0,headers={'Range':'bytes=0-2047'})
        assert response.status==206 and len(response.body())==2048 and response.headers['content-type'].startswith('audio/')
    save=page.locator('[aria-label="Save current mix"]')
    save.click()
    field=page.get_by_placeholder('Name this mix')
    field.fill('Bonfire by the sea')
    page.get_by_role('button',name='Save',exact=True).click()
    field.wait_for(state='hidden')
    page.wait_for_function("localStorage.getItem('moodist-presets')?.includes('Bonfire by the sea')")
    save.click()
    page.locator('input[placeholder="Untitled"][value="Bonfire by the sea"]').wait_for()
    page.keyboard.press('Escape')
    field.wait_for(state='hidden')
    page.locator('[aria-label="Menu"]').click()
    page.locator('[aria-label="Countdown Timer"]').click()
    page.locator('#countdown-minutes').fill('25')
    expect(page.locator('#countdown-minutes')).to_have_value('25')
    page.get_by_role('button',name='Start',exact=True).click()
    page.get_by_text('Counting down',exact=True).wait_for()
