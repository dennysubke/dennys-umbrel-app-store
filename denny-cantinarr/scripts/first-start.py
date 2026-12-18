"""Complete Cantinarr setup inside an isolated container with only loopback."""
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.error import URLError
from urllib.request import Request, urlopen


def auth(path, body=None, token=None):
    request = Request("http://127.0.0.1:8585/api/auth/" + path)
    if body is not None:
        request.add_header("Content-Type", "application/json")
        request.data = json.dumps(body).encode()
    if token:
        request.add_header("Authorization", "Bearer " + token)
    with urlopen(request, timeout=10) as response:
        return json.load(response)


def setup():
    os.umask(0o077)
    password = os.environ.pop("INITIAL_PASSWORD")
    config = Path("/config")
    marker = config / ".umbrel-initialized"
    database = config / "cantinarr.db"
    key = config / "encryption.key"
    if database.exists() and not (key.is_file() and key.stat().st_size):
        raise SystemExit("Missing encryption key. Restore the complete Cantinarr backup.")
    if marker.exists():
        if not (database.is_file() and database.stat().st_size):
            raise SystemExit("Missing database. Restore the complete Cantinarr backup.")
        return

    # Only the supported setup API writes accounts. Never reset a restored password.
    server = subprocess.Popen(["cantinarr"])
    try:
        for _ in range(120):
            if server.poll() is not None:
                raise SystemExit("Cantinarr exited before setup.")
            try:
                status = auth("status")
                break
            except URLError:
                time.sleep(0.5)
        else:
            raise SystemExit("Timed out waiting for Cantinarr.")
        if status["needs_setup"]:
            session = auth("setup", {"username": "admin", "password": password,
                                     "device_name": "Umbrel setup"})
            if session["user"]["role"] != "admin":
                raise SystemExit("Initial administrator creation failed.")
            auth("logout", {}, session["access_token"])
        if auth("status")["needs_setup"] is not False:
            raise SystemExit("Cantinarr setup is incomplete.")
    finally:
        server.terminate()
        server.wait(timeout=10)
    marker.touch()


if __name__ == "__main__":
    setup()
