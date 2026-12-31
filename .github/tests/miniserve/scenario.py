from playwright.sync_api import expect
def capture(p,mode,shot):
    expect(p.locator('h1.title')).to_contain_text('Miniserve')
    shot('1')
    p.locator('#search input').fill('coast')
    p.locator('#search button').click()
    p.wait_for_url('**/*search=coast*')
    shot('2')
    p.goto('/Field%20notes/')
    p.locator('th.size a').click()
    p.wait_for_url('**/*sort*')
    shot('3')
