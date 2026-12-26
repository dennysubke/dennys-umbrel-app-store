"""Umbrel web adapter for the unmodified blip CLI. Standard library only."""
import csv
import hashlib
import io
import json
import os
import platform
import sqlite3
import subprocess
import threading
import time
import urllib.request
from contextlib import closing
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

VERSION = "0.11.1"
DIGESTS = {
    "x86_64": "2ebe259c1d0782bf50b2680189e20bef78baa3354cc61ce2d11537f62c52a977",
    "aarch64": "7ad75d99f8b1cba79431668035c6686322b499f71140934bcd5e0c7d3ef87c38",
}
STATIC = Path(__file__).parent
BINARY = Path("/cache/blip")
DATABASE = Path("/history/tests.sqlite")
MODES = {
    "Quick": ["--size", "25", "--max-bytes", "100"],
    "Standard": ["--size", "50", "--max-bytes", "1000"],
    "Bufferbloat": ["--bufferbloat", "--max-bytes", "2000"],
}
METRICS = (
    "download_mbps", "upload_mbps", "ping_ms", "jitter_ms", "packet_loss_pct",
    "down_latency_ms", "up_latency_ms", "blip_score", "down_loss_pct", "up_loss_pct",
    "down_mb", "up_mb", "down_streams", "up_streams", "loss_source", "tail_spike",
)
FILES = {"/": ("index.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "text/javascript"),
         "/style.css": ("style.css", "text/css"), "/blip.svg": ("blip.svg", "image/svg+xml")}


def prepare_binary():
    machine = platform.machine()
    expected = DIGESTS[machine]
    url = f"https://github.com/picogeeks/blip/releases/download/v{VERSION}/blip-linux-{machine}"
    if not BINARY.is_file() or hashlib.sha256(BINARY.read_bytes()).hexdigest() != expected:
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url, timeout=35) as response:
                    data = response.read(16 * 1024 * 1024)
                    if not response.url.startswith("https://") or hashlib.sha256(data).hexdigest() != expected:
                        raise ValueError("Unexpected blip release or checksum")
                part = BINARY.with_suffix(".part")
                part.unlink(missing_ok=True)
                with part.open("xb") as target:
                    target.write(data)
                part.replace(BINARY)
                break
            except OSError:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
    BINARY.chmod(0o500)
    version = subprocess.check_output([BINARY, "--version"], text=True, timeout=5).strip()
    if version != f"blip {VERSION}":
        raise RuntimeError("Unexpected blip version")
    print(f"Verified {version} for {machine}")


def initialize():
    with closing(sqlite3.connect(DATABASE)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS tests (id INTEGER PRIMARY KEY AUTOINCREMENT, result TEXT NOT NULL)")


def save(mode, report):
    # Even privacy mode would store the full network profile in native CLI history.
    # Invoke with --no-save and persist just the measurements and ratings here.
    result = {key: report.get(key) for key in METRICS}
    result.update(mode=mode, date=datetime.now(timezone.utc).isoformat(),
                  ratings={key: item["rating"] for key, item in report["suitability"].items()},
                  confident=(report.get("saturation") or {}).get("confident"),
                  down_p95=(report.get("down_latency_stats") or {}).get("p95_ms"),
                  up_p95=(report.get("up_latency_stats") or {}).get("p95_ms"))
    with closing(sqlite3.connect(DATABASE)) as db, db:
        db.execute("INSERT INTO tests(result) VALUES (?)", (json.dumps(result, allow_nan=False),))


def history():
    with closing(sqlite3.connect(DATABASE)) as db:
        return [dict(id=i, **json.loads(data)) for i, data in
                db.execute("SELECT id, result FROM tests ORDER BY id DESC")]


def command(mode):
    return [BINARY, "--cli", "--json", "--privacy", "--no-save", "--no-update-check", *MODES[mode]]


class Runner:
    """One measurement at a time, independent of the lifetime of a browser tab."""
    def __init__(self):
        self.lock = threading.Lock()
        self.process = None
        self.mode = self.message = ""
        self.started = 0

    def start(self, mode):
        with self.lock:
            if self.process is not None:
                return False
            self.process = subprocess.Popen(command(mode), stdout=subprocess.PIPE,
                                            stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
            self.mode, self.message, self.started = mode, "", time.monotonic()
            threading.Thread(target=self.complete, args=(self.process,), daemon=True).start()
            return True

    def stop(self):
        with self.lock:
            if self.process and self.process.poll() is None:
                self.message = "Test stopped. No result was saved."
                self.process.terminate()

    def complete(self, process):
        failure = "Could not read the test result."
        try:
            output, _ = process.communicate(timeout=150)
            report = json.loads(output) if process.returncode == 0 else {}
            if not report.get("ok"):
                raise ValueError("Measurement failed")
            save(self.mode, report)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            failure = "Test timed out. Check your internet connection and try again."
        except (KeyError, ValueError, TypeError):
            failure = "Test failed. Check whether your Umbrel can reach the test server and try again."
        except (OSError, sqlite3.Error):
            failure = "Could not save this test. Check free space on your Umbrel."
        else:
            failure = ""
        finally:
            with self.lock:
                self.process = None
                self.mode = ""
                if not self.message:
                    self.message = failure

    def status(self):
        with self.lock:
            return dict(active=self.mode, message=self.message, version=VERSION,
                        elapsed=int(time.monotonic() - self.started) if self.mode else 0)


runner = Runner()


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *_):
        pass

    def send(self, code, body=b"", mime="application/json", filename=None):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; base-uri 'none'; "
                         "frame-ancestors 'none'; object-src 'none'; form-action 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.partition("?")[0]
        if path in FILES:
            name, mime = FILES[path]
            return self.send(200, (STATIC / name).read_bytes(), mime)
        if path == "/health":
            return self.send(200, b'{"ok":true}')
        if path == "/api/status":
            return self.send(200, json.dumps(runner.status()).encode())
        if path in ("/api/results", "/export.json", "/export.csv"):
            rows = history()
            if path == "/export.csv":
                out = io.StringIO()
                writer = csv.DictWriter(out, ["id", "date", "mode", *METRICS, "down_p95", "up_p95",
                                               "confident"], extrasaction="ignore")
                writer.writeheader()
                writer.writerows(rows)
                return self.send(200, out.getvalue().encode(), "text/csv", "blip.csv")
            return self.send(200, json.dumps(rows).encode(), filename="blip.json" if path == "/export.json" else None)
        self.send(404)

    def do_POST(self):
        # Custom header requires a preflight across origins. No CORS permissions are granted.
        if self.headers.get("X-Blip") != "1" or self.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin":
            return self.send(403)
        if self.path == "/api/stop":
            runner.stop()
        elif self.path.startswith("/api/start/"):
            mode = self.path.removeprefix("/api/start/")
            if mode not in MODES:
                return self.send(400)
            if not runner.start(mode):
                return self.send(409)
        elif self.path.startswith("/api/delete/"):
            key = self.path.removeprefix("/api/delete/")
            if not key.isdecimal() or len(key) > 15:
                return self.send(400)
            with closing(sqlite3.connect(DATABASE)) as db, db:
                if db.execute("DELETE FROM tests WHERE id=?", (int(key),)).rowcount != 1:
                    return self.send(404)
        else:
            return self.send(404)
        self.send(204)


if __name__ == "__main__":
    os.umask(0o077)
    prepare_binary()
    initialize()
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
