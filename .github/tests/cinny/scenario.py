import traceback
from pathlib import Path
from playwright.sync_api import expect

def verify(p,phase,fixture,version):
    try:
        p.goto('/login/localhost:18449', wait_until='domcontentloaded')
        expect(p.get_by_text('v'+version,exact=True).first).to_be_visible()
        p.locator('input[name=usernameInput]').fill('rowan')
        p.locator('input[name=passwordInput]').fill((fixture/'account').read_text().strip())
        p.get_by_role('button',name='Login',exact=True).click()
        p.locator('input[name=passwordInput]').wait_for(state='detached')
        message='The first batch of cinnamon rolls is ready.'
        if phase=='install':
            p.get_by_role('button',name='Create Room',exact=True).click()
            p.locator('[name=nameInput]').fill('Midnight bakery')
            p.locator('[name=topicTextAria]').fill('Bread schedules, recipe ideas and emergency croissant logistics')
            p.get_by_role('button',name='Create',exact=True).click()
            box=p.locator('[contenteditable=true]')
            box.click()
            p.keyboard.insert_text(message)
            with p.expect_response(lambda r:r.request.method=='PUT' and '/send/m.room.message/' in r.url) as sent:
                box.press('Enter')
            assert sent.value.ok
        else:
            p.get_by_text('Midnight bakery',exact=True).click()
        expect(p.get_by_text(message,exact=True).first).to_be_visible()
        print(phase,'signed in and read Matrix room history')
    except Exception as exc:
        print(type(exc).__name__,[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith('scenario.py')])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,pre,code,canvas,[role=alert]')])
        raise AssertionError('Matrix room verification failed') from None
