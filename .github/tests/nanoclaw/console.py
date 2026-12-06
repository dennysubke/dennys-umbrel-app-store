"""Exercise the actual guest through the same authenticated WebSocket as the browser."""
import base64
import json
import re
from pathlib import Path
import socket
import ssl
import sys
import time

from websockets.sync.client import connect

fixture, domain, phase = sys.argv[1:]
fixture = Path(fixture)
password = json.loads((fixture / "details.json").read_text())["credentials"]["password"]
auth = base64.b64encode(f"nanoclaw:{password}".encode()).decode()
context = ssl.create_default_context(cafile=str(fixture / "ca.crt"))


def wait_for_text(ws, target, timeout):
    tail = ""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            frame = ws.recv(timeout=max(1, deadline - time.monotonic()))
        except TimeoutError:
            break
        if frame[:1] == b"0":
            tail = (tail + frame[1:].decode(errors="replace"))[-16000:]
            if "UMBREL_FAILED" in tail:
                break
            if target in tail:
                return
    tail = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", tail)
    raise AssertionError(f"Console did not reach {target!r}. Last output: {tail[-850:]}")


with connect(f"wss://{domain}:4191/console/ws", sock=socket.create_connection(("127.0.0.1", 4191), timeout=12),
             ssl=context, server_hostname=domain, proxy=None,
             additional_headers={"Authorization": f"Basic {auth}"},
             origin=f"https://{domain}:4191", subprotocols=["tty"], open_timeout=20,
             close_timeout=3) as ws:
    ws.send(json.dumps({"AuthToken": "", "columns": 120, "rows": 34}).encode())
    wait_for_text(ws, "Set up NanoClaw", 60)
    ws.send(b"04\r")
    # Use a non-echoed completion marker. Shell echo alone cannot pass the test.
    common = ("test \"$(git rev-parse HEAD)\" = 3307c3e033ef3489705dfa5075553b5452baa7d9 && "
              "node -e \"new (require('better-sqlite3'))(':memory:').close()\" && "
              "docker compose version >/dev/null && systemctl --user show-environment >/dev/null && ")
    if phase == "first":
        command = (common + "NANOCLAW_NO_DIAGNOSTICS=1 bash setup.sh > /tmp/umbrel-bootstrap && "
                   "grep -qx 'STATUS: success' /tmp/umbrel-bootstrap && docker run --name nanoclaw-ci-test busybox:1.37.0 echo runtime-ready && "
                   "printf 'persisted' > ~/nanoclaw-persistence && bin/ncl --help >/dev/null")
    else:
        command = (common + "test \"$(cat ~/nanoclaw-persistence)\" = persisted && "
                   "test \"$(docker logs nanoclaw-ci-test)\" = runtime-ready")
    program = base64.b64encode(Path(__file__).with_name("groups.mjs").read_bytes()).decode()
    command += f" && printf %s '{program}' | base64 -d > .umbrel-check.mjs && node .umbrel-check.mjs {phase}"
    result = " && printf '\\n%s%s\\n' UMBREL_ VERIFIED || printf '\\n%s%s\\n' UMBREL_ FAILED"
    ws.send(("0" + command + result + "\r").encode())
    wait_for_text(ws, "UMBREL_VERIFIED", 480)
    print(f"Verified the NanoClaw guest through the browser console ({phase}).")
