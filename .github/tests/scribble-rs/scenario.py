from pathlib import Path
from urllib.parse import urlsplit
from time import monotonic
from playwright.sync_api import expect


def verify(page,phase,fixture,version):
    p=page
    try:
        origin='https://'+urlsplit(p.url).netloc
        assert p.request.get('/health').status==200
        expect(p.locator('footer')).to_contain_text(version)
        p.locator('#lobby-list-placeholder-loading').wait_for(state='hidden')
        expect(p.locator('#clients_per_ip_limit')).to_have_value('8')
        peer=p.context.browser.new_context(locale='en-US',base_url=origin)
        peer.add_cookies(p.context.cookies(origin))
        q=peer.new_page()
        p.locator('button.create-button:not(#create-public)').click()
        for client,name in [(p,'Robin'),(q,'Jules')]:
            if client==q:
                assert p.url.startswith(origin+'/lobby/')
                q.goto(p.url)
            client.locator('#namechange-field-start-dialog').fill(name)
            client.locator('#namechange-button-start-dialog').click()
            expect(p.locator('#player-container')).to_contain_text(name)
            assert any(c['name']=='usersession' and c['secure'] and c['httpOnly'] for c in client.context.cookies(origin))
        p.locator('#message-input').fill('Pencils ready?')
        p.locator('#message-input').press('Enter')
        expect(q.locator('#message-container')).to_contain_text('Pencils ready?')
        p.locator('#force-start-button').click()
        limit=monotonic()+15
        choice='#word-button-container button'
        while not any(c.locator(choice).first.is_visible() for c in (p,q)):
            if monotonic()>limit:
                raise AssertionError('No drawer')
            p.wait_for_timeout(100)
        artist,reader=(p,q) if p.locator(choice).first.is_visible() else (q,p)
        button=artist.locator(choice).first
        word=button.inner_text().strip()
        assert word
        button.click()
        artist.locator('#toolbox').wait_for()
        board=artist.locator('#drawing-board').bounding_box()
        x,y,w,h=[board[k] for k in ('x','y','width','height')]
        artist.mouse.move(x+w*.3,y+h*.35)
        artist.mouse.down()
        artist.mouse.move(x+w*.7,y+h*.65,steps=16)
        artist.mouse.up()
        reader.wait_for_function("""() => {
            const ctx=document.querySelector('#drawing-board').getContext('2d');
            const pixels=ctx.getImageData(700,360,200,180).data;
            return pixels.some((channel,i)=>i%4===0 && channel<128);
        }""")
        reader.locator('#message-input').fill(word)
        reader.locator('#message-input').press('Enter')
        reader.locator('.correct-guess-message').first.wait_for()
        peer.close()
    except Exception as exc:
        print(phase,type(exc).__name__,exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,code,pre')])
        raise AssertionError('Lobby check failed') from None
