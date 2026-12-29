import secrets
from playwright.sync_api import expect


def verify(page, phase, fixture, version):
    page.goto('/account/login')
    assert page.evaluate("window.__RUNTIME_CONFIG__.API_URL === location.origin + '/api'")
    expect(page.locator('input[type=password]').first).to_be_visible()
    key = fixture / 'workspace'
    first = phase == 'install'
    if first:
        key.write_text(secrets.token_hex(10) + 'Az7!')
        key.chmod(0o600)
    result = page.evaluate("""async ({password, first, id}) => {
        const auth = { email:'alex@example.org', password };
        let token;
        async function api(path, data) {
            const headers = {'Content-Type':'application/json'};
            if (token) headers.Authorization = 'Bearer ' + token;
            const res = await fetch('/api/' + path, {headers,
                method:data ? 'POST':'GET',body:data ? JSON.stringify(data):undefined});
            if (!res.ok) throw new Error(path + ' status ' + res.status);
            return res.json();
        }
        if (first) {
            const account = await api('auth/signup', {...auth, firstName:'Alex', lastName:'Morgan', companyName:'Northwind Works', phone:'+12025550142', employeesCount:8, language:'EN', timeZone:'UTC', demo:false});
            if (!account.success) throw new Error('registration failed');
        }
        token = (await api('auth/signin', auth)).accessToken;
        if (!token) throw new Error('authentication failed');
        if (first) id = (await api('locations', {name:'Assembly Hall'})).id;
        const location = await api('locations/' + id);
        return [location.id, location.name === 'Assembly Hall'];
    }""", dict(password=key.read_text(), first=first, id=None if first else int((fixture / 'location').read_text())))
    assert result[1] and int(result[0]) > 0
    if first:
        (fixture / 'location').write_text(str(int(result[0])))
