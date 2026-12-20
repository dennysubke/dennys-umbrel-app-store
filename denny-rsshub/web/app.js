'use strict'
const $ = selector => document.querySelector(selector)
const main = $('main')
const glyphs = {
  compass:'<circle cx="12" cy="12" r="9.5"/><path d="m16 8-2.5 5.5L8 16l2.5-5.5Z"/>',
  plus:'<path d="M12 5v14M5 12h14"/>',
  rss:'<path d="M4 4c9 0 16 7 16 16M4 11a9 9 0 0 1 9 9"/><circle cx="5" cy="19" r="1"/>',
  book:'<path d="M12 6C9 4 6 4 2 5v14c4-1 7-1 10 1 3-2 6-2 10-1V5c-4-1-7-1-10 1v14"/>',
  search:'<circle cx="10.5" cy="10.5" r="7.5"/><path d="M16 16l5 5"/>',
  arrow:'<path d="M5 12h14m-6-6 6 6-6 6"/>',
  outside:'<path d="M6 18 18 6H7m11 0v11"/>',
  copy:'<rect x="8" y="8" width="13" height="13" rx="3"/><path d="M15 5V4a2 2 0 0 0-2-2H5a3 3 0 0 0-3 3v8a2 2 0 0 0 2 2h1"/>',
  bin:'<path d="M3 6h18M9 6V3h6v3m-10 0 1 14h12l1-14m-9 4v6m4-6v6"/>',
  eye:'<path d="M2 12c5-10 15-10 20 0-5 10-15 10-20 0Z"/><circle cx="12" cy="12" r="3"/>',
  lock:'<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
}
const icon = name => `<svg class="icon" aria-hidden="true" viewBox="0 0 24 24">${glyphs[name]}</svg>`
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c])
const brands = new Set('apple nasa hackernews github techcrunch wikipedia steam youtube arxiv letterboxd producthunt dribbble reddit'.split(' '))
function mark(id) {
  if (id === 'rsshub') return '<img src="/logo.svg" class="mark" alt="">'
  const name = brands.has(id) ? id : 'rss'
  return `<span class="mark ${name}"><svg aria-hidden="true" viewBox="0 0 24 24"><use href="/brands.svg#${name}"/></svg></span>`
}
for (const el of document.querySelectorAll('[data-icon]')) el.insertAdjacentHTML('afterbegin',icon(el.dataset.icon))
const featured = [
  '/hackernews/index','/nasa/apod','/github/issue/DIYgod/RSSHub/open',
  '/apple/design','/techcrunch/news','/wikipedia/current-events',
  '/producthunt/feed','/steam/news/958260/english','/rsshub/routes/en',
  '/youtube/charts','/letterboxd/matthew/watchlist',
]
const formats = {rss:'RSS',atom:'Atom',json:'JSON Feed'}
let routes = [], feeds = [], search = '', filter = '', notice, epoch = 0
async function api(action, body) {
  const options = {headers:{'X-RSSHub':'1'}}
  if (body) {
    options.method = 'POST'
    options.headers['Content-Type'] = 'application/json'
    options.body = JSON.stringify(body)
  }
  const response = await fetch('/manage/' + action, options)
  if (!response.ok) throw new Error((await response.text()).slice(0,200))
  return response.json()
}
function toast(message) {
  clearTimeout(notice)
  $('#toast').textContent = message
  notice = setTimeout(() => { $('#toast').textContent = '' }, 3000)
}
function explore() {
  const tags = { '':'All routes',programming:'Programming','new-media':'News','social-media':'Social',design:'Design',multimedia:'Multimedia',game:'Games' }
  const n = new Set(routes.map(r => r.id)).size
  main.innerHTML = `<section class="intro">
    <h1>Explore sources</h1>
    <p>Choose from ${routes.length.toLocaleString('en-US')} routes across ${n.toLocaleString('en-US')} sources.</p>
    <label class="search">${icon('search')}<input type="search" id="search" aria-label="Search sources" placeholder="Search by website, topic or route" value="${esc(search)}"><kbd>/</kbd></label>
    </section>
    <div id="filters">${Object.entries(tags).map(([id,name]) => `<button data-category="${id}">${name}</button>`).join('')}</div>
    <div id="grid"></div><button id="more">Show more</button>`
  let count = 24
  function results() {
    document.querySelectorAll('[data-category]').forEach(el => el.setAttribute('aria-pressed',el.dataset.category === filter))
    const words = search.toLowerCase().trim().split(/\s+/)
    const matches = routes.filter(r => (!filter || filter === r.category) && words.every(word => r.search.includes(word)))
    $('#grid').innerHTML = matches.slice(0,count).map(r =>
      `<a class="source" href="#new/${r.index}">${mark(r.id)}<span class="name"><b>${esc(r.source)}</b><span>${esc(r.name)}</span></span>${icon(r.config.length ? 'lock' : 'arrow')}</a>`
    ).join('') || '<p class="empty">No results. Try a different keyword or category.</p>'
    $('#more').hidden = matches.length <= count
  }
  $('#filters').onclick = e => {
    const button = e.target.closest('button')
    if (button) { filter = button.dataset.category; count = 24; results() }
  }
  $('#search').oninput = e => { search = e.target.value; count = 24; results() }
  $('#more').onclick = () => { count += 36; results() }
  results()
}
const inputRoute = () => {
  const path = $('#route').value.trim()
  const [base,query] = path.split(/\?(.*)/s)
  const params = new URLSearchParams(query)
  params.set('format',$('#format').value)
  if ($('#limit').value) params.set('limit',$('#limit').value)
  const word = $('#keyword').value.trim()
  if (word) {
    params.set('filter_title',word.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'))
    params.set('filter_case_sensitive','false')
  }
  return base + '?' + params
}
function builder(row, current) {
  main.innerHTML = `<div class="page-title"><h1>Create a feed</h1><a href="#explore">Browse sources ${icon('arrow')}</a></div>
    <div class="split">
      <form class="panel">
        <div class="source-head">${mark(row?.id)}<div class="name"><b>${esc(row?.source || 'Custom route')}</b><span>${esc(row?.name || 'Enter a path from the RSSHub docs')}</span></div></div>
        <label>Route<input required id="route" maxlength="3072" autocomplete="off" placeholder="/nasa/apod" value="${esc(row?.example)}"></label>
        ${row ? `<div class="hint"><a href="https://docs.rsshub.app/routes/${encodeURI(row.id)}" rel="noreferrer" target="_blank">Route guide ${icon('outside')}</a><span>${esc(row.pattern)}</span></div>` : ''}
        ${row?.config.length ? `<p class="warning">Check setup before use. This route lists ${esc(row.config.join(', '))}. Keep credentials out of the URL.</p>` : ''}
        <div class="pair">
          <label>Format<select id="format">${Object.entries(formats).map(([value,label])=>`<option value="${value}">${label}</option>`).join('')}</select></label>
          <label>Item limit<select id="limit"><option value="">Default</option>${[5,10,20,30,50,100].map(n=>`<option>${n}</option>`).join('')}</select></label>
        </div>
        <label>Title contains<input id="keyword" placeholder="Optional keyword" maxlength="120"></label>
        <div class="actions"><button id="preview">${icon('eye')}Preview</button><button type="button" class="primary" id="save" disabled>${icon('plus')}Save feed</button></div>
      </form>
      <section class="panel preview">
        <h2>${icon('rss')}Feed preview</h2>
        <div id="results" aria-live="polite"></div>
      </section>
    </div>`
  const form = $('form')
  let last = ''
  form.oninput = () => {
    last = ''
    $('#results').innerHTML = '<div class="placeholder">Select Preview to check the latest items.</div>'
    $('#save').disabled = true
  }
  form.oninput()
  form.onsubmit = async e => {
    e.preventDefault()
    const route = inputRoute()
    const results = $('#results')
    $('#preview').disabled = $('#save').disabled = true
    results.textContent = 'Fetching the latest items…'
    try {
      const feed = await api('preview',{route})
      if (epoch !== current || route !== inputRoute()) return
      results.innerHTML = feed.items.map(item => {
        const date = new Date(item.date)
        const stamp = Number.isFinite(+date) ? date.toLocaleDateString('en-US',{month:'short',day:'numeric'}) : ''
        let title = esc(item.title)
        if (/^https?:\/\//i.test(item.url)) title = `<a href="${esc(item.url)}" target="_blank" rel="noreferrer">${title}${icon('outside')}</a>`
        return `<div class="story"><time>${stamp}</time><div>${title}</div></div>`
      }).join('') || '<p>No matching items yet. Try another keyword.</p>'
      last = route
      $('#save').disabled = false
    } catch (err) {
      results.textContent = err.message
    } finally { if (epoch === current) $('#preview').disabled = false }
  }
  $('#save').onclick = async () => {
    if (!last || last !== inputRoute()) return
    const save = $('#save')
    save.disabled = true
    try {
      await api('save',{route:last})
      if (current === epoch) { location.hash = 'feeds'; toast('Feed saved. Copy its link to subscribe.') }
    } catch (err) { toast(err.message); save.disabled = false }
  }
}
function dialog(feed, url) {
  const modal = $('dialog')
  $('#modal-title').textContent = url ? 'Copy the subscription URL' : 'Revoke this link?'
  $('#modal-text').textContent = url ? 'Paste the full link into your feed reader.' : `Readers using this link will stop receiving “${feed.title}”.`
  $('#copy-value').value = url || ''
  $('#cancel').textContent = url ? 'Done' : 'Cancel'
  $('#copy-value').hidden = !url
  $('#confirm').hidden = Boolean(url)
  $('#cancel').onclick = () => modal.close()
  $('#confirm').onclick = async () => {
    modal.close()
    try { await api('revoke',{token:feed.token}); await render(); toast('Link revoked.') }
    catch (err) { toast(err.message) }
  }
  modal.showModal()
  if (url) $('#copy-value').select()
}
function library() {
  main.innerHTML = `<div class="page-title"><h1>My feeds</h1><a class="primary" href="#new">${icon('plus')}Create feed</a></div>
    <p>Copy a link into your reader. Anyone with the link can read that feed.</p>
    <div class="panel library">${feeds.map((feed,i) => {
      const url = new URL(feed.route,location.origin)
      url.searchParams.delete('format')
      const path = url.pathname + url.search
      return `<div class="entry">${mark(url.pathname.split('/')[1])}<div class="name"><b>${esc(feed.title)}</b><span>${esc(path)}</span></div>
        <span class="type ${feed.format}">${formats[feed.format]}</span>
        <button data-copy="${i}">${icon('copy')}Copy link</button>
        <button class="revoke" aria-label="Revoke link for ${esc(feed.title)}" title="Revoke link" data-revoke="${i}">${icon('bin')}</button></div>`
    }).join('') || '<div class="placeholder">No feeds yet. <a href="#explore">Find your first source</a></div>'}</div>`
  document.querySelectorAll('[data-copy]').forEach(button => button.onclick = async () => {
    const url = location.origin + '/feed/' + feeds[button.dataset.copy].token
    try { await navigator.clipboard.writeText(url); toast('Subscription link copied.') }
    catch { dialog(null,url) }
  })
  document.querySelectorAll('[data-revoke]').forEach(button => button.onclick = () => dialog(feeds[button.dataset.revoke]))
}
async function render() {
  const current = ++epoch
  const [,tab,index] = /^#(explore|new|feeds)(?:\/(\d+))?$/.exec(location.hash) || ['', 'explore']
  document.querySelectorAll('nav a').forEach(el => el.setAttribute('aria-current',el.id === tab ? 'page' : 'false'))
  main.innerHTML = '<p role="status">Loading RSSHub…</p>'
  window.scrollTo(0,0)
  try {
    if (tab === 'feeds') {
      feeds = await api('feeds')
      if (epoch === current) library()
      return
    }
    if (!routes.length) {
      const rows = await api('routes')
      if (epoch !== current) return
      for (const r of rows) {
        const rank = featured.indexOf(r.example)
        r.rank = rank === -1 ? 999 : rank
        r.search = [r.source,r.name,r.example,r.category,r.pattern].join(' ').toLowerCase()
      }
      routes = rows.sort((a,b) => a.rank-b.rank)
      routes.forEach((r,i) => { r.index = i })
    }
    if (tab === 'new') builder(routes[index],current)
    else explore()
  } catch (err) {
    main.innerHTML = `<p role="alert">${esc(err.message)}</p><button>Try again</button>`
    $('main button').onclick = render
  }
}
window.addEventListener('keydown',e => {
  if (e.key === '/' && $('#search') && document.activeElement !== $('#search')) {
    e.preventDefault()
    $('#search').focus()
  }
})
window.addEventListener('hashchange',render)
render()
