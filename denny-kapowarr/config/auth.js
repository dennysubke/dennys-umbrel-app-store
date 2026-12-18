// Adapted from Kapowarr 1.3.2 (GPL-3.0). Initialize storage before the first
// request. Share one login so live updates connect before page listeners run.
let pendingLogin;
function usingApiKey(redirect = true) {
    if (typeof setupLocalStorage === 'function') setupLocalStorage();
    if (!localStorage.getItem('kapowarr')) localStorage.setItem('kapowarr', '{}');
    const data = JSON.parse(localStorage.getItem('kapowarr'));
    if (data.api_key && data.last_login >= Date.now() / 1000 - 86400) {
        return Promise.resolve(data.api_key);
    }
    if (!pendingLogin) {
        pendingLogin = fetch(`${url_base}/api/auth`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: '{}'
        }).then(async response => {
            if (response.status === 401) {
                if (!redirect) return null;
                location.replace(`${url_base}/login?redirect=${location.pathname}`);
                return new Promise(() => {}); // Await navigation without starting API calls.
            }
            if (!response.ok) throw new Error('Kapowarr login failed with HTTP ' + response.status);
            const {result} = await response.json();
            const current = JSON.parse(localStorage.getItem('kapowarr'));
            current.api_key = result.api_key;
            current.last_login = Date.now() / 1000;
            localStorage.setItem('kapowarr', JSON.stringify(current));
            return result.api_key;
        }).finally(() => { pendingLogin = null; });
    }
    return pendingLogin;
}
