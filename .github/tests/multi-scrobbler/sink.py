from http.server import BaseHTTPRequestHandler,HTTPServer
import json
items=[]
class Sink(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        self.send_response(200);self.end_headers();self.wfile.write(json.dumps(items).encode())
    def do_POST(self):
        items.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        self.send_response(200);self.end_headers();self.wfile.write(b'{}')
HTTPServer(('0.0.0.0',8444),Sink).serve_forever()
