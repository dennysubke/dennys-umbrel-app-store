import sys
from playwright.sync_api import expect

def login(page,secret):
    page.locator('#input_username').fill('studio')
    page.locator('#input_password').fill(secret)
    page.locator('#input_go').click()
    page.locator('#pma_navigation').wait_for(timeout=20000)
    print('Database login confirmed')

def verify(page,phase,fixture,version):
    assert version=='26.10.0.1'
    secret=sys.stdin.readline().strip()
    assert len(secret)>=32
    login(page,secret)
    if phase=='install':
        page.goto('/index.php?route=/database/sql&db=studio')
        page.locator('#sqlqueryform .CodeMirror:visible').first.click()
        page.keyboard.press('Control+a')
        page.keyboard.insert_text("CREATE TABLE studio.roasts (batch INT PRIMARY KEY, coffee VARCHAR(42)); INSERT INTO studio.roasts VALUES (103,'Highland Honey');")
        with page.expect_response(lambda r:r.request.method=='POST' and 'import' in r.url) as reply:
            page.locator('#button_submit_query').click()
        assert reply.value.ok
    page.goto('/index.php?route=/sql&db=studio&table=roasts')
    expect(page.locator('#page_content').get_by_text('Highland Honey',exact=True).first).to_be_visible(timeout=20000)
    print('Stored batch verified',phase)
