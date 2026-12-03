// A deterministic OpenAI-compatible endpoint for the install test. No paid provider is required.
const http = require('node:http')
const model = 'umbrel-test-model'
const text = 'OvertChat streamed this reply from the test model.'
http.createServer(async (req, res) => {
  if (req.url === '/v1/models') {
    res.writeHead(200, {'Content-Type': 'application/json'})
    return res.end(JSON.stringify({object: 'list', data: [{id: model, object: 'model'}]}))
  }
  if (req.url !== '/v1/chat/completions' || req.method !== 'POST') {
    res.writeHead(404)
    return res.end()
  }
  const chunks = []
  for await (const chunk of req) chunks.push(chunk)
  const base = {id: 'completion-test', model, created: 1}
  if (JSON.parse(Buffer.concat(chunks).toString()).stream) {
    res.writeHead(200, {'Content-Type': 'text/event-stream'})
    for (const [delta, finish_reason] of [[{role: 'assistant', content: text}, null], [{}, 'stop']]) {
      res.write('data: ' + JSON.stringify({...base, object: 'chat.completion.chunk', choices: [{index: 0, delta, finish_reason}]}) + '\n\n')
    }
    return res.end('data: [DONE]\n\n')
  }
  res.writeHead(200, {'Content-Type': 'application/json'})
  res.end(JSON.stringify({...base, object: 'chat.completion', choices: [{index: 0, message: {role: 'assistant', content: text}, finish_reason: 'stop'}]}))
}).listen(11434, '0.0.0.0')
