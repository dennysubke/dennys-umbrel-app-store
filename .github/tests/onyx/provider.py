"""Small deterministic OpenAI-compatible test fixture, only on the CI API loopback."""
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ANSWER = (
    "The **Lighthouse** team has three priorities for Saturday.\n\n"
    "- **Field crew** — Meet at North Pier at 07:30.\n"
    "- **Survey route** — Photograph all six markers before high tide.\n"
    "- **Equipment** — Bring spare batteries and a waterproof notebook.\n\n"
    "Return to the harbour by **11:00** for the debrief."
)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers['content-length'])))
        answer = ANSWER if 'Saturday' in str(request.get('messages')) else 'Coastal survey'
        packet = dict(id='chatcmpl-demo', model=request['model'], created=int(time.time()))
        self.send_response(200)
        if request.get('stream'):
            self.send_header('Content-Type', 'text/event-stream')
            self.end_headers()
            for chunk, reason in [({'role': 'assistant'}, None), ({'content': answer}, None), ({}, 'stop')]:
                packet.update(object='chat.completion.chunk', choices=[
                    dict(index=0, delta=chunk, finish_reason=reason)])
                self.wfile.write(f'data: {json.dumps(packet)}\n\n'.encode())
                self.wfile.flush()
            self.wfile.write(b'data: [DONE]\n\n')
        else:
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            packet.update(object='chat.completion', choices=[dict(
                index=0, message=dict(role='assistant', content=answer), finish_reason='stop')])
            self.wfile.write(json.dumps(packet).encode())


ThreadingHTTPServer(('127.0.0.1', 8971), Handler).serve_forever()
