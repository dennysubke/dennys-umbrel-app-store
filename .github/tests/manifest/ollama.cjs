// An isolated fixture on the disposable Umbrel host. No provider account or model download.
const http = require('node:http');
const model = 'llama3.2:3b';
http.createServer(async (req, res) => {
  const reply = (data, status = 200) => {
    res.writeHead(status, {'Content-Type': 'application/json'});
    res.end(JSON.stringify(data));
  };
  if (req.url === '/api/tags') {
    return reply({models: [{name: model, model, size: 2_000_000_000, details: {family: 'llama', parameter_size: '3B'}}]});
  }
  if (req.url === '/api/show') return reply({capabilities: ['completion']});
  if (req.url === '/v1/chat/completions' && req.method === 'POST') {
    let payload = '';
    for await (const chunk of req) payload += chunk;
    const body = JSON.parse(payload);
    if (body.model === model && body.messages.at(-1)?.content === 'Umbrel test message') {
      return reply({
        id: 'chatcmpl-fixture', model, object: 'chat.completion', created: Math.floor(Date.now()/1000),
        choices: [{index: 0, message: {role: 'assistant', content: 'Local test answer'}, finish_reason: 'stop'}],
        usage: {prompt_tokens: 4, completion_tokens: 3, total_tokens: 7},
      });
    }
  }
  reply({error: 'Unexpected fixture request'}, 404);
}).listen(11434, '0.0.0.0');
