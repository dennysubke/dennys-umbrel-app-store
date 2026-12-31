from pathlib import Path
import sys
import re, time
from playwright.sync_api import expect


def setup(p,password):
    p.get_by_placeholder('Admin user name').fill('editor')
    p.get_by_placeholder('Password',exact=True).fill(password)
    p.get_by_role('button',name='Create Admin Account').click()
    p.wait_for_url('**/#/app/category/all')
    print('admin created')


def subscribe(p):
    main=p.get_by_role('main')
    p.get_by_role('banner').get_by_role('button',name='Subscribe').click()
    main.get_by_placeholder('https://www.mysite.com/rss').fill('http://192.0.2.9:8080/news.xml')
    main.get_by_role('button',name='Next').click()
    main.get_by_role('button',name='Subscribe',exact=True).click()
    p.get_by_role('navigation').get_by_text(re.compile('Field Notes')).first.click()
    expect(main.get_by_role('article')).to_have_count(8,timeout=35000)
    print('eight articles')


def read(p):
    main=p.get_by_role('main')
    main.get_by_text('Midnight sun on the Lofoten coast',exact=True).first.click()
    main.get_by_text(re.compile('An hour of orange light')).first.wait_for()
    for _ in range(25):
        response=p.request.get('/rest/category/entries?id=all&readType=unread')
        if response.ok and len(response.json()['entries'])==7:break
        time.sleep(.6)
    else:raise AssertionError('read count did not change')
    print('reading recorded')


def verify(p,phase,fixture,version):
    password=sys.stdin.readline().strip()
    assert len(password)>=32
    try:
        if phase=='install':
            setup(p,password)
            subscribe(p)
            read(p)
        else:
            p.goto('/#/login')
            p.get_by_placeholder('User Name or E-mail').fill('editor')
            p.get_by_placeholder('Password',exact=True).fill(password)
            p.get_by_role('button',name='Log in',exact=True).click()
            p.wait_for_url('**/#/app/category/all')
            p.get_by_role('navigation').get_by_text(re.compile('Field Notes')).first.click()
            main=p.get_by_role('main')
            expect(main.get_by_role('article')).to_have_count(7,timeout=30000)
            expect(main.get_by_text('Midnight sun on the Lofoten coast',exact=True)).to_have_count(0)
            main.get_by_text('A tiny observatory opens its doors',exact=True).first.click()
            main.get_by_text(re.compile('A brass telescope')).first.wait_for()
            print('verified fresh login, subscription and persisted read state')
    except Exception as exc:
        print(phase,type(exc).__name__,'failed at',exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,[role=alert]')])
        raise AssertionError('CommaFeed browser check failed') from None
