import assert from 'node:assert/strict'
import {once} from 'node:events'

const origin = process.env.OPENFAMILY_ORIGIN
const password = process.env.TEST_PASSWORD
const phase = process.argv[2]
const owner = {name: 'Alice', email: 'alice@example.org', password, timezone: 'Europe/Berlin'}
const member = {name: 'Sam', email: 'sam@example.org', password}
const item = {name: 'Pears', category: 'Fruit', quantity: 3}
assert.ok(origin && password)

async function api(path, {body, token, status = 200} = {}) {
  const response = await fetch(origin + '/api/' + path, {
    method: body ? 'POST' : 'GET',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? {Authorization: 'Bearer ' + token} : {}),
    },
    body: body && JSON.stringify(body),
    signal: AbortSignal.timeout(15000),
    redirect: 'error',
  })
  assert.equal(response.status, status, path + ' returned HTTP ' + response.status)
  if (status !== 200) return
  const result = await response.json()
  assert.equal(result.success, true, path)
  return result.data
}

const config = await api('auth/config')
assert.equal(config.passwordSignup, phase === 'setup')
await api('shopping', {status: 401})

if (phase === 'setup') {
  const page = await fetch(origin, {redirect: 'error', signal: AbortSignal.timeout(15000)})
  assert.equal(page.status, 200)
  assert.match(await page.text(), /OpenFamily/i)
  const {user, token} = await api('auth/register', {body: owner})
  assert.equal(user.is_owner, true)
  assert.ok(token)
  await api('shopping', {token, body: item})
  console.log('Created a household and a shopping item through the Umbrel HTTPS proxy')
} else if (phase === 'invite') {
  await api('auth/register', {body: member, status: 403})
  const {token} = await api('auth/login', {body: owner})
  const invite = await api('invites', {token, body: {role: 'parent'}})
  const link = new URL(invite.invite_url)
  assert.equal(link.origin, origin)
  assert.equal(link.pathname, '/join')
  assert.ok(link.searchParams.get('invite') === invite.token)
  const invited = await api('auth/register', {body: {...member, inviteToken: invite.token}})
  assert.equal(invited.user.is_owner, false)
  const list = await api('shopping', {token: invited.token})
  assert.ok(list.some(i => i.name === item.name && Number(i.quantity) === 3))
  const socket = new WebSocket(origin.replace('https:', 'wss:') + '/ws')
  const signal = AbortSignal.timeout(20000)
  try {
    await once(socket, 'open', {signal})
    const read = async () => JSON.parse((await once(socket, 'message', {signal}))[0].data)
    const authenticated = read()
    socket.send(JSON.stringify({type: 'auth', token: invited.token}))
    assert.equal((await authenticated).success, true)
    const update = read()
    await api('shopping', {token, body: {...item, name: 'Apples'}})
    const message = await update
    assert.equal(message.entity, 'shopping')
    assert.equal(message.action, 'created')
  } finally {
    socket.close()
  }
  console.log('Closed public sign-up, joined by invitation and received a live shopping update')
} else {
  assert.equal(phase, 'restart')
  for (const body of [owner, member]) {
    const {token} = await api('auth/login', {body})
    const list = await api('shopping', {token})
    assert.ok(['Pears', 'Apples'].every(name => list.some(i => i.name === name)))
  }
  console.log('Both accounts can access the same shopping list after restart')
}
