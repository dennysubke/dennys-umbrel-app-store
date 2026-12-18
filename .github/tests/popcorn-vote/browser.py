"""Exercise the real Umbrel gateway, browser setup, a tied vote and persistence."""
from pathlib import Path
import re
import secrets
import sys
from playwright.sync_api import expect, sync_playwright
from preview import prepare, capture

host, phase, folder = sys.argv[1:]
base = 'https://' + host
origin = base + ':13038'
pin_file = Path(folder, 'pin')
watched_file = Path(folder, 'watched')
movies = [["Ponyo",2008],["Porco Rosso",1992],["Spirited Away",2001],["Arrietty",2010],["My Neighbor Totoro",1988],["Howl's Moving Castle",2004]]
members = ['Anna', 'Leo', 'Mia', 'Finn']
expect.set_options(timeout=30000)


def visit(page, path):
    page.goto(path, wait_until='domcontentloaded')
    page.locator('html[data-interactive]').wait_for(state='attached')
    assert page.evaluate('window.isSecureContext')


def post(client, route, **data):
    response = client.post('/api/' + route, headers={'Origin': origin}, data=data)
    assert response.ok, (route, response.status)
    return response.json()


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(base_url=origin, locale='en-US', timezone_id='Europe/Berlin',
                              color_scheme='dark', viewport={'width': 1270, 'height': 605},
                              device_scale_factor=2)
    client = ctx.request
    for path in ('/', '/setup', '/api/tv'):
        response = client.get(path, max_redirects=0)
        assert response.status in (302, 303, 307, 308, 401, 403), (path, response.status)
    assert client.post(base + '/trpc/user.login', data={'password': sys.stdin.read()},
                       headers={'Origin': base}).ok
    assert client.get('/healthz').ok
    page = ctx.new_page()
    visit(page, '/')
    if phase == 'install':
        expect(page).to_have_url(origin + '/setup')
        pin = f'{secrets.randbelow(10000):04}'
        pin_file.write_text(pin)
        for i, member in enumerate(members):
            if i:
                page.locator('button.add').click()
            page.locator('.member-row input').nth(i).fill(member)
        page.locator('#setup-family-pin').fill(pin)
        page.locator('#setup-confirm-pin').fill(pin)
        # Manual entries exercise the entire voting path without a live API key.
        page.locator('#setup-tmdb-key').fill('offline-test-only')
        page.locator('form button.btn').click()
        expect(page).to_have_url(origin + '/')
        page.get_by_role('dialog').get_by_role('button', name=re.compile('Anna')).click()
        expect(page.locator('header .who')).to_contain_text('Anna')
        print('Setup completed over HTTPS with an optional OMDb key left blank')
    else:
        expect(page).to_have_url(origin + '/pin')
        assert client.get('/api/tv').status == 401
        assert client.get('/api/export/archive').status == 401
        page.locator('input[type=password]').fill(pin_file.read_text())
        expect(page).to_have_url(origin + '/')

    auth = next(c for c in ctx.cookies() if c['name'] == 'pv_auth')
    assert auth['httpOnly'] and auth['secure']
    assert client.post('/api/setup', headers={'Origin': origin}, data={}).status == 409

    if phase == 'install':
        ids = [post(client, 'movies', title=t, year=y)['movieId'] for t, y in movies]
        prepare()
        # Four films share the lead. The two remaining suggestions have one vote each.
        for person, choices in [('leo', [0, 1, 4]), ('mia', [2, 3, 5]), ('finn', [0, 2]), ('anna', [1])]:
            post(client, 'person', personId=person)
            for index in choices:
                post(client, 'stake', movieId=ids[index], delta=1)
        visit(page, '/')
        expect(page.locator('.tile')).to_have_count(len(movies))
        with page.expect_response('**/api/stake') as pending:
            page.get_by_role('button', name='Put a vote on ' + movies[3][0], exact=True).click()
        assert pending.value.ok
        board = client.get('/api/tv').json()['standings']
        assert sorted(row['tokens'] for row in board) == [1, 1, 2, 2, 2, 2]
        print('Voting from four profiles verified')
        visit(page, '/')
        page.mouse.move(1, 1)
        page.wait_for_timeout(800)
        capture(page, folder, 'list')
        visit(page, '/tv')
        expect(page.locator('.board')).to_be_visible()
        capture(page, folder, 'board')
        result = post(client, 'evaluate', absent=[])
        assert len(result['wheel']['candidates']) == 4
        winner = result['winner']
        assert winner['wonVia'] == 'wheel'
        expect(page.locator('.bigwheel svg')).to_be_visible()
        capture(page, folder, 'wheel')
        expect(page.locator('.rtitle')).to_have_text(winner['title'])
        print('TV view received the wheel and the winning movie')
        visit(page, '/tv')
        page.wait_for_timeout(800)
        capture(page, folder, 'winner')
        assert post(client, 'winner', action='watched')['movieId'] == winner['id']
        assert post(client, f"movies/{winner['id']}/rating", stars=4.5)['ok']
        watched_file.write_text(winner['title'])
    else:
        post(client, 'person', personId='anna')
        visit(page, '/archive')
        expect(page.locator('main')).to_contain_text(watched_file.read_text())
        print('Family PIN, movie archive and rating survived restart')
    archive = client.get('/api/export/archive')
    assert archive.ok and watched_file.read_text() in archive.text() and 'anna: 4,5' in archive.text()
    assert len(client.get('/api/tv').json()['standings']) == len(movies) - 1
    browser.close()
