from playwright.sync_api import expect


def capture(p,mode,shot):
    p.locator('#lobby-list-placeholder-loading').wait_for(state='hidden')
    shot('home')
    p.locator('#clients_per_ip_limit').fill('6')
    p.locator('#custom_words').fill('rocket, moon, star, planet, sun, comet, telescope, astronaut, orbit, satellite, meteor, galaxy')
    p.locator('button.create-button:not(#create-public)').click()
    p.locator('#namechange-field-start-dialog').fill('Robin')
    p.locator('#namechange-button-start-dialog').click()
    expect(p.locator('#player-container')).to_contain_text('Robin')
    q=p.context.browser.new_page(locale='en-US')
    root=p.url.split('/')[2]
    q.route('**/*',lambda r:r.continue_() if r.request.url.startswith('http://'+root+'/') else r.abort())
    q.goto(p.url)
    q.locator('#namechange-field-start-dialog').fill('Jules')
    q.locator('#namechange-button-start-dialog').click()
    expect(p.locator('#player-container')).to_contain_text('Jules')
    p.locator('#message-input').fill('Ready for launch?')
    p.locator('#message-input').press('Enter')
    expect(q.locator('#message-container')).to_contain_text('Ready for launch?')
    shot('room')
    p.locator('#menu-button').click()
    p.locator('#lobby-settings-button').click()
    p.locator('#lobbysettings-dialog').wait_for()
    shot('options')
    q.close()
