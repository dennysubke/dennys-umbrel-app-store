import re

def sign_in(p,password):
    p.goto('/#/login')
    p.get_by_placeholder('Username/Email',exact=True).fill('owner@example.org')
    p.locator('input[type=password]').fill(password)
    p.locator('button[type=submit]').click()
    p.get_by_text('All certificates',exact=True).first.wait_for(timeout=30000)

def templates(p):
    p.goto('/#/workflows/new')
    card=p.get_by_text('Monitoring template',exact=True).first
    card.wait_for()
    return card

def create(p,card):
    with p.expect_response(lambda r:r.request.method=='POST' and '/api/collections/workflow/records' in r.url) as reply:
        card.click()
    assert reply.value.ok
    p.wait_for_url(re.compile(r'#/workflows/[a-zA-Z0-9]+/design'))
    return p.url.split('/')[-2]

def capture(p,mode,shot):
    import os
    sign_in(p,os.environ['CERTIMATE_ADMIN_PASSWORD'])
    def snap(name):
        p.locator('.ant-spin-spinning:visible').first.wait_for(state='hidden')
        p.wait_for_function('Array.from(document.images).every(i=>i.complete)')
        p.evaluate('Promise.all(document.getAnimations().filter(a=>a.effect.getTiming().iterations===1).map(a=>a.finished.catch(()=>{})))')
        shot(name)
    card=templates(p)
    snap('templates')
    key=create(p,card)
    p.get_by_text('Untitled workflow',exact=True).first.wait_for()
    p.wait_for_load_state('networkidle')
    snap('design')
    p.goto('/#/workflows')
    p.get_by_text('Untitled workflow',exact=True).first.wait_for()
    snap('list')
    p.goto('/#/')
    p.get_by_text('All workflows',exact=True).first.wait_for()
    p.wait_for_load_state('networkidle')
    snap('overview')
