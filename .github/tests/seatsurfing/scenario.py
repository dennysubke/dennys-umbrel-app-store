import sys,traceback
from pathlib import Path
import re
from playwright.sync_api import expect

def book(p,password,phase):
    p.add_init_script("localStorage.setItem('mfaEncouragementDismissed','1')")
    p.goto('/ui/login/')
    p.get_by_placeholder('you@company.com').fill('admin@seatsurfing.local')
    form=p.locator('form[name=password-login]')
    form.locator('input[type=password]').fill(password)
    form.locator('button[type=submit]').click()
    p.wait_for_url(re.compile(r'/search/(?:[?].*)?$'))
    if phase!='install':return
    p.get_by_role('combobox').select_option(label='Sample Floor')
    desk=p.get_by_text('Desk 1',exact=True)
    expect(desk).to_be_visible(timeout=20000)
    desk.click()
    expect(p.get_by_role('dialog').get_by_text('Book a space')).to_be_visible()
    p.get_by_role('button',name='Confirm booking').click()
    expect(p.get_by_role('dialog').get_by_text('Your booking has been confirmed!')).to_be_visible(timeout=15000)
    p.get_by_role('button',name='My bookings').click()
    p.wait_for_url('**/bookings/')
    p.get_by_label('Calendar',exact=True).click()
    item=p.get_by_role('listitem').filter(has_text='Sample Floor').first
    expect(item.get_by_role('button',name='Cancel booking')).to_be_visible(timeout=15000)

def identity(rows):
    assert len(rows)==1 and rows[0]['space']['name']=='Desk 1'
    assert rows[0]['id']
    return rows[0]['id']

def verify(p,phase,fixture,version):
    try:
        password=sys.stdin.readline().strip()
        assert password
        book(p,password,phase)
        token=p.evaluate("localStorage.getItem('accessToken')")
        assert token
        response=p.request.get('/booking/',headers={'Authorization':'Bearer '+token})
        assert response.ok
        key=identity(response.json())
        marker=fixture/'booking-id'
        if phase=='install':marker.write_text(key)
        assert marker.read_text()==key
    except Exception:
        print('Seatsurfing lines:',[x.lineno for x in traceback.extract_tb(sys.exc_info()[2])])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,pre')],animations='disabled')
        raise AssertionError('Seatsurfing lifecycle failed') from None
