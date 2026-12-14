"""Pair the bundled agent once. Never reconcile a user's system list on restart."""
import json
import os
import secrets
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlencode


def pair(hub="hub:8090", key=Path("/pair/hub.pub"), address="/beszel_socket/beszel.sock"):
    # The atomic key export doubles as the completion marker. No login is needed
    # after users change their initial credentials or rename/remove this system.
    if key.is_file() and key.stat().st_size:
        return

    headers = {"Content-Type": "application/json"}

    def request(path, data=None):
        client = HTTPConnection(hub, timeout=10)
        try:
            body = json.dumps(data) if data is not None else None
            client.request("POST" if body else "GET", "/api/" + path, body, headers)
            response = client.getresponse()
            if response.status != 200:
                raise RuntimeError(f"Beszel pairing failed (HTTP {response.status})")
            return json.load(response)
        finally:
            client.close()

    def find(collection, condition):
        query = urlencode({"filter": condition, "perPage": 1})
        return request(f"collections/{collection}/records?{query}")["items"]

    auth = request("collections/users/auth-with-password", {
        "identity": "admin@umbrel.local", "password": os.environ["INITIAL_PASSWORD"],
    })
    headers["Authorization"] = auth["token"]
    public_key = request("beszel/info")["key"]
    if not public_key.startswith("ssh-ed25519 ") or "\n" in public_key:
        raise ValueError("Unexpected hub public key format")

    # A previous installation attempt could have stopped between the two API calls.
    systems = find("systems", f'host = "{address}"')
    system = systems[0] if systems else request("collections/systems/records", {
        "name": "Umbrel", "host": address, "port": "45876", "users": [auth["record"]["id"]],
    })
    if not find("fingerprints", f'system = "{system["id"]}"'):
        request("collections/fingerprints/records", {
            "system": system["id"], "token": secrets.token_hex(16),
        })
    pending = key.with_suffix(".tmp")
    pending.write_text(public_key + "\n")
    pending.replace(key)


if __name__ == "__main__":
    pair()
