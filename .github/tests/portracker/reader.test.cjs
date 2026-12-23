const assert = require('node:assert/strict')
const test = require('node:test')
const {once} = require('node:events')
const fs = require('node:fs/promises')
const os = require('node:os')
const path = require('node:path')
const {serve, listeners} = require('../../../denny-portracker/reader.cjs.template')

test('inventory accepts only fixed reads and projects fields before sending them', async t => {
  const calls = []
  const labels = {'com.docker.compose.project': 'photos', 'custom': 'private'}
  const server = serve(async route => {
    calls.push(route)
    const Id = 'abcdef123456'
    if (route === '/_ping') return 'OK'
    if (route === '/version') return {Version: 'test', Components: ['private']}
    if (route === '/containers/json') return [{Id, Labels: labels, Names: ['/photos'], Command: 'private', Mounts: ['private']}]
    if (route === '/containers/' + Id + '/json') return {
      Id, Config: {Image: 'photos', Env: ['private'], Labels: labels, Cmd: ['private']},
      NetworkSettings: {Ports: {'80/tcp': [{HostPort: '8012'}]}},
      State: {Health: {Status: 'healthy', Log: ['private']}},
      HostConfig: {Binds: ['private'], NetworkMode: 'bridge'}
    }
    throw Error('unexpected Docker route')
  })
  server.listen(0, '127.0.0.1')
  await once(server, 'listening')
  t.after(() => server.close())
  const get = (url, method = 'GET') => fetch('http://127.0.0.1:' + server.address().port + url, {method})
  const id = '/containers/abcdef123456'
  for (const [url, method] of [['/_ping', 'POST'], [id + '/json', 'PUT'], [id, 'DELETE'],
    [id + '/logs'], [id + '/archive'], [id + '/top'], ['/images/json'], ['/events'], ['/containers/other/json']]) {
    assert.equal((await get(url, method)).status, 403, url)
  }
  assert.deepEqual(calls, [])
  assert.equal(await (await get('/_ping')).text(), 'OK')
  assert.deepEqual(await (await get('/version')).json(), {Version: 'test'})
  const list = await (await get('/containers/json?filters=private')).json()
  const item = await (await get(id + '/json?size=1')).json()
  assert.equal(list[0].Names[0], '/photos')
  assert.equal(item.State.Health.Status, 'healthy')
  assert.equal(item.Config.Labels['com.docker.compose.project'], 'photos')
  assert.equal(item.NetworkSettings.Ports['80/tcp'][0].HostPort, '8012')
  assert(!JSON.stringify({list, item}).includes('private'))
  assert.deepEqual(calls, ['/_ping', '/version', '/containers/json', id + '/json'])
})

test('host inventory excludes established TCP and connected UDP sockets', async t => {
  const dir = await fs.mkdtemp(path.join(os.tmpdir(), 'portracker-'))
  t.after(() => fs.rm(dir, {recursive: true}))
  const header = 'sl local_address rem_address st\n'
  await fs.writeFile(path.join(dir, 'tcp'), header + '0: 0100007F:01BB 0:0 0A\n1: 0100007F:01BC 1:1 01\n')
  await fs.writeFile(path.join(dir, 'udp'), header + '0: 00000000:0035 0:0 07\n1: 00000000:0036 1:1 01\n')
  await fs.writeFile(path.join(dir, 'tcp6'), header + '0: 00000000000000000000000001000000:0050 0:0 0A\n')
  await fs.writeFile(path.join(dir, 'udp6'), header)
  assert.deepEqual(await listeners(dir), [
    {host_ip: '127.0.0.1', host_port: 443, protocol: 'tcp'},
    {host_ip: '::1', host_port: 80, protocol: 'tcp'},
    {host_ip: '0.0.0.0', host_port: 53, protocol: 'udp'}
  ])
})
