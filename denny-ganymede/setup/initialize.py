"""Provision a fresh admin through Ganymede itself on the database-only network."""
import http.cookiejar
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPCookieProcessor, ProxyHandler, Request

root = Path(os.environ["CONFIG_DIR"])
marker = root / ".umbrel-initialized"
if marker.is_file():
    raise SystemExit(0)

os.umask(0o077)
password = os.environ.pop("INITIAL_PASSWORD")
config = root / "config.json"
if not config.exists():
    # The application merges its current defaults into this file on first boot.
    config.write_text('{"registration_enabled":false}\n')

origin = "http://127.0.0.1:4000"
client = build_opener(ProxyHandler({}), HTTPCookieProcessor(http.cookiejar.CookieJar()))


def auth(path, **values):
    request = Request(origin + "/api/v1/auth/" + path, json.dumps(values).encode(),
                      {"Content-Type": "application/json"})
    with client.open(request, timeout=60) as response:
        result = json.load(response)
        if not result["success"]:
            raise RuntimeError("Account setup failed")
        return result["data"]


api = subprocess.Popen(["./ganymede-api"])
try:
    for _ in range(120):
        if api.poll() is not None:
            raise RuntimeError("Ganymede stopped during setup")
        try:
            with client.open(origin + "/health", timeout=2):
                break
        except URLError:
            time.sleep(1)
    else:
        raise RuntimeError("Timed out waiting for Ganymede")

    try:
        auth("login", username="admin", password="ganymede")
    except HTTPError as error:
        # Resume a setup interrupted after changing the password.
        if error.code != 400:
            raise
    else:
        auth("change-password", old_password="ganymede", new_password=password,
             confirm_new_password=password)
        auth("logout")
    if auth("login", username="admin", password=password)["role"] != "admin":
        raise RuntimeError("Unexpected account role")
    auth("logout")
    marker.touch()
finally:
    api.terminate()
    api.wait(timeout=30)
