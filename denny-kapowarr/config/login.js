// Adapted from Kapowarr 1.3.2 (GPL-3.0). Only used for optional app passwords.
const url_base = document.querySelector('#url_base').dataset.value;
const form = document.querySelector('#login-form');
const message = document.querySelector('#error-message');
const username = document.querySelector('#username-input');
const password = document.querySelector('#password-input');

function returnToApp() {
    const target = new URLSearchParams(location.search).get('redirect');
    if (target && !target.startsWith('//') && /^\/[A-Za-z0-9_/-]*$/.test(target)) {
        location.replace(location.origin + target);
    } else {
        location.replace(url_base + '/');
    }
}

async function showLogin() {
    if (await usingApiKey(false)) return returnToApp();
    const response = await fetch(url_base + '/api/public');
    const needsUsername = (await response.json()).result.authentication_method === 2;
    if (!needsUsername) username.remove();
    form.classList.remove('hidden');
    (needsUsername ? username : password).focus();
}

form.onsubmit = async event => {
    event.preventDefault();
    message.classList.add('hidden');
    try {
        const response = await fetch(url_base + '/api/auth', {
            method: 'POST', cache: 'no-store', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username: username.value, password: password.value})
        });
        if (!response.ok) throw new Error();
        const {result} = await response.json();
        await saveTabSession(result.api_key);
        returnToApp();
    } catch {
        message.textContent = 'Check your login details and allow site storage over HTTPS.';
        message.classList.remove('hidden');
    } finally {
        password.value = '';
    }
};

if (JSON.parse(localStorage.getItem('kapowarr') || '{}').theme === 'dark')
    document.documentElement.classList.add('dark-mode');
showLogin();
