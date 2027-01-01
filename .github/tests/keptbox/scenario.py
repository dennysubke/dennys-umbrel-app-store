from playwright.sync_api import expect
import re,secrets

def onboard(page,pwd):
    page.get_by_text('Which database should KeptBox use?').wait_for()
    page.get_by_role('button',name='Continue',exact=True).click()
    page.get_by_label('Username').fill('robin')
    page.get_by_label('Email').fill('robin@example.invalid')
    page.get_by_label('Password',exact=True).fill(pwd)
    page.get_by_role('checkbox',name=re.compile('Tell me when a new version')).uncheck()
    page.get_by_role('button',name='Create account').click()
    page.get_by_role('heading',name='Find the people in your photos?').wait_for()
    page.get_by_role('button',name='Continue',exact=True).click()
    page.get_by_role('heading',name='Files from elsewhere?').wait_for()
    page.get_by_role('button',name='Later',exact=True).click()
    page.get_by_text('Drop files here to get started').wait_for()

def upload(page,files):
    page.locator('input[type=file][multiple]:not([accept])').set_input_files(files)
    panel=page.get_by_role('region',name='Uploads')
    expect(panel).to_contain_text(re.compile('complete'),timeout=30000)
    panel.get_by_role('button',name='Close').click()
    page.get_by_text('Coast notes.txt',exact=True).first.wait_for()

import sys

def verify(page,phase,fixture,version):
    pwd=sys.stdin.readline().strip()
    assert len(pwd)>=36
    payload=b'North coast, low tide at noon.'
    if phase=='install':
        onboard(page,pwd)
        upload(page,[dict(name='Coast notes.txt',mimeType='text/plain',buffer=payload)])
    else:
        page.get_by_label('Username or email').fill('robin')
        page.get_by_label('Password',exact=True).fill(pwd)
        page.get_by_role('button',name='Sign in',exact=True).click()
    page.get_by_role('row').filter(has=page.get_by_text('Coast notes.txt',exact=True)).click(button='right')
    with page.expect_download() as result:
        page.get_by_role('menuitem',name='Download').click()
    assert result.value.suggested_filename=='Coast notes.txt'
    assert result.value.path().read_bytes()==payload
