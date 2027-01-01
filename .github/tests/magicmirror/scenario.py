from playwright.sync_api import expect


def verify(page,phase,fixture,version):
    origin=page.evaluate('location.origin')
    expect(page.locator('.clock-hour-digital')).to_be_visible(timeout=45000)
    api=page.context.request
    assert api.get(origin+'/version').text().strip()==version
    assert api.get(origin+'/config/config.js').status==404
    modules=api.get(origin+'/config').json()['modules']
    assert modules[0]['module']=='clock'
    expect(page.locator('.compliments')).to_be_visible()
    if phase=='install':
        assert len(modules)==2
    else:
        assert modules[-1]['config']['text']=='Lantern workshop'
        expect(page.locator('.helloworld')).to_contain_text('Lantern workshop')
