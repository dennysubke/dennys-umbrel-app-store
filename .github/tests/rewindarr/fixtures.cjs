// Minimal test doubles for the connection wizard, using synthetic data.
const http = require('node:http')
const port = Number(process.argv[1])
http.createServer((request, response) => {
  const {pathname, searchParams} = new URL(request.url, 'http://fixture')
  const send = (status, data) => {
    response.writeHead(status, {'Content-Type': 'application/json'})
    response.end(JSON.stringify(data))
  }
  if (port === 8181 && pathname === '/api/v2' && searchParams.get('cmd') === 'status') {
    const valid = searchParams.get('apikey') === 'tautulli-test'
    return send(200, {response: {result: valid ? 'success' : 'error', data: {}}})
  }
  if (port === 8096 && pathname === '/System/Info/Public') {
    return send(200, {Id: 'ci-server', ServerName: 'Test Jellyfin'})
  }
  if (port === 3000 && pathname.startsWith('/api/v2/public/')) {
    if (request.headers.authorization !== 'Bearer tracearr-test') return send(401, {})
    const server = {server_id: 'ci-jellyfin', server_name: 'Test Jellyfin', server_type: 'jellyfin'}
    return send(200, {data: pathname.endsWith('/servers') ? [server] : [], meta: {nextCursor: null}})
  }
  send(404, {})
}).listen(port, '0.0.0.0')
