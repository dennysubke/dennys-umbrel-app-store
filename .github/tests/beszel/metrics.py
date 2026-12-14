"""Check the filter against the disposable host's actual Docker engine."""
from http.client import HTTPConnection
import json
import socket


def check(path, expected, method="GET"):
    client = HTTPConnection("localhost", timeout=8)
    client.sock = socket.socket(socket.AF_UNIX)
    client.sock.settimeout(8)
    client.sock.connect("/metrics/docker.sock")
    try:
        client.request(method, path)
        response = client.getresponse()
        assert response.status == expected, (path, response.status)
        return json.load(response)
    finally:
        client.close()


assert set(check("/version", 200)) == {"Version"}
assert "NCPU" in check("/info", 200)
containers = check("/containers/json", 200)
assert containers and all("Labels" not in c and "Mounts" not in c and "Command" not in c for c in containers)
hub = next(c for c in containers if "/denny-beszel_hub_1" in c["Names"])
path = "/containers/" + hub["Id"][:12]
assert "memory_stats" in check(path + "/stats?stream=0&one-shot=1", 200)
for denied in (path + "/logs", path + "/json", path + "/stats", "/images/json", "/containers/json?all=1"):
    check(denied, 403)
check("/version", 403, method="POST")
