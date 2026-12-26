'use strict';

const $ = id => document.getElementById(id);
const modes = {Quick: '4 s · 100 MB', Standard: '8 s · 1 GB', Bufferbloat: '12 s · 2 GB'};
const num = (n, digits = 1) => Number.isFinite(n) ? n.toFixed(digits) : '—';
const ms = n => Number.isFinite(n) ? num(n) + ' ms' : '—';
const date = value => new Date(value).toLocaleString('en-GB', {
  day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit'
});
const icons = [
  'M12 3v15m-7-7 7 7 7-7M4 21h16',
  'M12 18V3M5 10l7-7 7 7M4 21h16',
  'M2 12h5l3-9 4 18 3-9h5'
];
const labels = ['Download', 'Upload', 'Idle ping'];
const pageSize = 10;
let rows = [], page = 0, active = '', currentId, timer;

function budget() {
  $('budget').textContent = modes[$('mode').value] + ' target per direction';
}

function overview() {
  const r = rows[0];
  $('measured').hidden = !r;
  $('empty').hidden = !!r || !!active;
  $('last').textContent = r ? 'Last test · ' + date(r.date) + ' · ' + r.mode : 'Measure the connection from your Umbrel.';
  if (!r) return;
  const readings = [num(r.download_mbps, 2), num(r.upload_mbps, 2), num(r.ping_ms)];
  const detail = [num(r.down_mb) + ' MB received', num(r.up_mb) + ' MB sent', 'Jitter ' + ms(r.jitter_ms)];
  $('metrics').innerHTML = readings.map((text, i) => `
    <article class="panel metric">
      <div class="label"><svg viewBox="0 0 24 24"><path d="${icons[i]}"/></svg>${labels[i]}</div>
      <div class="reading"><strong>${text}</strong><span>${i === 2 ? 'ms' : 'Mbps'}</span></div>
      <div class="detail">${detail[i]}</div>
    </article>`).join('');
  $('summary').innerHTML = `<span>Blip score &nbsp; ${r.blip_score ?? '—'}</span>
    <span>Packet loss &nbsp; ${r.packet_loss_pct == null ? '—' : num(r.packet_loss_pct) + '%'}</span>
    <span>Connection quality →</span>`;
  plot();
}

function plot() {
  const data = rows.slice(0, 20).reverse();
  $('period').textContent = 'Last ' + data.length + (data.length === 1 ? ' test' : ' tests') + ' · Mbps';
  if (data.length < 2) {
    $('plot').innerHTML = '<p>Run a second test to compare speeds.</p>';
    return;
  }
  const w = Math.max(220, $('plot').clientWidth), h = w > 580 ? 185 : 150;
  const max = Math.max(1, ...data.flatMap(r => [r.download_mbps, r.upload_mbps]));
  const step = Math.pow(10, Math.floor(Math.log10(max / 4)));
  const top = 4 * step * Math.ceil(max / (4 * step));
  const x = i => 45 + (w - 66) * i / (data.length - 1);
  const y = n => 9 + (h - 37) * (1 - n / top);
  let svg = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Download and upload in megabits per second, oldest first">`;
  for (let i = 0; i <= 4; i++) {
    const n = i * top / 4;
    svg += `<path d="M45 ${y(n)}H${w - 21}" stroke="#34384e" stroke-width="1" stroke-dasharray="4 5"/>
      <text x="0" y="${y(n) + 4}">${+n.toPrecision(3)}</text>`;
  }
  const acrossDays = new Date(data[0].date).toDateString() !== new Date(data.at(-1).date).toDateString();
  const interval = Math.max(1, Math.ceil(data.length / (w / (acrossDays ? 115 : 85))));
  data.forEach((r, i) => {
    if ((data.length - i - 1) % interval) return;
    const instant = new Date(r.date);
    const time = instant.toLocaleTimeString('en-GB', {hour:'2-digit', minute:'2-digit'});
    const day = instant.toLocaleDateString('en-GB', {day:'2-digit', month:'2-digit'});
    const align = i === data.length - 1 ? 'end' : 'middle';
    svg += `<text x="${x(i)}" y="${h - 2}" text-anchor="${align}">${acrossDays ? day + ' ' + time : time}</text>`;
  });
  for (const [key, color] of [['download_mbps','#70ceff'], ['upload_mbps','#60e7ba']]) {
    const coordinates = data.map((r, i) => x(i) + ' ' + y(r[key])).join(' L');
    svg += `<defs><linearGradient id="${key}" x2="0" y2="100%"><stop stop-color="${color}" stop-opacity=".2"/>
      <stop offset="1" stop-color="${color}" stop-opacity=".01"/></linearGradient></defs>
      <path d="M${coordinates} V${y(0)} H45Z" fill="url(#${key})"/>
      <path d="M${coordinates}" stroke="${color}" stroke-width="3"/>`;
    data.forEach((r, i) => {
      svg += `<circle cx="${x(i)}" cy="${y(r[key])}" r="4" fill="${color}" stroke="#1b1d30"><title>${date(r.date)} · ${num(r[key],2)} Mbps</title></circle>`;
    });
  }
  $('plot').innerHTML = svg + '</svg>';
}

