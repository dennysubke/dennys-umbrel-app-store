import os,re
from playwright.sync_api import expect

def connect(page,origin,password):
    scheme='bolt+s://' if origin.startswith('https') else 'bolt://'
    host=origin.split('://')[1]
    page.goto(origin+'/browser/?connectURL='+scheme.replace('+','%2B')+host,wait_until='domcontentloaded')
    modal=page.get_by_test_id('connection-modal')
    expect(modal).to_be_visible(timeout=30000)
    expect(modal).to_contain_text(scheme)
    modal.locator('input[name=hostname]').fill(host)
    modal.locator('input[name=username]').fill('neo4j')
    modal.locator('input[type=password]').fill(password)
    page.get_by_test_id('connection-form-submit').click(timeout=5000)
    expect(modal).not_to_be_visible(timeout=19000)
    tip=page.get_by_role('button',name='Got it',exact=True)
    try:tip.click(timeout=5500)
    except Exception:
        if tip.is_visible():raise
    expect(page.locator('body')).to_contain_text(re.compile(r'Database:\s*neo4j',re.I),timeout=28000)
    dismiss=page.get_by_text('Dismiss',exact=True).first
    try:dismiss.click(timeout=5500)
    except Exception:
        if dismiss.is_visible():raise
    expect(page.get_by_text('Work in tabs',exact=True)).not_to_be_visible()
    print('Selected database confirmed')

def query(page,statement):
    ed=page.get_by_test_id('main-editor').first
    ed.click(timeout=10000);page.keyboard.press('Control+a');page.keyboard.insert_text(statement)
    page.get_by_test_id('run-button').first.click(timeout=8000)
    return page.get_by_test_id('frame').first

def verify(page,phase,fixture,version):
    import sys
    origin=page.evaluate('location.origin')
    assert version=='2026.11.0' and origin.startswith('https://') and origin.endswith('.local:6963')
    page.route_web_socket('**/*',lambda ws:ws.connect_to_server() if ws.url.startswith('wss://'+origin.split('://')[1]+'/') else ws.close())
    password=sys.stdin.readline().strip()
    assert len(password)>=32
    connect(page,origin,password)
    if phase=='install':
        frame=query(page,"CREATE (:Port {name:'Brine Bay'})-[:FERRY]->(:Port {name:'Coral Key'}) RETURN 1 AS created")
        expect(frame).to_contain_text('Started streaming',timeout=20000)
    frame=query(page,'MATCH (a:Port)-[:FERRY]->(b:Port) RETURN a.name AS origin, b.name AS destination')
    expect(frame).to_contain_text('Coral Key',timeout=20000)
    expect(frame).to_contain_text('Brine Bay')
    print('Route confirmed',phase)
