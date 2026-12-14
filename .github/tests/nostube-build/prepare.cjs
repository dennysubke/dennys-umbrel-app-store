const assert = require('node:assert/strict')
const fs = require('node:fs')

// The upstream lock omits these two exact optional wasm dependencies of
// @oxc-resolver. npm 11 validates them even on native Linux.
const lock = require('./package-lock.json')
assert.equal(lock.version, '0.2.103')
const deps = lock.packages['node_modules/@oxc-resolver/binding-wasm32-wasi'].dependencies
for (const [key, pkg] of Object.entries(require('./lock-additions.json'))) {
  assert.equal(lock.packages[key], undefined)
  assert.equal(deps[key.slice('node_modules/'.length)], pkg.version)
  lock.packages[key] = pkg
}
fs.writeFileSync('package-lock.json', JSON.stringify(lock, null, 2) + '\n')

// Use the unique Umbrel credential only for initial registration. The normal
// one-time token check, password hashing and offline admin reset stay intact.
const file = 'apps/server/src/admin.rs'
let code = fs.readFileSync(file, 'utf8')
function replaceOnce(from, to) {
  assert.equal(code.split(from).length, 2, from)
  code = code.replace(from, () => to)
}
replaceOnce('const COOKIE: &str = "admin_session";', 'const COOKIE: &str = "nostube_studio";')
replaceOnce('setup_token: Some(random_hex(32)),', `setup_token: Some(match std::env::var("UMBREL_SETUP_TOKEN") {
                Ok(value) if value.len() >= 16 => value,
                Ok(_) => return Err("Umbrel setup token is too short".into()),
                Err(_) => random_hex(32),
            }),`)
const start = code.indexOf('            let token = secrets\n')
const end = code.indexOf('\n        }\n        Ok(AdminState {', start)
assert.ok(start > 0 && end > start && code.slice(start, end).includes('admin setup (one-time secret'))
code = code.slice(0, start) + `            if secrets.setup_token.is_none() {
                return Err("unregistered admin has no setup token".into());
            }
            tracing::info!("Register at /admin with the setup token. See the Umbrel app credentials.");` + code.slice(end)
replaceOnce('The token is in the instance log (or came from <code>nostube-server admin reset</code>).',
  'Use the app password shown by Umbrel as your setup token, then choose a new Studio password. After an admin reset, use the token printed by the reset command.')
fs.writeFileSync(file, code)
