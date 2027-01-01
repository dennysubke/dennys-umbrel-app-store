import sys


def verify(page, phase, fixture, version):
    password=sys.stdin.readline().strip()
    assert password and version=='2.22.5'
    page.goto('/en/login',wait_until='domcontentloaded')
    page.fill('[name=_username]','admin')
    page.fill('[name=_password]',password)
    page.locator('form:has([name=_password]) button[type=submit]').click()
    page.wait_for_function("!location.pathname.endsWith('/login')")
    page.goto('/en/tools/reel_calc',wait_until='load')
    for key,value in [('dia_inner','60'),('dia_outer','165'),('tape_thick','0.6'),('part_distance','4')]:
        page.fill('#reel_'+key,value)
        page.locator('#reel_'+key).press('Tab')
    page.locator('button[data-action*="updateReelCalc"]').click()
    page.wait_for_function("document.querySelector('#result_amount').textContent.trim()==='7731'")
    if phase=='install':
        page.goto('/en/category/new')
        page.locator('input[name$="[name]"]:visible').first.fill('Film capacitors')
        with page.expect_response(lambda r:r.request.method=='POST' and '/category/' in r.url) as saved:
            page.locator('button[name$="[save]"]:visible').first.click()
        assert saved.value.status in (200,302,303)
