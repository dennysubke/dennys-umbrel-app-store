import os,re
from playwright.sync_api import expect

def book(p, password, shot):
    p.add_init_script("localStorage.setItem('mfaEncouragementDismissed','1')")
    p.goto('/ui/login/')
    p.get_by_placeholder('you@company.com').fill('admin@seatsurfing.local')
    form=p.locator('form[name=password-login]')
    form.locator('input[type=password]').fill(password)
    form.locator('button[type=submit]').click()
    p.wait_for_url(re.compile(r'/search/(?:[?].*)?$'))
    p.get_by_role('combobox').select_option(label='Sample Floor')
    desk=p.get_by_text('Desk 1',exact=True)
    expect(desk).to_be_visible(timeout=20000)
    p.evaluate('Promise.all(Array.from(document.images,i=>i.decode().catch(()=>null)))')
    shot('floor')
    desk.click()
    expect(p.get_by_role('dialog').get_by_text('Book a space')).to_be_visible()
    shot('reserve')
    p.get_by_role('button',name='Confirm booking').click()
    expect(p.get_by_role('dialog').get_by_text('Your booking has been confirmed!')).to_be_visible(timeout=15000)
    p.get_by_role('button',name='My bookings').click()
    p.wait_for_url('**/bookings/')
    p.get_by_label('Calendar',exact=True).click()
    item=p.get_by_role('listitem').filter(has_text='Sample Floor').first
    expect(item.get_by_role('button',name='Cancel booking')).to_be_visible(timeout=15000)
    shot('agenda')

def capture(p,mode,shot):
    book(p,os.environ['INIT_ORG_PASS'],shot)
