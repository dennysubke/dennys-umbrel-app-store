"""Talk directly to the filtered socket in a disposable, unprivileged client."""
from http.client import HTTPConnection
import json
import socket
import sys

sample = sys.argv[1]
assert len(sample) == 64 and sample.isalnum()


def read(path, code=200, method="GET"):
    connection = HTTPConnection("engine", timeout=8)
    connection.sock = socket.socket(socket.AF_UNIX)
    connection.sock.settimeout(8)
    connection.sock.connect("/bridge/docker.sock")
    try:
        connection.request(method, path)
        resp = connection.getresponse()
        assert resp.status == code, (path, resp.status)
        return json.load(resp)
    finally:
        connection.close()


version = read("/version")["ApiVersion"]
base = "/v" + version + "/containers/" + sample
containers = read("/v" + version + "/containers/json?all=1")
summary = next(c for c in containers if c["Id"] == sample)
assert "Command" not in summary
assert summary["Labels"]["com.docker.compose.project"] == "example"
assert "test.hidden" not in summary["Labels"]
detail = read(base + "/json")
assert detail["Name"] == "/dpad-sample"
assert "Env" not in detail["Config"] and "Cmd" not in detail["Config"]
assert "keep-this-hidden" not in json.dumps([summary, detail])
assert "memory_stats" in read(base + "/stats?stream=0")
for suffix in ("/archive", "/export", "/top", "/changes"):
    read(base + suffix, 403)
for method in ("POST", "PUT", "DELETE"):
    read("/_ping", 403, method)
print("Verified metadata filtering, stats and read-only access on the private socket")
