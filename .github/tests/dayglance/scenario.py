import json
from pathlib import Path


def verify(p,phase,fixture,version):
    try:
        cache=fixture/'inbox.json'
        title='Mend the red kite'
        p.get_by_role('button',name='Skip',exact=True).click()
        inbox=p.get_by_role('button',name='Inbox').first
        if phase=='install':
            inbox.click()
            p.get_by_title('New Inbox Task',exact=True).click()
            p.get_by_placeholder('Task title',exact=False).fill(title)
            p.get_by_role('button',name='Add to Inbox',exact=True).click()
            p.get_by_text(title,exact=True).first.wait_for()
            p.wait_for_function("() => localStorage.getItem('day-planner-unscheduled')?.includes('Mend the red kite')")
            data=p.evaluate("localStorage.getItem('day-planner-unscheduled')")
            assert [v['title'] for v in json.loads(data)]==[title]
            cache.write_text(data)
        else:
            # Carry only the synthetic planner record to the fresh browser, never cookies.
            p.evaluate("data=>localStorage.setItem('day-planner-unscheduled',data)",cache.read_text())
        p.reload(wait_until='domcontentloaded')
        inbox.click()
        p.get_by_text(title,exact=True).first.wait_for()
        assert p.request.get('/api/calendar-proxy/').status==404
        assert "connect-src 'self'" in p.request.get('/').headers['content-security-policy']
        print(phase,'verified browser-local inbox after reload and disabled remote proxy')
    except Exception as exc:
        print(phase,type(exc).__name__,'failed at',exc.__traceback__.tb_lineno)
        Path('diagnostics').mkdir(exist_ok=True)
        p.screenshot(path='diagnostics/panes.png',mask=[p.locator('input,textarea,[role=alert]')])
        raise AssertionError('dayGLANCE browser check failed') from None
