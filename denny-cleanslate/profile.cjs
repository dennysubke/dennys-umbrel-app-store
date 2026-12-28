// Single-profile bootstrap. The upstream server remains responsible for login.
const crypto = require('node:crypto');
const http = require('node:http');
const password = process.env.DIARY_PASS;
if (!password) throw Error('Missing app password');
delete process.env.DIARY_PASS;
// Use a stable, per-install salt so the initial UUID survives restarts.
const salt = crypto.createHmac('sha256', process.env.JWT_SIGNING_SECRET).update('diary-v1').digest();
const initial = crypto.scryptSync(password, salt, 16, {N: 131072, r: 8, p: 1, maxmem: 192 * 1024 * 1024}).toString('hex')
  .replace(/^(.{8})(.{4})(.{4})(.{4})(.{12})$/, '$1-$2-$3-$4-$5');
const post = (url, body, headers = {}) => fetch(url, {
  method: 'POST', headers: {'Content-Type': 'application/json', ...headers},
  body: JSON.stringify(body), signal: AbortSignal.timeout(15000)
});
async function graphql(query, variables) {
  const res = await post('http://graphql:8080/v1/graphql', {query, variables},
    {'X-Hasura-Admin-Secret': process.env.HASURA_GRAPHQL_ADMIN_SECRET});
  const result = await res.json();
  if (!res.ok || result.errors || !result.data) throw Error('Profile query failed');
  return result.data;
}
async function start() {
  const data = await graphql('{ profiles(limit:1) { id } }');
  if (data.profiles.length === 0) {
    await graphql('mutation Init($id:uuid!){insert_profiles_one(object:{apiToken:$id,hidePWAPrompt:true}){id}}', {id:initial});
  }
  await import('./server.js');
  http.createServer(async (req, res) => {
    try {
      if (req.url === '/health') {
        const check = await fetch('http://127.0.0.1:3001/auth');
        return res.writeHead(check.ok ? 200 : 503).end();
      }
      if (req.url !== '/auth/login' || req.method !== 'POST') return res.writeHead(404).end();
      let body = '';
      for await (const chunk of req) {
        body += chunk;
        if (body.length > 1024) return res.writeHead(413).end();
      }
      let {token} = JSON.parse(body);
      if (typeof token !== 'string') return res.writeHead(403).end();
      if (token === password) token = initial;
      if (!/^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(token)) return res.writeHead(403).end();
      const answer = await post('http://127.0.0.1:3001/auth/login', {token});
      if (!answer.ok) return res.writeHead(403).end();
      res.writeHead(200, {'Content-Type':'text/plain','Cache-Control':'no-store'}).end(await answer.text());
    } catch { res.writeHead(400).end(); }
  }).listen(3002);
}
start().catch(() => { console.error('Diary initialization failed'); process.exit(1); });
