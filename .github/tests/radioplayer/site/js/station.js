// Configuration and station metadata for the Umbrel package, 2026-12-18.
const [station, address, mode] = window.stationSettings.map(encoded =>
    new TextDecoder().decode(Uint8Array.from(atob(encoded), c => c.charCodeAt(0))).trim()
);
const language = navigator.language.split('-')[0];
const localize = (en, de, pt) => language === 'de' ? de : language === 'pt' ? pt : en;
document.documentElement.lang = localize('en', 'de', 'pt-BR');
const invalid = localize('Set a direct HTTPS stream URL in Umbrel.',
    'Trage in Umbrel einen direkten HTTPS-Stream ein.',
    'Defina a URL HTTPS da transmissão no Umbrel.');
const failed = localize('Stream unavailable. Press play to retry.',
    'Stream nicht erreichbar. Zum erneuten Verbinden auf Play drücken.',
    'Transmissão indisponível. Pressione play para tentar de novo.');
const unknown = localize('Unknown', 'Unbekannt', 'Desconhecido');
const stationUrl = (() => {
    try {
        const url = new URL(address);
        if (url.protocol === 'https:' && !url.username && !url.password) return url;
    } catch { /* Show the configuration hint without contacting any station. */ }
    return null;
})();
const demo = stationUrl?.href === 'https://stream.zeno.fm/yn65fsaurfhvv';
const online = Boolean(stationUrl) && (mode === 'public' || (mode === 'auto' && demo));
const stationName = station || stationUrl?.hostname || 'RadioPlayer';
const errorLine = document.querySelector('#streamStatus');
document.querySelector('#currentSong').textContent = stationName;
document.querySelector('#currentArtist').textContent = stationUrl?.hostname || '';
document.querySelector('.live-badge').lastChild.textContent = localize(' LIVE', ' LIVE', ' AO VIVO');
document.querySelector('.section-title').textContent = localize('Recently played', 'Zuletzt gespielt', 'Tocadas recentemente');
document.querySelector('#source').textContent = localize('Source code', 'Quellcode', 'Código-fonte');
document.querySelector('#installPwaBtn').lastChild.textContent = localize(' Install app', ' App installieren', ' Instalar app');
for (const [selector, title] of [
    ['.play-btn', localize('Play or pause', 'Wiedergabe oder Pause', 'Tocar ou pausar')],
    ['.lyrics', localize('Lyrics', 'Songtext', 'Letra da música')],
    ['.clip-toggle', localize('Music video', 'Musikvideo', 'Clipe da música')],
    ['.modal-close', localize('Close', 'Schließen', 'Fechar')],
    ['.volume-toggle', localize('Volume', 'Lautstärke', 'Volume')],
    ['#volume', localize('Volume', 'Lautstärke', 'Volume')]
]) {
    const control = document.querySelector(selector);
    control.title = title;
    control.setAttribute('aria-label', title);
}
if (!stationUrl) {
    errorLine.textContent = invalid;
    document.querySelector('.play-btn').disabled = true;
}

// The station's own feed continues to work if the general tracker is down.
// Keep four previous tracks only in this tab, without recording audio.
function startStation() {
    if (!online) return;
    const zeno = stationUrl.origin === 'https://stream.zeno.fm' &&
        /^\/[a-z0-9_-]+$/i.test(stationUrl.pathname);
    if (mode === 'auto' && zeno && typeof EventSource !== 'undefined') {
        const feed = new EventSource('https://api.zeno.fm/mounts/metadata/subscribe' + stationUrl.pathname);
        let last = '';
        const history = [];
        feed.onmessage = event => {
            let item;
            try { item = JSON.parse(event.data); } catch { return; }
            const title = item.streamTitle?.trim();
            if (!title || title === last) return;
            if (last) {
                const [artist, ...rest] = last.split(' - ');
                history.unshift({artist: rest.length ? artist : '', song: rest.length ? rest.join(' - ') : last});
                history.length = Math.min(history.length, 4);
            }
            last = title;
            getStreamingData({songtitle: title, history});
        };
        // Demo mode never needs to share the stream URL with a tracker.
        return;
    }
    if (mode !== 'public') return;
    getStreamingData();
    setInterval(() => getStreamingData(), 10000);
}
