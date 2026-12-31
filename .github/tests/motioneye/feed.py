from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import time
frames=[p.read_bytes() for p in sorted(Path('/tmp/lab').glob('*.jpg'))]
assert len(frames)==12
class Feed(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type','multipart/x-mixed-replace; boundary=picture')
        self.end_headers()
        try:
            while True:
                for data in frames:
                    self.wfile.write(b'--picture\r\nContent-Type: image/jpeg\r\nContent-Length: '+str(len(data)).encode()+b'\r\n\r\n'+data+b'\r\n')
                    self.wfile.flush();time.sleep(.25)
        except OSError:return
ThreadingHTTPServer(('127.0.0.1',17982),Feed).serve_forever()
