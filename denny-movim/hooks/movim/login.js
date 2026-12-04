// Umbrel apps share a hostname. Other apps may have set cookies before Movim.
Login.getCookie = function () {
    const match = document.cookie.match(/(?:^|;\s*)MOVIM_SESSION_ID=([A-Za-z0-9]{32})(?:;|$)/);
    return match ? match[1] : null;
};

// The XMPP worker confirms authentication asynchronously. Follow Movim's own
// redirect when the HTTP frontend sees the same session, including room invites.
Login.finish = async function () {
    if (Login.finishing) return;
    Login.finishing = true;
    const url = new URL(window.location.href);
    try {
        for (let attempt = 0; attempt < 20; attempt++) {
            url.searchParams.set('_session', Date.now().toString());
            const response = await fetch(url, {cache: 'no-store', credentials: 'same-origin'}).catch(() => null);
            if (response?.ok && response.redirected) {
                window.location.replace(response.url);
                return;
            }
            await new Promise(resolve => setTimeout(resolve, 250));
        }
    } finally {
        Login.finishing = false;
    }
    window.location.reload();
};
