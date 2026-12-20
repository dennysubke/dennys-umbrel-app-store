// Keep browser signalling on the HTTPS origin used to open this meeting.
// The upstream PUBLIC_URL still supplies the fallback for native clients.
if (typeof window !== 'undefined' && window.location && window.location.protocol === 'https:') {
    config.websocket = 'wss://' + window.location.host + '/xmpp-websocket';
    config.bosh = window.location.origin + '/http-bind';
}
