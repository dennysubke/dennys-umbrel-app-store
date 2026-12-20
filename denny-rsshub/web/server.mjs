// A small companion to the unmodified RSSHub engine. Umbrel authenticates
// everything except /feed/*, where only an exact saved token is accepted.
import {createServer} from 'node:http'
import {DatabaseSync} from 'node:sqlite'
import {randomBytes} from 'node:crypto'
import {readFileSync} from 'node:fs'

process.umask(0o077)
const engine = process.env.RSSHUB_ORIGIN || 'http://engine:1200'
const database = new DatabaseSync(process.env.FEED_DB || '/data/feeds.sqlite')
database.exec('CREATE TABLE IF NOT EXISTS feeds (token TEXT PRIMARY KEY, title TEXT NOT NULL, route TEXT UNIQUE NOT NULL, format TEXT NOT NULL)')
const byToken = database.prepare('SELECT * FROM feeds WHERE token=?')
const byRoute = database.prepare('SELECT * FROM feeds WHERE route=?')
const list = database.prepare('SELECT * FROM feeds ORDER BY rowid DESC')
const insert = database.prepare('INSERT INTO feeds VALUES (?,?,?,?)')
const revoke = database.prepare('DELETE FROM feeds WHERE token=?')
const files = new Map()
for (const [file, type] of Object.entries({
  'index.html': 'text/html', 'app.css': 'text/css', 'app.js': 'text/javascript',
  'logo.svg': 'image/svg+xml', 'brands.svg': 'image/svg+xml',
})) files.set('/' + file, [type, readFileSync(new URL(file, import.meta.url))])
files.set('/', files.get('/index.html'))

const types = {rss:'application/rss+xml', atom:'application/atom+xml', json:'application/feed+json'}
const fail = (status, message) => { throw Object.assign(new Error(message), {status}) }
const unavailable = 'Could not load this feed. Check the route and any required credentials, or try again later.'
const signal = () => AbortSignal.timeout(60000)
async function read(stream, max) {
  let size = 0
  const chunks = []
  for await (const chunk of stream) {
    size += chunk.length
    if (size > max) fail(413, 'Response too large. Try a smaller item limit.')
    chunks.push(chunk)
  }
  return Buffer.concat(chunks).toString('utf8')
}

let catalog
async function getCatalog() {
  if (!catalog) {
    const response = await fetch(engine + '/api/namespace', {signal: signal(), redirect:'error'})
    if (!response.ok) fail(503, 'RSSHub is starting up. Please try again.')
    const sources = await response.json()
    const rows = []
    for (const [id, source] of Object.entries(sources)) {
      for (const [pattern, route] of Object.entries(source.routes)) {
        const config = route.features?.requireConfig
        const example = id === 'hackernews' ? '/hackernews/index' : route.example
        if (!example?.startsWith('/')) continue
        rows.push({id, source:source.name || id, name:route.name, example,
          pattern:'/' + id + pattern, category:route.categories?.[0] || 'other',
          config:Array.isArray(config) ? config.map(c => c.name).filter(Boolean) : []})
      }
    }
    catalog = {rows, prefixes:new Set(Object.keys(sources).map(id => id.split('/')[0]))}
  }
  return catalog
}

