const assert = require('node:assert/strict')
const {settings, hasAdmin} = require('../../../candidate/pangolin/prepare.cjs.template')
const base = {
  SERVER_KEY: 'a'.repeat(64), PROVIDER_KEY: 'b'.repeat(64),
  LAN_HOST: 'umbrel-2.local', LAN_PORT: '18972'
}
const ready = {...base, PANGOLIN_DOMAIN: 'Example.org', PANGOLIN_ACME_EMAIL: 'owner@example.org'}
assert(!hasAdmin('/nonexistent/db.sqlite'))
for (const [env, admin] of [
  [base, false], [ready, false], [{...ready, PANGOLIN_ACME_EMAIL: ''}, true],
  ...['', 'foo', 'https://example.org', 'bad\nname.org', 'a.org/path', '192.168.10.1',
      'foo.local', '*.example.org', 'bad`) || Host(`test.com'].map(PANGOLIN_DOMAIN => [{...ready, PANGOLIN_DOMAIN}, true])
]) {
  const {pangolin, traefik, dynamic} = settings(env, admin)
  assert.equal(pangolin.app.dashboard_url, 'https://umbrel-2.local:18972')
  assert.deepEqual(Object.keys(traefik.entryPoints), ['umbrel', 'health'])
  assert(!traefik.providers.http && !traefik.certificatesResolvers)
  assert.deepEqual(dynamic.http.routers.api.entryPoints, ['umbrel'])
}
assert.throws(() => settings({...ready, SERVER_KEY: ''}, true))
const {pangolin, traefik, dynamic} = settings(ready, true)
assert.equal(pangolin.app.dashboard_url, 'https://pangolin.example.org')
assert.equal(traefik.providers.http.headers.Authorization, 'Bearer ' + pangolin.traefik.config_token)
assert.equal(traefik.certificatesResolvers.letsencrypt.acme.email, ready.PANGOLIN_ACME_EMAIL)
assert.equal(dynamic.http.middlewares.launch.redirectRegex.replacement, 'https://pangolin.example.org/')
assert.deepEqual(dynamic.http.routers.api.entryPoints, ['websecure'])
assert.equal(pangolin.flags.disable_signup_without_invite, true)
assert.equal(pangolin.flags.allow_local_site_internal_targets, false)
assert.equal(pangolin.server.session_cookie_name, 'pangolin_session')
assert.equal(pangolin.gerbil.start_port, 51981)
assert.equal(pangolin.gerbil.clients_start_port, 21821)
assert.equal(pangolin.gerbil.base_endpoint, 'pangolin.example.org')
assert.equal(traefik.entryPoints.umbrel.address, ':8090')
assert.equal(dynamic.http.routers.launch.service, 'noop@internal')
console.log('Verified the official package hostname, ports, cookie and public routing conditions')