function quality(id) {
  const r = id ? rows.find(v => v.id === +id) : rows[0];
  if (!r) {
    $('quality').innerHTML = '<div class="panel blank"><h2>No result to show</h2><a href="#overview" class="btn">Go to overview</a></div>';
    return;
  }
  currentId = r.id;
  const times = [r.ping_ms, r.down_latency_ms, r.up_latency_ms];
  const peak = Math.max(1, ...times.filter(Number.isFinite));
  const bars = times.map((value, i) => `
    <div class="${['idle','down','up'][i]}">
      <div class="split"><span>${['Idle', 'During download', 'During upload'][i]}</span><b>${ms(value)}</b></div>
      <svg aria-hidden="true"><rect width="100%" height="10" rx="5" fill="#32364a"/>
        <rect width="${Number.isFinite(value) ? 100*value/peak : 0}%" height="10" rx="5" fill="var(--accent)"/></svg>
    </div>`).join('');
  const ratings = Object.entries({web_streaming: 'Web & 4K streaming', calls: 'Video calls', gaming: 'Online gaming', remote_shell: 'Remote desktop'}).map(([key, title]) =>
    `<div class="rating"><span>${title}</span><span class="status ${r.ratings[key]}">${r.ratings[key] ?? '—'}</span></div>`).join('');
  const stats = [['Jitter',r.jitter_ms,'ms'],['Packet loss',r.packet_loss_pct,'%'],['Download p95',r.down_p95,'ms'],['Upload p95',r.up_p95,'ms']];
  const grade = r.blip_score;
  const rank = ['A+','A'].includes(grade) ? 'good' : ['B','C'].includes(grade) ? 'fair' : grade ? 'poor' : '';
  $('quality').innerHTML = `
    <div class="head"><div><h1>Connection quality</h1><p>${date(r.date)} · ${r.mode} · ${num(r.download_mbps)} ↓ &nbsp; ${num(r.upload_mbps)} ↑ Mbps</p></div>
      <a href="#history" class="btn">All results →</a></div>
    <div class="columns">
      <article class="panel card">
        <div class="score"><span class="grade ${rank}">${grade ?? '—'}</span><div><h2>Latency under load</h2>
          <p>${grade ? 'Blip scores the extra delay during transfers.' : 'Try Bufferbloat for a longer measurement.'}</p></div></div>
        <div class="bars">${bars}</div>
      </article>
      <article class="panel card"><h2>App readiness</h2><p>How this connection handles everyday tasks</p>${ratings}</article>
    </div>
    <div class="stats">${stats.map(([name, value, unit]) => `<div class="panel card"><p>${name}</p><div class="rate">${num(value)} <small>${unit}</small></div></div>`).join('')}</div>
    ${r.confident === false ? '<p class="hint">Limited sample. The test may have ended before the connection reached full speed.</p>' : ''}
    ${r.tail_spike ? '<p class="hint">Short latency spikes were higher than the typical delay.</p>' : ''}
    <div class="split pager"><span>p95 is the delay at or below which 95% of probes finished.</span><button id="delete">Delete result</button></div>`;
  $('delete').onclick = () => $('confirm').showModal();
}