async function parseRoute(input) {
  if (typeof input !== 'string' || input.length > 3072 ||
      !/^\/[a-zA-Z0-9._-]/.test(input) || /[\\#\x00-\x1f]/.test(input))
    fail(400, 'Enter a route starting with /, such as /nasa/apod.')
  const url = new URL(input, engine)
  const id = url.pathname.split('/')[1]
  if (url.origin !== engine || !(await getCatalog()).prefixes.has(id) || ['api','feed','manage'].includes(id))
    fail(400, 'Choose a supported source from Explore.')
  const format = url.searchParams.get('format') || 'rss'
  if (!Object.hasOwn(types, format)) fail(400, 'Choose RSS, Atom or JSON Feed.')
  for (const key of ['key','code','debug','access_token','token','cookie','password']) {
    if (url.searchParams.has(key)) fail(400, 'Do not put credentials in the route.')
  }
  url.searchParams.set('format',format)
  url.pathname = url.pathname.replace(/\/+$/, '')
  return {route:url.pathname + url.search, format}
}

async function requestFeed({route, format}, etag) {
  // RSSHub checks its validator before compression. Compare the original
  // value internally, then advertise a weak validator after rewriting self links.
  const headers = {'Accept-Encoding':'identity'}
  if (etag) headers['If-None-Match'] = etag.replace(/W\/(?=")/g,'')
  const response = await fetch(engine + route, {
    redirect:'error', signal:signal(), headers,
  })
  if (response.status === 304) return {status:304, etag:response.headers.get('etag')}
  if (!response.ok) {
    await response.body?.cancel()
    fail(response.status === 404 ? 404 : 502, unavailable)
  }
  const body = await read(response.body, 32 * 1024 * 1024)
  if (format === 'json') {
    const data = JSON.parse(body)
    if (!Array.isArray(data.items)) fail(502, unavailable)
    return {data, etag:response.headers.get('etag')}
  }
  if (!(format === 'rss' ? /<rss\b/ : /<feed\b/).test(body.slice(0,512))) fail(502, unavailable)
  return {body, etag:response.headers.get('etag')}
}

async function manage(input, action) {
  const parsed = await parseRoute(input.route)
  if (action === 'save' && byRoute.get(parsed.route)) return byRoute.get(parsed.route)
  const preview = new URL(parsed.route, engine)
  preview.searchParams.set('format','json')
  const {data} = await requestFeed({route:preview.pathname + preview.search, format:'json'})
  const title = String(data.title || parsed.route).slice(0,200)
  if (action === 'preview') {
    return {title, items:data.items.slice(0,20).map(item => ({
      title:String(item.title || item.url || 'Untitled').slice(0,350),
      url:item.url, date:item.date_published || item.date_modified,
    }))}
  }
  // Check again after awaiting the engine in case two tabs saved together.
  if (!byRoute.get(parsed.route)) insert.run(randomBytes(24).toString('base64url'), title, parsed.route, parsed.format)
  return byRoute.get(parsed.route)
}

async function handle(req, res) {
  const path = req.url
  const send = (status, type, value) => {
    res.writeHead(status, {'Content-Type':type + '; charset=utf-8'})
    res.end(value)
  }
  const json = data => send(200,'application/json',JSON.stringify(data))
  const get = req.method === 'GET' || req.method === 'HEAD'
  if (get && files.has(path)) return send(200, ...files.get(path))
  if (get && path === '/healthz') {
    const check = await fetch(engine + '/healthz', {signal:AbortSignal.timeout(4500)})
    return send(check.ok ? 200 : 503,'text/plain',await check.text())
  }
  // Use the raw request target. A reader cannot override the route, format or
  // filter by appending parameters. Never pass reader headers or cookies upstream.
  let saved
  if (path.startsWith('/feed/')) {
    if (!get || !/^\/feed\/[\w-]{32}$/.test(path) || !(saved = byToken.get(path.slice(6))))
      fail(404, 'Feed not found.')
  } else if (path.startsWith('/manage/')) {
    if (req.headers['x-rsshub'] !== '1' || (req.headers['sec-fetch-site'] && req.headers['sec-fetch-site'] !== 'same-origin'))
      fail(403, 'Use the RSSHub interface.')
    if (get && path === '/manage/routes') return json((await getCatalog()).rows)
    if (get && path === '/manage/feeds') return json(list.all())
    if (req.method === 'POST' && req.headers['content-type'] === 'application/json') {
      let input
      try { input = JSON.parse(await read(req, 8192)) } catch { fail(400, 'Invalid request.') }
      if (path === '/manage/revoke' && typeof input?.token === 'string') {
        revoke.run(input.token)
        return json({ok:true})
      }
      if (path === '/manage/preview' || path === '/manage/save') return json(await manage(input || {}, path.slice(8)))
    }
    fail(404, 'Not found.')
  }
  if (!get) fail(405,'Method not allowed.')
  // Ordinary RSSHub route paths are also available behind Umbrel login.
  const feed = saved || await parseRoute(path)
  const result = await requestFeed(feed, req.headers['if-none-match'])
  if (result.etag) res.setHeader('ETag', result.etag.startsWith('W/') ? result.etag : 'W/' + result.etag)
  if (result.status === 304) return res.writeHead(304).end()
  res.setHeader('Content-Security-Policy', "sandbox; default-src 'none'")
  const host = req.headers.host
  if (!/^[\w.:\[\]-]+$/.test(host)) fail(400,'Invalid host.')
  const scheme = req.headers['x-forwarded-proto'] === 'http' ? 'http' : 'https'
  const self = scheme + '://' + host + path
  if (feed.format === 'json') return send(200,types.json,JSON.stringify({...result.data,feed_url:self}))
  const href = self.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;')
  const xml = result.body.replace(/<(?:atom:)?link\b(?=[^>]*\brel="self")([^>]*?)href="[^"]*"/, (match) =>
    match.replace(/href="[^"]*"/, () => 'href="' + href + '"'))
  send(200,types[feed.format],xml)
}

createServer(async (req,res) => {
  res.setHeader('Cache-Control','private, no-store')
  res.setHeader('X-Content-Type-Options','nosniff')
  res.setHeader('Referrer-Policy','no-referrer')
  res.setHeader('Content-Security-Policy',"default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'; object-src 'none'")
  try { await handle(req,res) }
  catch (error) {
    if (res.headersSent) return res.destroy()
    const status = error.status || 502
    res.writeHead(status, {'Content-Type':'text/plain; charset=utf-8'})
    res.end(error.status ? error.message : unavailable)
  }
}).listen(Number(process.env.PORT || 8080),'0.0.0.0')
