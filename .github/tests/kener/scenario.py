import secrets
from playwright.sync_api import expect

def capture(p,mode,shot):
    p.set_default_timeout(20000)
    p.goto('/account/signin')
    p.locator('#name').fill('Sol Chen')
    p.locator('#email').fill('sol@example.org')
    p.locator('#password').fill('W!6b'+secrets.token_hex(14))
    p.locator('button[type=submit]').click()
    p.wait_for_url('**/manage/app/site-configurations')
    name=p.locator('#siteName')
    expect(name).to_have_value('Kener.ing')
    name.fill('Observatory')
    p.get_by_role('button',name='Save',exact=True).first.click()
    p.get_by_text('Site information saved successfully',exact=True).first.wait_for()
    p.reload()
    expect(name).to_have_value('Observatory')
    shot('site')
    for key,path,text in [('inventory','/manage/app/monitors','Status server'),('editor','/manage/app/monitors/new','New Monitor'),('home','/','Status server'),('pages','/manage/app/pages','Home')]:
        p.goto(path)
        try: p.get_by_text(text,exact=True).first.wait_for(timeout=9000)
        except Exception: print('Inspect',key)
        p.evaluate('Promise.all(Array.from(document.images).filter(i=>i.complete).map(i=>i.decode().catch(()=>null)))')
        shot(key)
