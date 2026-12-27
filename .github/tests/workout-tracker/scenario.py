"""Verify the generated admin login and persistent daily measurements."""
from datetime import date
import os
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    origin = 'https://' + urlsplit(page.url).netloc
    page.wait_for_url(origin + '/user/signin**')
    expect(page.locator('button#register')).to_have_count(0)
    page.locator('#username').fill('admin')
    page.locator('#password').fill(os.environ['WT_TEST_PASSWORD'])
    page.locator('button#signin').click()
    page.wait_for_url(origin + '/')
    assert page.request.get(origin + '/admin', max_redirects=0).status == 200
    if phase == 'install':
        r = page.request.post(origin + '/daily', max_redirects=0,
                              form={'date': date.today().isoformat(), 'steps': '8147'})
        assert r.status == 302, r.status
    page.goto(origin + '/daily')
    expect(page.locator('[data-steps="8147"]').first).to_be_attached()
