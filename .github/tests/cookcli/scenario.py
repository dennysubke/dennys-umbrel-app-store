from playwright.sync_api import expect

def capture(p,mode,shot):
    p.set_default_timeout(12000)
    def snap(name):
        p.evaluate("Promise.all(Array.from(document.images).filter(i=>i.loading!=='lazy'||i.getBoundingClientRect().top<innerHeight).map(i=>i.decode().catch(()=>{})))")
        shot(name)
    snap('home')
    p.goto('/recipe/Breakfast/Easy%20Pancakes')
    snap('pancakes')
    b=p.locator('button[onclick^="addToShoppingList"]:visible').first
    if not b.count():
        p.goto('/recipe/Breakfast/Easy%20Pancakes.cook')
        snap('extension')
    with p.expect_response('**/api/shopping_list/add') as r:
        b.click()
    assert r.value.ok
    p.locator('a[href*="/edit/"]:visible').first.click()
    p.locator('.cm-content').first.wait_for()
    snap('edit')
    p.goto('/shopping-list')
    expect(p.locator('body')).to_contain_text('flour',ignore_case=True)
    snap('shopping')
