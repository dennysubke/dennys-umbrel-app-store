// Exercise the actual Umbrel proxy and keep the disposable progress key out of logs.
const assert = require('node:assert/strict')
const { once } = require('node:events')
const fs = require('node:fs')
const WebSocket = require('ws')

const [, , origin, phase, sessionFile] = process.argv
const board = '/api/leaderboard'
const timeout = setTimeout(() => { throw Error('Timed out waiting for Tiny Strike') }, 80000)

async function api(path, { status = 200, token, body } = {}) {
  const headers = { Origin: origin }
  if (token) headers.Authorization = 'Bearer ' + token
  if (body) headers['Content-Type'] = 'application/json'
  const response = await fetch(origin + path, {
    method: body ? 'POST' : 'GET', headers, body: JSON.stringify(body), redirect: 'error',
  })
  assert.equal(response.status, status, path)
  return response.json()
}

function receive(ws, type) {
  return new Promise((resolve, reject) => {
    function message(raw) {
      const data = JSON.parse(raw)
      if (data.type === 'error') reject(Error('Room rejected request for ' + type))
      if (data.type !== type) return
      ws.off('message', message)
      resolve(data)
    }
    ws.on('message', message)
  })
}

async function match(token) {
  const url = new URL('/ws', origin.replace(/^http/, 'ws'))
  const host = new WebSocket(url, { origin })
  const guest = new WebSocket(url, { origin })
  try {
    await Promise.all([once(host, 'open'), once(guest, 'open')])
    const created = receive(host, 'welcome')
    host.send(JSON.stringify({ type: 'hello', action: 'create', mode: 'humans',
      mapId: 'harbor', name: 'Raven', leaderboardToken: token }))
    const { room, ranked } = await created
    assert.match(room, /^[A-Z0-9]{6}$/)
    assert.equal(ranked, true)
    assert.ok((await api('/api/rooms')).rooms.some(r => r.code === room))
    const joined = receive(guest, 'welcome')
    guest.send(JSON.stringify({ type: 'hello', action: 'join', room, name: 'Sky' }))
    assert.equal((await joined).room, room)
    const started = [host, guest].map(ws => receive(ws, 'match_start'))
    host.send(JSON.stringify({ type: 'start_match' }))
    const [a, b] = await Promise.all(started)
    assert.equal(a.matchId, b.matchId)
    assert.equal(a.mapId, 'harbor')
    assert.equal(a.players.length, 2)
    assert.notEqual(a.players[0].team, a.players[1].team)
  } finally {
    host.terminate()
    guest.terminate()
  }
}

async function check() {
  assert.equal((await api('/health')).leaderboard, 'ready')
  assert.deepEqual((await api('/api/rooms')).rooms, [])
  const home = await (await fetch(origin + '/')).text()
  assert.match(home, /Tiny Strike/)
  assert.match(home, /vendor\/three\/three.module.min.js/)
  for (const path of ['/runtime-config.js', '/src/main.js', '/assets/models/soldier_ct.glb',
    '/vendor/three/three.module.min.js', '/vendor/three/addons/loaders/GLTFLoader.js']) {
    const res = await fetch(origin + path)
    assert.equal(res.status, 200, path)
    assert.ok((await res.arrayBuffer()).byteLength > 50)
  }
  if (phase === 'install') {
    const session = await api(board + '/session', {status: 201, body: {playerName: 'Raven'}})
    fs.writeFileSync(sessionFile, JSON.stringify(session), { mode: 0o600 })
    const result = await api(board + '/matches', {status: 201, token: session.token, body: {
      matchId: 'umbrel_demo_01', mode: 'bots', mapId: 'harbor', winner: 'ct', teamWon: true,
      scores: {ct: 8, t: 6}, kills: 12, deaths: 9, headshots: 3, durationSeconds: 900,
      roundsPlayed: 14, completedAt: new Date().toISOString(),
    }})
    assert.equal(result.accepted, true)
  }
  const {token, player} = JSON.parse(fs.readFileSync(sessionFile))
  const me = await api(board + '/me', {token})
  assert.equal(me.player.id, player.id)
  assert.equal(me.progression.lifetime.matches, 1)
  assert.equal((await api(board + '?category=bots')).entries[0].name, 'Raven')
  for (const path of ['/server.mjs', '/leaderboard.json', '/data/leaderboard.json']) {
    assert.equal((await fetch(origin + path)).status, 404, path)
  }
  const other = await fetch(origin + board, {headers: {Origin: 'https://guyzyskind.com'}})
  assert.equal(other.status, 403)
  await match(token)
  console.log('Checked client, career, rankings and a two-player match after ' + phase)
}

check().finally(() => clearTimeout(timeout))
