import secrets
from pathlib import Path
from playwright.sync_api import expect

def button(box,name):
    box.get_by_role('button',name=name,exact=(name=='Charging point')).click()

def shot(page,name):
    page.mouse.move(1,1)
    page.evaluate('document.fonts.ready')
    Path('views').mkdir(exist_ok=True)
    page.screenshot(path='views/'+name+'.png',animations='disabled',mask=[page.locator('input[type=password]:visible')])

def setup(p):
    w=p.get_by_test_id('onboarding-modal')
    button(w,'Get started')
    secret=secrets.token_urlsafe(27)+'aA1!'
    try:
        for field in ('New password','Repeat password'):
            w.get_by_label(field).fill(secret)
        button(w,'Create password')
    except Exception:
        raise RuntimeError('Administrator setup failed') from None
    w.get_by_label('Title').fill('Sunflower House')
    button(w,'Continue')
    button(w,'No home battery')
    meter=p.get_by_test_id('meter-modal')
    button(w,'Add solar system')
    meter.get_by_label('Title').fill('PV South')
    meter.get_by_label('Manufacturer').select_option(label='Demo meter')
    meter.get_by_label('Power').fill('5000')
    button(meter,'Save')
    expect(w).to_contain_text('5.0 kW',timeout=20000)
    button(w,'Continue')
    button(w,'No grid meter')
    button(w,'Add grid meter')
    button(meter,'Use its settings.')
    expect(meter.get_by_label('Power')).to_have_value('5000')
    meter.get_by_label('Power').fill('-2000')
    button(meter,'Save')
    expect(w).to_contain_text('-2.0 kW',timeout=20000)
    button(w,'Continue')
    button(w,'Charging point')
    lp=p.get_by_test_id('loadpoint-modal')
    lp.get_by_label('Title').fill('Solar Carport')
    button(lp,'Add charger')
    c=p.get_by_test_id('charger-modal')
    c.get_by_label('Manufacturer').select_option(label='Demo charger')
    c.get_by_label('Charge status').select_option(value='C')
    c.get_by_label('Power').fill('3000')
    c.get_by_label('Power').blur()
    expect(c.get_by_role('button',name='Save')).to_be_visible()
    shot(p,'charger-setup')
    button(c,'Save')
    button(lp,'Continue')
    expect(w).to_contain_text('Solar Carport',timeout=20000)
    shot(p,'plan')
    button(w,'Continue')
    w.get_by_role('button',name='Restart').wait_for()

def verify(page,phase,fixture,version):
    page.set_viewport_size({'width':1740,'height':1000})
    try:
        if phase=='install':
            setup(page)
        else:
            lp=page.get_by_test_id('loadpoint')
            expect(lp).to_contain_text('Solar Carport',timeout=60000)
            viz=page.get_by_test_id('visualization')
            viz.click()
            for k,v in [('production','5.0 kW'),('charging','3.0 kW'),('gridexport','2.0 kW')]:
                expect(page.get_by_test_id('energyflow-entry-'+k)).to_contain_text(v,timeout=60000)
            shot(page,'energy')
    except Exception:
        print(phase,'charge points:',page.get_by_test_id('loadpoint').count(),'active modal:',page.locator('.modal.show').count())
        if page.get_by_test_id('onboarding-modal').count() or page.get_by_test_id('loadpoint').count():
            Path('diagnostics').mkdir(exist_ok=True)
            page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea,pre,code,[role=alert]')],timeout=4000)
        raise
