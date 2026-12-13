'use strict';
const nickname = document.querySelector('#nickname');
const join = document.querySelector('#join');
const status = document.querySelector('#status');
let destination = null;
try { nickname.value = localStorage.getItem('hypersomnia-local-nickname') || ''; } catch (_) {}
document.querySelector('#native-address').textContent = `${location.hostname}:8412`;

async function updateServer() {
  try {
    const response = await fetch('/server_list_json', {cache: 'no-store', signal: AbortSignal.timeout(6000)});
    if (!response.ok) throw new Error('Server list unavailable');
    const servers = await response.json();
    const server = Array.isArray(servers) && servers.find(s => s.browser_connect_string && s.server_version.startsWith('4.5.0'));
    if (!server) throw new Error('Server is starting');
    const address = String(server.browser_connect_string);
    if (!/^[A-Za-z0-9._:\[\]-]{1,160}$/.test(address)) throw new Error('Invalid game address');
    destination = '/game/' + address;
    document.querySelector('#server-name').textContent = server.name;
    document.querySelector('#map').textContent = server.arena || 'Arena ready';
    document.querySelector('#players').textContent = `${server.num_online_humans || 0} players · ${server.slots} places`;
    status.textContent = 'Your server is ready';
    status.classList.add('ready');
    join.disabled = false;
  } catch (_) {
    destination = null;
    join.disabled = true;
    status.classList.remove('ready');
    status.textContent = 'Your server is starting. This page will reconnect automatically.';
  }
}
document.querySelector('#join-form').addEventListener('submit', event => {
  event.preventDefault();
  const name = nickname.value.trim();
  if (!name || !destination) return;
  try { localStorage.setItem('hypersomnia-local-nickname', name); } catch (_) {}
  // The fragment never reaches the server and is read by the local game bootstrap.
  location.assign(destination + '#nickname=' + encodeURIComponent(name));
});
updateServer();
setInterval(updateServer, 8000);
