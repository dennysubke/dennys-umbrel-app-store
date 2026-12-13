"""Initialize Nightingale on isolated loopback, then serve only provisioned data."""
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

HOOKS = Path(__file__).parent
STATE = Path("/state")
MAIN = STATE / "main"
BINARY = Path.cwd() / "n9e"
LOCAL = "http://127.0.0.1:17000"


def command(directory, bind):
    retention = os.environ.get("METRIC_RETENTION", "15d")
    if retention not in ("7d", "15d", "30d", "60d"):
        raise ValueError("Invalid metric retention")
    config = (HOOKS / "config.toml").read_text()
    config = config.replace("@BIND@", bind).replace("@STATE@", str(directory))
    config = config.replace("@RETENTION@", retention).replace("@TOKEN@", secrets.token_hex(32))
    # Keep upstream translations, metric descriptions and notification scripts.
    folder = Path(tempfile.mkdtemp()) / "etc"
    shutil.copytree("etc", folder)
    (folder / "config.toml").write_text(config)
    return [BINARY, "-configs", folder]


def api(method, path, body=None, token=None):
    req = Request(LOCAL + "/api/n9e/" + path, method=method)
    if token:
        req.add_header("Authorization", "Bearer " + token)
    if body is not None:
        req.add_header("Content-Type", "application/json")
        req.data = json.dumps(body).encode()
    with urlopen(req, timeout=15) as result:
        response = json.load(result)
    if response.get("err") != "":
        raise RuntimeError(f"Nightingale rejected {method} {path}")
    return response.get("dat")


def provision(password):
    def login(value):
        return api("POST", "auth/login", {"username": "root", "password": value})["access_token"]

    initial = "root.2020"
    api("PUT", "self/password", {"oldpass": initial, "newpass": password}, login(initial))
    token = login(password)
    site = json.loads(api("GET", "config?key=site_info", token=token))
    site["site_url"] = os.environ["SITE_URL"]
    api("PUT", "config", {"ckey": "site_info", "cval": json.dumps(site)}, token)

    sources = api("GET", "datasource/brief", token=token)
    source = next(s["id"] for s in sources if s["identifier"] == "n9e-embedded-tsdb")
    group = api("GET", "busi-groups", token=token)[0]["id"]
    board = json.loads((HOOKS / "overview.json").read_text())
    for panel in board["panels"]:
        panel["datasourceValue"] = source
    api("POST", f"busi-group/{group}/boards", {
        "name": "Nightingale overview", "ident": "nightingale-overview",
        "configs": json.dumps(board),
    }, token)


def setup():
    password = os.environ.pop("INITIAL_PASSWORD")
    if len(password) < 16:
        raise ValueError("Missing or short Umbrel password")
    # Only a successfully stopped, fully initialized instance is ever promoted.
    # An interrupted install can be retried without touching existing user data.
    with tempfile.TemporaryDirectory(dir=STATE) as stage:
        directory = Path(stage) / "main"
        directory.mkdir()
        server = subprocess.Popen(command(directory, "127.0.0.1"), stdout=subprocess.DEVNULL)
        try:
            for _ in range(240):
                if server.poll() is not None:
                    raise RuntimeError("Nightingale stopped during setup")
                try:
                    with urlopen(LOCAL + "/ping", timeout=2) as reply:
                        if reply.read() == b"pong":
                            break
                except OSError:
                    pass
                time.sleep(0.5)
            else:
                raise TimeoutError("Nightingale setup timed out")
            provision(password)
        finally:
            server.terminate()
            if server.wait(timeout=45) != 0:
                raise RuntimeError("Nightingale setup did not stop cleanly")
        directory.rename(MAIN)


def check_database():
    # Upstream creates its public default account on a missing or empty database.
    with sqlite3.connect(f"file:{MAIN}/n9e.db?mode=ro", uri=True) as db:
        if not db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            raise RuntimeError("Incomplete database. Restore the entire Nightingale backup.")


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1] == "setup":
        STATE.chmod(0o700)
        if not MAIN.exists():
            setup()
        check_database()
    elif sys.argv[1] == "serve":
        check_database()
        os.execv(BINARY, command(MAIN, "0.0.0.0"))
    else:
        raise SystemExit("Expected setup or serve")
