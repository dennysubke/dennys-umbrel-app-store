// Test the two connection checks without a real archive, model, or API key.
// Only the disposable container can reach this loopback server.
require('node:http').createServer((req, res) => {
  const { pathname } = new URL(req.url, 'http://localhost')
  res.setHeader('Content-Type', 'application/json')
  const json = x => res.end(JSON.stringify(x))
  if (pathname === '/api/tags') return json({models: [{name: 'demo:latest'}]})
  if (pathname === '/api/chat') {
    req.resume()
    const content = JSON.stringify({title: 'Scanner delivery receipt', correspondent: 'Northport',
      tags: ['Deliveries'], document_type: 'Receipt', document_date: '2026-11-04', language: 'en'})
    return json({model: 'demo:latest', message: {role: 'assistant', content}, done: true})
  }
  if (req.headers.authorization !== 'Token test-only') {
    res.writeHead(401)
    return json({})
  }
  if (pathname === '/api/ui_settings/') {
    res.setHeader('X-Api-Version', '10')
    res.setHeader('X-Version', '3.6.1')
    return json({user: {id: 2, username: 'archive'}, settings: {}})
  }
  if (/^\/api\/(documents|tags|correspondents|document_types|custom_fields)\/$/.test(pathname)) {
    return json({count: 0, results: [], next: null, previous: null})
  }
  res.writeHead(404)
  json({})
}).listen(17890, '127.0.0.1')
