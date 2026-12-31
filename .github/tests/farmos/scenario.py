import os,re
from playwright.sync_api import expect

def login(p,password):
    p.goto('/user/login?destination=/assets')
    p.locator('input[name=name]').fill('manager')
    p.locator('input[name=pass]').fill(password)
    p.locator('form:has(input[name=pass]) [type=submit]').first.click()
    p.wait_for_url(re.compile('/assets(?:[?].*)?$'))

def capture(p,mode,shot):
    login(p,os.environ['FARM_PASSWORD'])
    link=p.get_by_role('link',name='Orchard tractor',exact=True).first
    expect(link).to_be_visible(timeout=20000)
    shot('fleet')
    link.click()
    p.wait_for_url(re.compile(r'/asset/[0-9]+(?:[?].*)?$'))
    shot('record')
    p.goto('/asset/add/equipment')
    p.locator('input[name="name[0][value]"]').fill('Cider mill')
    shot('entry')
    p.goto('/log/add/maintenance')
    if p.locator('input[name="name[0][value]"]').is_visible():p.locator('input[name="name[0][value]"]').fill('Replace tractor oil filter')
    shot('service')