function historyTable() {
  const total = Math.max(1, Math.ceil(rows.length / pageSize));
  page = Math.max(0, Math.min(page, total - 1));
  $('count').textContent = rows.length + (rows.length === 1 ? ' test' : ' tests') + ' saved on this Umbrel';
  const content = rows.slice(page * pageSize, (page + 1) * pageSize).map(r =>
    `<a class="row" href="#quality/${r.id}" aria-label="View ${date(r.date)}">
      <span>${date(r.date)}</span><span>${r.mode}</span><span class="down">${num(r.download_mbps, 2)}</span>
      <span class="up">${num(r.upload_mbps, 2)}</span><span>${ms(r.ping_ms)}</span><span>${r.blip_score ?? '—'}</span>
      <span class="table-link">→</span></a>`).join('');
  $('table').innerHTML = rows.length ? `
    <div class="row headings"><span>Date & time</span><span>Mode</span><span>↓ Mbps</span><span>↑ Mbps</span>
      <span>Ping</span><span>Score</span><span></span></div>${content}` :
    '<div class="blank"><h2>No tests yet</h2><a class="btn" href="#overview">Go to overview</a></div>';
  $('newer').disabled = page === 0;
  $('older').disabled = page + 1 >= total;
  $('page').textContent = 'Page ' + (page + 1) + ' of ' + total;
  $('page').parentElement.hidden = total === 1;
}

function render() {
  const [name, id] = location.hash.slice(1).split('/');
  const view = ['quality', 'history'].includes(name) ? name : 'overview';
  for (const link of document.querySelectorAll('nav a')) {
    const key = link.hash.slice(1);
    $(key).hidden = key !== view;
    if (key === view) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  if (view === 'overview') overview();
  if (view === 'quality') quality(id);
  if (view === 'history') historyTable();
}

async function request(path, post = false) {
  const response = await fetch('/api/' + path, post ? { method: 'POST', headers: { 'X-Blip': '1' } } : {});
  if (!response.ok && response.status !== 409) throw new Error('Request failed');
  if (!post) return response.json();
}

function notify(text) {
  $('notice').textContent = text;
  $('notice').hidden = !text;
}

async function refresh(reload = false) {
  clearTimeout(timer);
  try {
    const state = await request('status');
    if (reload || (active && !state.active)) {
      rows = await request('results');
      page = 0;
    }
    active = state.active;
    $('version').textContent = 'v' + state.version;
    $('mode').disabled = !!active;
    if (active) $('mode').value = active;
    budget();
    $('run').disabled = false;
    $('run').querySelector('span').textContent = active ? 'Stop test' : 'Start test';
    $('symbol').setAttribute('d', active ? 'M5 5h14v14H5Z' : 'M6 4v16l13-8Z');
    $('progress').hidden = !active;
    $('progress').textContent = active + ' test running on Umbrel · ' + state.elapsed + ' s';
    notify(state.message);
    if (reload || !active) render();
    if (active) timer = setTimeout(() => refresh(), 1200);
  } catch {
    $('run').disabled = true;
    notify('Connection interrupted. Reconnecting to your Umbrel…');
    timer = setTimeout(() => refresh(true), 5000);
  }
}

$('run').onclick = async () => {
  $('run').disabled = true;
  clearTimeout(timer);
  try {
    await request(active ? 'stop' : 'start/' + $('mode').value, true);
    await refresh(true);
  } catch {
    notify('Could not send this request. Reload the page and check your Umbrel login.');
    $('run').disabled = false;
  }
};
$('mode').onchange = budget;
$('help').onclick = () => $('about').showModal();
$('close').onclick = () => $('about').close();
$('keep').onclick = () => $('confirm').close();
$('remove').onclick = async () => {
  $('confirm').close();
  try {
    await request('delete/' + currentId, true);
    location.hash = 'history';
    await refresh(true);
  } catch { notify('Could not delete the result. Refresh the page to try again.'); }
};
$('newer').onclick = () => { page--; historyTable(); };
$('older').onclick = () => { page++; historyTable(); };
window.addEventListener('hashchange', () => { render(); window.scrollTo(0, 0); });
window.addEventListener('resize', () => { if (!$('overview').hidden && rows.length) plot(); });
document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(true); });
budget();
refresh(true);
