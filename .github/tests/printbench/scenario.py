import sys
import traceback
from pathlib import Path
from playwright.sync_api import expect


def hydrated(p,field):
    p.wait_for_function("sel => {const e=document.querySelector(sel); return e && Object.keys(e).some(k=>k.startsWith('__reactProps$'))}",arg=field)
    return p.locator(field)


def verify(p,phase,fixture,version):
    password=sys.stdin.readline().strip()
    assert len(password)>=10
    try:
        health=p.request.get('/api/health')
        assert health.ok and health.json()['database']=='up'
        assert p.request.get('/_protected/managed/test',max_redirects=0).status==404
        p.wait_for_url('**/setup' if phase=='install' else '**/login')
        if phase=='install':
            hydrated(p,'input[name=name]').fill('Studio')
        hydrated(p,'input[name=email]').fill('studio@example.org')
        hydrated(p,'input[name=password]').fill(password)
        submit=p.locator('form button[type=submit]')
        expect(submit).to_be_enabled()
        submit.click()
        expect(p.locator('input[name=password]')).to_be_hidden(timeout=35000)
        p.wait_for_url('**/')
        assert any(c['name'].startswith('__Host-printbench-') and c['secure'] and c['httpOnly'] for c in p.context.cookies())
        print(phase,'owner session active')
        p.goto('/collections',wait_until='domcontentloaded')
        add=p.get_by_role('button',name='New collection',exact=True)
        expect(add).to_be_visible(timeout=20000)
        name='Cable clips'
        if phase=='install':
            p.wait_for_function("() => Array.from(document.querySelectorAll('button')).some(b=>b.textContent.trim()==='New collection' && Object.keys(b).some(k=>k.startsWith('__reactProps$')))")
            add.click()
            p.get_by_placeholder('Name of the collection',exact=True).fill(name)
            p.get_by_role('button',name='Create',exact=True).click()
        link=p.get_by_role('link',name=name,exact=True)
        expect(link).to_be_visible(timeout=25000)
        path=link.get_attribute('href')
        assert path.startswith('/collections/') and len(path)>13
        f=fixture/'collection-path'
        if phase=='install':
            f.write_text(path)
        assert f.read_text()==path
        link.click()
        p.wait_for_url('**'+path)
        expect(p.get_by_text(name,exact=True).first).to_be_visible(timeout=15000)
        print(phase,'collection verified')
    except Exception as exc:
        print(type(exc).__name__,[f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename.endswith('scenario.py')])
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,code,[role=alert],pre,canvas,form p')])
        raise AssertionError('PrintBench workflow failed') from None
