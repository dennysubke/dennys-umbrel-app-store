def verify(page, phase, fixture, version):
    page.locator('[data-test-id="job-link"]').filter(has_text='Scheduler check').first.click()
    run = page.locator('[data-test-id="run-button"]')
    run.wait_for()
    assert run.get_attribute('title') == 'Run Scheduler check'
    if phase == 'install':
        run.click()
    page.locator('code').filter(has_text='Scheduler ready').first.wait_for(state='attached')
