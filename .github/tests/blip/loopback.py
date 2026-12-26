"""Run actual blip transfers against a small local LibreSpeed fixture."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
import threading
import time

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import server

class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        data = bytes(256 * 1024) if self.path.startswith("/garbage.php") else b""
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

server.BINARY = Path(sys.argv[2]).resolve()
server.DATABASE = Path(sys.argv[3]).resolve()
server.initialize()
with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as fixture:
    threading.Thread(target=fixture.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{fixture.server_port}/"
    # Inject a local endpoint only in this test process, never through the web API.
    original = server.command
    server.command = lambda mode: original(mode) + ["--server", url, "--duration", "2", "--streams", "1"]
    server.MODES["Quick"] = ["--size", "25", "--max-bytes", "10"]
    assert server.runner.start("Quick")
    assert not server.runner.start("Standard")
    for _ in range(160):
        if not server.runner.status()["active"]:
            break
        time.sleep(0.5)
    assert not server.runner.message, server.runner.message
    rows = server.history()
    assert len(rows) == 1 and rows[0]["download_mbps"] > 0 and rows[0]["upload_mbps"] > 0, rows
    assert not set(rows[0]) & {"ip", "profile", "location", "gateway", "isp"}
    print("Verified local download, upload and storage of a single result")
    fixture.shutdown()
