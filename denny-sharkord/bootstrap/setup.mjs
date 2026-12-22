// Run only in the setup container, with loopback networking and a private stdout pipe.
// Use Sharkord's registration and owner APIs so Sharkord handles all credential storage.
import { chmodSync, existsSync, mkdtempSync, renameSync, statSync, writeFileSync } from 'node:fs'
import { once } from 'node:events'
import { Database } from 'bun:sqlite'

process.umask(0o077)
chmodSync('/data', 0o700)
chmodSync('/recovery', 0o700)
// A missing settings row would make the upstream server seed an open server again.
function checkServer(dir) {
  const file = dir + '/db.sqlite'
  if (!statSync(file).size) throw new Error('Restore the Sharkord database before starting.')
  const db = new Database(file, { readonly: true })
  try {
    if (!db.query('SELECT 1 FROM settings WHERE length(secret_token) > 0').get()) {
      throw new Error('Incomplete Sharkord database. Restore the entire server folder.')
    }
  } finally {
    db.close()
  }
}

if (existsSync('/data/server')) {
  checkServer('/data/server')
  process.exit(0)
}

const password = process.env.INITIAL_PASSWORD
if (!password || password.length < 32) throw new Error('Missing Umbrel password.')
delete process.env.INITIAL_PASSWORD
if (existsSync('/recovery/owner-token')) throw new Error('Existing owner key without server data. Restore the backup.')

const stage = mkdtempSync('/data/.initial-')
const child = Bun.spawn(['/sharkord'], {
  env: { ...process.env, SHARKORD_DATA_PATH: stage, SHARKORD_HOST: '127.0.0.1',
    SHARKORD_WEBRTC_ANNOUNCED_ADDRESS: '127.0.0.1' },
  stdout: 'pipe', stderr: 'ignore'
})
const timeout = setTimeout(() => {
  child.kill('SIGKILL')
  console.error('Sharkord initialization timed out.')
  process.exit(1)
}, 90000)

async function configure() {
  let output = ''
  // The token is printed once, before the ready banner. Never echo server output.
  const reader = child.stdout.getReader()
  while (!output.includes('Interface:')) {
    const { value, done } = await reader.read()
    if (done) break
    output += Buffer.from(value).toString()
  }
  reader.releaseLock()
  void child.stdout.pipeTo(new WritableStream()).catch(() => {})
  const token = output.match(/\b[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}\b/i)?.[0]
  if (!token || !output.includes('Interface:')) throw new Error('Missing first-start notice.')

  const login = await fetch('http://127.0.0.1:4991/login', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ identity: 'admin', password })
  })
  const session = await login.json()
  if (!login.ok || !session.token) throw new Error('Owner registration failed.')

  // Same tRPC sequence as the browser's connect() and useToken() functions.
  const ws = new WebSocket('ws://127.0.0.1:4991/?connectionParams=1')
  await once(ws, 'open')
  ws.send(JSON.stringify({ method: 'connectionParams', data: { token: session.token } }))
  let id = 0
  async function rpc(method, path, input) {
    const reply = once(ws, 'message')
    ws.send(JSON.stringify({ id: ++id, method, params: { path, input } }))
    const [event] = await reply
    const response = JSON.parse(event.data)
    if (response.id !== id || !response.result) throw new Error('Failed to apply ' + path)
    return response.result.data
  }
  const { handshakeHash } = await rpc('query', 'others.handshake')
  await rpc('query', 'others.joinServer', { handshakeHash })
  await rpc('mutation', 'others.useSecretToken', { token })
  await rpc('mutation', 'users.update', { name: 'Admin', profileColor: '#22b8cf' })
  await rpc('mutation', 'others.updateSettings', {
    description: 'A private server on Umbrel', allowNewUsers: false,
    // Login history in 0.0.35 depends on IPinfo. With the lookup blocked,
    // a returning user can otherwise get the welcome dialog on every login.
    showWelcomeDialog: false, storageSignedUrlsEnabled: true, serverWizardCompleted: true
  })
  const settings = await rpc('query', 'others.getSettings')
  if (settings.allowNewUsers !== false || settings.showWelcomeDialog !== false || !settings.storageSignedUrlsEnabled) {
    throw new Error('Private server settings did not take effect.')
  }
  ws.close()
  return token
}

let ownerToken
try {
  ownerToken = await configure()
} finally {
  if (child.exitCode === null) child.kill()
  const forceStop = setTimeout(() => child.kill('SIGKILL'), 5000)
  await child.exited
  clearTimeout(forceStop)
  clearTimeout(timeout)
}

checkServer(stage)
// Only publish a complete installation. The regular server never mounts /recovery.
writeFileSync('/recovery/owner-token', ownerToken + '\n', { mode: 0o600, flag: 'wx' })
renameSync(stage, '/data/server')
console.log('Sharkord owner created. New accounts require invitations.')
