"""Use the public proxy and a throwaway news server. No provider account needed."""
import base64
import json
import secrets
import ssl
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

origin, phase, folder = sys.argv[1:]
work = Path(folder)
ctx = ssl.create_default_context(cafile=str(work / "ca.crt")) if origin.startswith("https:") else None
initial = sys.stdin.read().strip()
changed = work / "changed"
if phase == "install":
    changed.write_text(secrets.token_hex(24))
password = initial if phase == "install" else changed.read_text()


def request(path, secret=None, payload=None):
    req = Request(origin + path)
    if secret:
        token = base64.b64encode(("nzbget:" + secret).encode()).decode()
        req.add_header("Authorization", "Basic " + token)
    if payload is not None:
        req.add_header("Content-Type", "application/json")
        req.data = json.dumps(payload).encode()
    with urlopen(req, timeout=10, context=ctx) as response:
        return response.read()


def rpc(method, *args):
    data = json.loads(request("/jsonrpc", password, dict(method=method, params=args, id=1)))
    assert "result" in data, method
    return data["result"]


def denied(secret):
    try:
        request("/jsonrpc/version", secret)
    except HTTPError as exc:
        assert exc.code == 401, exc.code
        return
    raise AssertionError("Unexpected RPC access")


def append(name):
    nzb = (work / "Harbour.nzb").read_bytes()
    assert nzb.startswith(b"<?xml") and b"Harbour/check.txt" in nzb
    article = base64.b64encode(nzb).decode()
    job = rpc("append", name + ".nzb", article, "", 0, False, True, "", 0, "FORCE", False, [])
    assert job > 0, f"NZBGet returned job ID {job}"
    return job


denied(None)
denied("tegbzn6789" if phase == "install" else initial)
assert rpc("version") == "26.3"
assert b"<title>NZBGet</title>" in request("/", password)
assert rpc("configtemplates")
config = {x["Name"]: x["Value"] for x in rpc("loadconfig")}
assert config["AuthorizedIP"] == "" and config["CertCheck"] == "yes"
assert config["DestDir"].endswith("/NZBGet/completed")
assert config["NzbDir"].endswith("/NZBGet/nzb")
if phase == "install":
    assert not rpc("status")["NewsServers"]
    config.update({
        "ControlPassword": changed.read_text(),
        "Server1.Name": "Local test",
        "Server1.Host": "127.0.0.1",
        "Server1.Port": "6791",
        "Server1.Active": "yes",
        "Server1.Level": "0",
        "Server1.Encryption": "no",
        "Server1.Connections": "1",
    })
    assert rpc("saveconfig", [{"Name": k, "Value": v} for k, v in config.items()])
elif phase == "transfer":
    assert len(rpc("status")["NewsServers"]) == 1
    job = append("Harbour")
    assert rpc("listgroups")[0]["Status"] == "PAUSED"
    assert rpc("editqueue", "GroupResume", "", [job])
    for _ in range(90):
        if rpc("history"):
            break
        time.sleep(0.5)
    item = rpc("history")[0]
    assert item["Status"].startswith("SUCCESS/"), item["Status"]
    assert item["DestDir"].endswith("/NZBGet/completed/Harbour")
    append("Next")
elif phase == "restart":
    assert rpc("history")[0]["Name"] == "Harbour"
    queued = rpc("listgroups")
    assert len(queued) == 1 and queued[0]["NZBName"] == "Next" and queued[0]["Status"] == "PAUSED"
else:
    raise ValueError(phase)
print("Verified", phase, flush=True)
