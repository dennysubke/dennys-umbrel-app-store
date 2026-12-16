// Bootstrap a disposable Jellyfin instance and return only the random test password.
import { randomBytes } from 'node:crypto'
import { setTimeout as sleep } from 'node:timers/promises'

const base = 'http://test-jellyfin:8096'
let auth = 'MediaBrowser Client="Messer Swipe Test", Device="CI", DeviceId="messer-swipe-test", Version="1.0"'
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
process.stdout.write(password)
