"""Loopback-only provider for a disposable GoModel instance."""
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Provider(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, data):
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.send_json(dict(object="list", data=[
            dict(id=model, object="model", owned_by="openai", created=1730000000)
            for model in ("gpt-4.1-mini", "gpt-4.1", "gpt-4o", "gpt-4o-mini")
        ]))

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            return self.send_error(404)
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_json(dict(
            id="chatcmpl-fixture", model=request["model"], object="chat.completion",
            created=int(time.time()),
            choices=[dict(index=0, finish_reason="stop",
                          message=dict(role="assistant", content="North Pier"))],
            usage=dict(prompt_tokens=52, completion_tokens=2, total_tokens=54)
        ))


ThreadingHTTPServer(("127.0.0.1", 18345), Provider).serve_forever()
