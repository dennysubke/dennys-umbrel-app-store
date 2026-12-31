from playwright.sync_api import expect
import secrets,re

def capture(p,mode,shot):
    p.set_default_timeout(25000)
    email=p.locator('input[autocomplete=email]')
    email.wait_for()
    shot('fresh')
    p.locator('input[autocomplete=name]').fill('Paper Studio')
    email.fill('studio@example.com')
    try:
        p.locator('input[autocomplete=new-password]').fill('Aa9!'+secrets.token_urlsafe(22))
        p.locator('form button[type=submit]').last.click()
    except Exception:
        raise RuntimeError('Registration failed') from None
    email.wait_for(state='hidden')
    p.wait_for_function('document.querySelectorAll("button").length>5')
    p.mouse.move(1,1)
    p.evaluate('Promise.all(Array.from(document.images).filter(i=>i.loading!=="lazy").map(i=>i.decode().catch(()=>null)))')
    shot('home')
    create=p.get_by_role('button',name=re.compile('^Create( a design| design)?$',re.I)).first
    if create.count():
        create.click()
        p.locator('[role=dialog]:visible, [role=menu]:visible').first.wait_for(timeout=5000) if p.locator('[role=dialog], [role=menu]').count() else p.get_by_text(re.compile('presentation',re.I)).first.wait_for()
        shot('new')
