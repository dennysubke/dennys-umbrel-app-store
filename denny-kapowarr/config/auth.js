// Adapted from Kapowarr 1.3.2 (GPL-3.0). Each page gets a fresh authenticated
// response behind Umbrel. Only the optional password flow needs a tab session.
let pageLogin;
const tabSession = 'kapowarr.encryptedSession';

function usingApiKey(redirect = true) {
    if (typeof setupLocalStorage === 'function') setupLocalStorage();
    if (!pageLogin) pageLogin = authenticatePage(redirect);
    return pageLogin;
}

async function authenticatePage(redirect) {
    const token = await readTabSession();
    if (token) {
        const check = await fetch(`${url_base}/api/auth/check?api_key=${encodeURIComponent(token)}`,
            {method: 'POST', cache: 'no-store'});
        if (check.ok) return token;
        sessionStorage.removeItem(tabSession);
    }
    const info = await fetch(`${url_base}/api/public`, {cache: 'no-store'});
    if (!info.ok) throw new Error('Cannot read the Kapowarr authentication mode');
    if ((await info.json()).result.authentication_method === 0) {
        const response = await fetch(`${url_base}/api/auth`, {
            method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}',
            cache: 'no-store'
        });
        if (response.ok) return (await response.json()).result.api_key;
        if (response.status !== 401) throw new Error('Kapowarr login failed with HTTP ' + response.status);
    }
    if (!redirect) return null;
    location.replace(`${url_base}/login?redirect=${encodeURIComponent(location.pathname)}`);
    return new Promise(() => {}); // Stop page listeners during navigation.
}

// A non-exportable, origin-scoped key protects the optional session between
// page loads. IndexedDB contains only this CryptoKey, never API credentials.
async function sessionKey() {
    const db = await new Promise((resolve, reject) => {
        const open = indexedDB.open('kapowarr-browser', 1);
        open.onupgradeneeded = () => open.result.createObjectStore('keys');
        open.onsuccess = () => resolve(open.result);
        open.onerror = () => reject(open.error);
    });
    try {
        const candidate = await crypto.subtle.generateKey(
            {name: 'AES-GCM', length: 256}, false, ['encrypt', 'decrypt']);
        return await new Promise((resolve, reject) => {
            const tx = db.transaction('keys', 'readwrite');
            const store = tx.objectStore('keys');
            const read = store.get('tab');
            read.onsuccess = () => { if (!read.result) store.put(candidate, 'tab'); };
            tx.oncomplete = () => resolve(read.result || candidate);
            tx.onabort = () => reject(tx.error);
        });
    } finally {
        db.close();
    }
}

async function saveTabSession(token) {
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const data = new TextEncoder().encode(JSON.stringify({token, expires: Date.now() + 86400000}));
    const encrypted = await crypto.subtle.encrypt({name: 'AES-GCM', iv}, await sessionKey(), data);
    sessionStorage.setItem(tabSession, JSON.stringify([Array.from(iv), Array.from(new Uint8Array(encrypted))]));
}

async function readTabSession() {
    const stored = sessionStorage.getItem(tabSession);
    if (!stored) return null;
    try {
        const [iv, encrypted] = JSON.parse(stored);
        const data = await crypto.subtle.decrypt({name: 'AES-GCM', iv: new Uint8Array(iv)},
            await sessionKey(), new Uint8Array(encrypted));
        const {token, expires} = JSON.parse(new TextDecoder().decode(data));
        if (Date.now() < expires) return token;
    } catch {
        // Site data may have been cleared. Ask for the password again.
    }
    sessionStorage.removeItem(tabSession);
    return null;
}
