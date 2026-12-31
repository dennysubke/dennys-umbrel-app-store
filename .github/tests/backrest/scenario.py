import secrets

def seed(call):
    cfg=call('GetConfig',{})
    cfg['instance']='observatory'
    call('SetConfig',cfg)
    call('AddRepo',{'repo':{'id':'Vault','uri':'/work/Vault','password':secrets.token_urlsafe(32)}})
    cfg=call('GetConfig',{})
    cfg['plans']=[dict(id=name,repo='Vault',paths=['/exchange'],schedule={'disabled':True}) for name in ['Studio']]
    call('SetConfig',cfg)

from pathlib import Path
from playwright.sync_api import expect

def check(page,phase,version):
    def call(method,data):
        r=page.request.post('/v1.Backrest/'+method,data=data,headers={'Connect-Protocol-Version':'1','Origin':page.evaluate('location.origin')},timeout=90000)
        assert r.ok,(method,r.status)
        return r.json()
    if phase=='install':
        page.get_by_test_id('settings-instance-id').wait_for()
        seed(call)
    page.goto('/#/plan/Studio',wait_until='domcontentloaded')
    page.reload(wait_until='domcontentloaded')
    button=page.get_by_test_id('plan-backup-now')
    button.wait_for()
    expect(page.locator('body')).to_contain_text(version)
    if phase=='install':
        button.click()
    page.get_by_role('tab',name='List View').click()
    row=page.locator('[data-op-type="Snapshot"][data-status="success"]').first
    expect(row).to_contain_text('Snapshot ID:',timeout=90000)
    row.get_by_text('Snapshot Browser').click()
    entries=page.get_by_test_id('snapshot-browser-entry')
    file=entries.filter(has_text='journal.txt').first
    folder=entries.filter(has_text='exchange').first
    file.or_(folder).first.wait_for()
    if not file.is_visible():
        folder.click()
    file.wait_for()
    if phase=='restart':
        file.get_by_role('button').click()
        page.get_by_test_id('snapshot-restore').click()
        dialog=page.get_by_role('dialog')
        box=dialog.locator('input').first
        box.fill('/exchange/Recovered')
        box.blur()
        dialog.get_by_role('button',name='Restore',exact=True).click()
        dialog.get_by_role('button',name='Confirm Restore?').click()
        page.locator('[data-op-type="Restore"][data-status="success"]').first.wait_for(timeout=90000)

def verify(page,phase,fixture,version):
    try:
        check(page,phase,version)
    except Exception:
        print('Backrest phase:',phase,'dialogs:',page.get_by_role('dialog').count(),'rows:',page.get_by_test_id('operation-row').count())
        if page.get_by_test_id('sidebar').is_visible():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,pre,code,[role=dialog],[role=alert]')],timeout=4000)
        raise
