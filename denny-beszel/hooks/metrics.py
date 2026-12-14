"""Serve the local Beszel agent a small, read-only subset of Docker metrics."""
import http.client
import json
import os
import re
import socket
import socketserver
from pathlib import Path

SOCKET = Path("/metrics/docker.sock")
ENGINE = "/var/run/docker.sock"
STATS = re.compile(r"/containers/[0-9a-f]{12}/stats\?stream=0&one-shot=1")
FIELDS = {
    "/version": ("Version",),
    "/info": ("OperatingSystem", "KernelVersion", "NCPU", "MemTotal"),
    "/containers/json": ("Id", "Names", "Status", "State", "Image", "Health", "Ports"),
}


def read_metrics(path):
    # Rebuild the request from scratch. No client headers, body or arbitrary
    # query parameters can be passed through to the Docker daemon.
    if path not in FIELDS and not STATS.fullmatch(path):
        return 403, {}
    client = http.client.HTTPConnection("localhost", timeout=4)
    try:
        client.sock = socket.socket(socket.AF_UNIX)
        client.sock.settimeout(4)
        client.sock.connect(ENGINE)
        client.request("GET", path)
        response = client.getresponse()
        if response.status != 200:
            return 502, {}
        data = json.load(response)
    finally:
        client.close()

    fields = FIELDS.get(path, ("read", "cpu_stats", "memory_stats", "networks"))

    def select(record):
        return {key: record[key] for key in fields if key in record}

    if path == "/containers/json":
        return 200, [select(item) for item in data]
    return 200, select(data)


class Handler(socketserver.StreamRequestHandler):
    timeout = 5

    def handle(self):
        try:
            method, path, protocol = self.rfile.readline(512).decode("ascii").strip().split()
            # Drain a single request's headers before closing the connection.
            http.client.parse_headers(self.rfile)
            if method == "GET" and protocol in ("HTTP/1.0", "HTTP/1.1"):
                status, result = read_metrics(path)
            else:
                status, result = 403, {}
        except (ValueError, OSError, http.client.HTTPException):
            status, result = 502, {}
        body = json.dumps(result, separators=(",", ":")).encode()
        self.wfile.write(f"HTTP/1.0 {status} {http.client.responses[status]}\r\n"
                         f"Content-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n".encode() + body)


if __name__ == "__main__":
    os.umask(0o077)
    SOCKET.unlink(missing_ok=True)
    with socketserver.ThreadingUnixStreamServer(str(SOCKET), Handler) as server:
        server.serve_forever()
