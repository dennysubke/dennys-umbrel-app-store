from pathlib import Path
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    step='cookbook'
    try:
        expect(page.get_by_text('All Recipes', exact=True).first).to_be_visible()
        step='recipe'
        page.goto('/recipe/Breakfast/Easy%20Pancakes')
        expect(page.get_by_text('Easy Pancakes',exact=True).last).to_be_visible()
        if phase=='install':
            step='shopping'
            with page.expect_response('**/api/shopping_list/add') as r:
                page.locator('button[onclick^="addToShoppingList"]:visible').first.click()
            assert r.value.ok
            page.goto('/shopping-list')
            expect(page.locator('body')).to_contain_text('flour',ignore_case=True)
            page.goto('/recipe/Breakfast/Easy%20Pancakes')
        step='editor'
        page.locator('a[href*="/edit/"]:visible').first.click()
        editor=page.locator('.cm-content').first
        editor.wait_for()
        marker='Serve with fresh apricots.'
        if phase=='install':
            step='autosave'
            editor.click()
            editor.press('Control+End')
            with page.expect_response(lambda r:r.request.method=='PUT' and '/api/recipes/' in r.url) as saved:
                page.keyboard.insert_text('\n\n'+marker)
            assert saved.value.ok
        step='readback'
        page.goto('/recipe/Breakfast/Easy%20Pancakes')
        expect(page.locator('body')).to_contain_text(marker)
    except Exception as exc:
        Path('diagnostics').mkdir(exist_ok=True)
        print(phase,step,type(exc).__name__)
        page.screenshot(path='diagnostics/panes.png',mask=[page.locator('input,textarea')])
        raise AssertionError('CookCLI failed at '+step) from None
