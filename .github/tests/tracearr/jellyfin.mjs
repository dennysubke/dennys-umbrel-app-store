// Runs inside the test app's private network. Only the API key goes to stdout.
import { randomBytes } from 'node:crypto'
import { setTimeout as sleep } from 'node:timers/promises'

const base = 'http://test-jellyfin:8096'
let auth = 'MediaBrowser Client="Tracearr Test", Device="CI", DeviceId="tracearr-test", Version="1.0"'
async function call(path, body) {
  const response = await fetch(base + path, {
    method: 'POST',
    headers: { Authorization: auth, 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  })
  if (!response.ok) throw new Error(path + ' returned ' + response.status)
  const text = await response.text()
  if (text) return JSON.parse(text)
}

for (let i = 0; i < 120; i++) {
  const status = await fetch(base + '/Startup/User').catch(() => null)
  if (status?.ok) break
  await sleep(1000)
}
const password = 'Aa9!' + randomBytes(18).toString('hex')
await call('/Startup/User', { Name: 'cinema', Password: password })
await call('/Startup/Complete')
const session = await call('/Users/AuthenticateByName', { Username: 'cinema', Pw: password })
auth += ', Token="' + session.AccessToken + '"'
const key = await call('/Auth/Keys?app=Tracearr')
if (!key?.AccessToken) throw new Error('Jellyfin did not issue an API key')
process.stdout.write(key.AccessToken)
