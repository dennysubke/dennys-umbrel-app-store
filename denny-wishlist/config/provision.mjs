// Run Wishlist's own first signup on loopback, before starting its public listener.
// A restore or reinstall must never replace existing users or their passwords.
import { createServer } from 'node:http'
import { once } from 'node:events'
import { DatabaseSync } from 'node:sqlite'
import { pathToFileURL } from 'node:url'

const db = new DatabaseSync('data/prod.db', { readOnly: true })
try {
  if (!db.prepare('SELECT 1 FROM user LIMIT 1').get()) {
    const password = process.env.INITIAL_PASSWORD
    if (!password) throw Error('Missing Umbrel password')
    const { handler } = await import(pathToFileURL(process.cwd() + '/build/handler.js'))
    const server = createServer(handler).listen(0, '127.0.0.1')
    await once(server, 'listening')
    try {
      const url = `http://127.0.0.1:${server.address().port}/signup`
      // Load translations before SvelteKit validates the form.
      const page = await fetch(url, { signal: AbortSignal.timeout(15000) })
      if (!page.ok) throw Error("Wishlist setup unavailable")
      await page.text()
      const result = await fetch(url, {
        method: 'POST',
        redirect: 'error',
        signal: AbortSignal.timeout(30000),
        headers: { origin: process.env.ORIGIN, accept: 'application/json' },
        body: new URLSearchParams({
          username: 'admin', name: 'Admin', email: 'admin@wishlist.invalid', password
        })
      })
      if (!result.ok || (await result.json()).type !== 'success' ||
          !db.prepare("SELECT 1 FROM user WHERE username = 'admin' AND roleId = 2").get()) {
        throw Error('Wishlist could not create the initial administrator')
      }
    } finally {
      server.close()
    }
  }
} finally {
  db.close()
}
