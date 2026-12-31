import re,secrets,subprocess
from playwright.sync_api import expect

def first(p,code,pw):
    p.locator('#user_boot_code').fill(code)
    p.locator('#user_email').fill('editor@example.org')
    p.locator('#user_password').fill(pw)
    p.get_by_role('button',name='Create Admin Account').click()
    p.wait_for_url(re.compile(r'/admin(?:[/?#]|$)'),timeout=45000)

def capture(p,mode,shot):
    p.locator('#user_boot_code').wait_for()
    assert any(c['name']=='_PasswordPusher_session' and c['secure'] for c in p.context.cookies())
    code=subprocess.check_output(['docker','exec','lab','cat','/opt/PasswordPusher/storage/first_run_boot_code.txt']).decode().strip()
    assert re.fullmatch('[a-f0-9]{32}',code)
    first(p,code,'Pe!8'+secrets.token_hex(18))
    p.goto('/p/new?tab=text')
    p.locator('textarea#push_payload').wait_for()
    p.get_by_role('button',name='Push It!').first.wait_for()
    shot('1')
    p.goto('/p/new?tab=files')
    p.locator('#push_files').set_input_files({'name':'Workshop agenda.txt','mimeType':'text/plain','buffer':b'Welcome to the workshop.'})
    p.get_by_text('Workshop agenda.txt',exact=False).first.wait_for()
    shot('2')
    p.goto('/p/new?tab=url')
    p.locator('input#push_payload').fill('https://example.org/workshop')
    shot('3')
