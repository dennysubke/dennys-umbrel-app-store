"""Create a private recipe and verify it after a full app restart."""
import os
import re
from urllib.parse import urlsplit
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    url = urlsplit(page.url)
    assert url.scheme == 'https'
    base = 'https://' + url.netloc
    name = 'Lemon herb rice'
    password = os.environ['COOKBOOK_TEST_PASSWORD']
    saved = fixture / 'recipe-id'
    if phase == 'install':
        page.goto(base + '/setup')
        for field, value in [('username', 'chef'), ('email', 'chef@example.org'),
                             ('password', password), ('passwordConfirm', password)]:
            page.locator(f'input[name="{field}"]').fill(value)
        page.locator('input[name="seedRecipes"]').uncheck(force=True)
        page.locator('button[type="submit"]').click()
        page.wait_for_url('**/user/*/recipes')
        uid = page.evaluate("""async name => {
          const form = new FormData();
          form.append('recipe', JSON.stringify({name, ingredients:'200 g rice',
            directions:'Cook the rice with lemon zest.', servings:'2', is_public:false}));
          const r = await fetch('/api/recipe', {method:'POST', body:form});
          if (!r.ok) throw Error(`Recipe creation failed: ${r.status}`);
          return (await r.json()).uid;
        }""", name)
        assert re.fullmatch(r'[a-f0-9-]{36}', uid)
        saved.write_text(uid)
    else:
        page.goto(base + '/login')
        page.locator('input[name="identifier"]').fill('chef')
        page.locator('input[name="password"]').fill(password)
        page.locator('button[type="submit"]').click()
        page.wait_for_url(lambda url: '/login' not in url)
    page.goto(base + '/recipe/' + saved.read_text() + '/view')
    expect(page.locator('body')).to_contain_text(name)
    expect(page.locator('body')).to_contain_text('lemon zest')
