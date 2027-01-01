import re
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    url=page.get_by_placeholder('https://www.youtube.com/watch?v=...')
    expect(url).to_be_visible()
    if phase=='restart':
        page.locator('summary').filter(has_text='Video Embedding').first.click()
        expect(page.get_by_text('Embed subtitles into the video',exact=False).first).to_be_visible()
        return
    url.fill('http://footage:8000/AlpineTrail.mp4')
    url.press('Enter')
    page.get_by_text('AlpineTrail',exact=True).first.wait_for(timeout=65000)
    name=page.get_by_role('textbox',name=re.compile('Video name')).first
    name.fill('Mountain Workshop')
    name.press('Enter')
    page.locator('[data-stale="true"]').first.wait_for(state='hidden')
    page.get_by_role('button',name=re.compile(r'Download$')).first.click()
    page.get_by_text(re.compile('File ready:.*Mountain Workshop')).first.wait_for(timeout=180000)
