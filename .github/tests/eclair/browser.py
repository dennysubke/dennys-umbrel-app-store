"""Use two throwaway Eclair nodes and an isolated Bitcoin Core regtest chain."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

origin = os.environ["ECLAIR_ORIGIN"]
local = origin == "http://127.0.0.1:18800"
dashboard = origin.rsplit(":", 1)[0]
state = Path(os.environ["RUNNER_TEMP"]) / "eclair-state.json"
stage = sys.argv[1]
password = os.environ["DASHBOARD_PASSWORD"]
uri = os.environ["PEER"]
docker = ["docker", "exec", "eclair-host", "docker", "exec"]


def btc(*args):
    cmd = ["./btc"] if local else docker + ["bitcoin_app_1", "bitcoin-cli", "-datadir=/data/bitcoin",
                                           "-regtest", "-rpcconnect=127.0.0.1", "-rpcport=8332"]
    return subprocess.check_output(cmd + ["-rpcwallet=control", *args], text=True).strip()


def peer(*args):
    cmd = ["bash", "fixture/hooks/node/cli"] if local else docker + ["peer", "bash", "/peer/cli"]
    env = dict(os.environ, STATE=str(Path.cwd() / "second"), ECLAIR_API_PORT="38081")
    return json.loads(subprocess.check_output(cmd + list(args), env=env, text=True))


def mine(n):
    btc("generatetoaddress", str(n), btc("getnewaddress"))


def status():
    # Mining a batch can temporarily advance Core ahead of Eclair or its transaction index.
    for _ in range(65):
        record = client.get("/status.json").json()
        assert record.get("network") == "regtest"
        if record["phase"] not in ("lag", "indexing"):
            break
        time.sleep(1)
    assert record["phase"] == "online", record["phase"]
    assert not any(key in json.dumps(record) for key in ["seed.dat", "paymentPreimage", "commitments", password])
    return record["node"]


def until(test, name, seconds=100):
    for _ in range(seconds):
        node = status()
        if test(node):
            page.locator("#refresh").click()
            return node
        time.sleep(1)
    raise AssertionError(name + " timed out, states " + str([c["state"] for c in node["channels"]]))


def select(panel):
    page.locator('[data-panel="' + panel + '"]').click()


def edit(form, **values):
    for key, value in values.items():
        page.locator("#" + form + " [name=" + key + "]").fill(str(value))
    page.locator("#" + form + " button").click()


def approve(result, verify=None):
    expect(page.locator("#auth")).to_be_visible()
    if verify:
        expect(page.locator("#content")).to_contain_text(verify)
    page.locator("#auth input").fill(password)
    page.locator("#approve").click()
    expect(page.locator("#content")).to_contain_text(result, timeout=90000)
    page.locator("#cancel").click()


def post(payload):
    return client.post("/control", data=payload, headers={"Origin": origin, "X-Eclair": "1"})


def mobile():
    for width in [360, 1280]:
        page.set_viewport_size({"width": width, "height": 850})
        for panel in ["overview", "payments", "connections", "system"]:
            select(panel)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), panel


assert json.loads(btc("getblockchaininfo"))["chain"] == "regtest"
assert peer("getinfo")["network"] == "regtest"
expect.set_options(timeout=18000)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("TEST_CHROME") if local else None)
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    if not local:
        for path in ["/", "/status.json"]:
            assert client.get(path, max_redirects=0).status == 302
        assert client.post(dashboard + "/trpc/user.login", data={"password": "disposable-eclair-host"},
                           headers={"Origin": dashboard}).ok
    errors, external = [], []
    page = context.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: external.append(r.url) if not r.url.startswith(origin + "/") else None)
    page.goto("/")
    expect(page.locator("#signal")).to_have_text("Online")
    for path in ["/server.mjs", "/api.token", "/eclair.conf", "/control", "/node_seed.dat"]:
        assert client.get(path).status == 404
    assert client.post("/control", data={"op": "address"},
                       headers={"Origin": "https://example.invalid", "X-Eclair": "1"}).status in [401, 403]
    assert post({"op": "forceclose"}).status == 400
    assert post({"op": "preview", "action": "pay", "invoice": "broken"}).status == 422
    node = status()
    assert node["release"].startswith("0.14.9-")
    select("connections")
    if stage == "install":
        print("Checking protected dashboard, on-chain funding and password confirmation", flush=True)
        page.locator("#deposit").click()
        address = page.locator("#content textarea").input_value()
        assert address.startswith("bcrt1")
        expect(page.locator("#content canvas")).to_be_visible()
        page.locator("#cancel").click()
        btc("-named", "sendtoaddress", "address=" + address, "amount=0.035", "fee_rate=3")
        mine(2)
        until(lambda n: n["confirmed"] == 3500000, "funding")
        token = post({"op": "preview", "action": "connect", "uri": uri}).json()["token"]
        assert post({"op": "confirm", "token": token, "password": "bad"}).status == 422
        time.sleep(2)
        assert post({"op": "confirm", "token": token, "password": password}).status == 422
        assert not status()["channels"]
        assert post({"op": "preview", "action": "close", "channel": "0"*64, "rate": 3}).status == 422
        page.locator("#newpeer").click()
        edit("connect", uri=uri)
        approve("Peer connected", uri)
        until(lambda n: any(p["state"] == "CONNECTED" for p in n["peers"]), "connected")
        print("Opening private channel and updating the fee policy", flush=True)
        page.locator("#newchannel").click()
        edit("open", capacity=1200000, rate=3, budget=5000)
        approve("Channel created", "Private")
        for _ in range(25):
            if json.loads(btc("getrawmempool")):
                break
            time.sleep(1)
        assert json.loads(btc("getrawmempool"))
        mine(10)
        node = until(lambda n: any(c["active"] and c["state"] == "NORMAL" for c in n["channels"]), "open channel")
        channel = node["channels"][0]
        assert channel["capacity"] == 1200000 and not channel["public"]
        page.get_by_text("Edit fees", exact=False).click()
        edit("fees", base=150, ppm=300)
        approve("Relay fees updated", "300 ppm")
        until(lambda n: n["channels"][0]["base"] == 150 and n["channels"][0]["ppm"] == 300, "fees")
        print("Testing outgoing payment, duplicate protection and incoming invoice", flush=True)
        select("payments")
        invoice = peer("createinvoice", "description=Regtest", "amountMsat=62000000")["serialized"]
        assert invoice.startswith("lnbcrt")
        edit("pay", invoice=invoice, fee=5)
        approve("Payment sent", "62005 sat")
        assert peer("getreceivedinfo", "invoice=" + invoice)["status"]["amount"] == 62000000
        edit("pay", invoice=invoice, fee=5)
        expect(page.locator("#content")).to_contain_text("already paid")
        page.locator("#cancel").click()
        page.locator("#invoice [name=hints]").check()
        edit("invoice", amount=12000, description="Lightning test")
        expect(page.locator("#content canvas")).to_be_visible()
        incoming = page.locator("#content textarea").input_value()
        assert incoming.startswith("lnbcrt")
        own = post({"op": "preview", "action": "pay", "invoice": incoming, "fee": 5})
        assert own.status == 422 and "own invoice" in own.json()["error"]
        assert peer("payinvoice", "invoice=" + incoming, "blocking=true")["type"] == "payment-sent"
        expect(page.locator("#content")).to_contain_text("Payment received")
        page.locator("#cancel").click()
        node = until(lambda n: len(n["activity"]) == 2 and n.get("snapshot"), "audit and backup")
        assert sorted(row["msat"] for row in node["activity"]) == [12000000, 62000000]
        expect(page.locator("#history .item")).to_have_count(2)
        state.write_text(json.dumps([node["id"], channel["id"], invoice]))
    else:
        identity, channel_id, invoice = json.loads(state.read_text())
        assert node["id"] == identity and len(node["activity"]) == 2
        assert node["channels"][0]["id"] == channel_id
        assert "already paid" in post({"op": "preview", "action": "pay", "invoice": invoice, "fee": 5}).json()["error"]
        if not any(p["state"] == "CONNECTED" for p in node["peers"]):
            peer("connect", "uri=" + os.environ["NODE_URI"])
        until(lambda n: n["channels"][0]["state"] == "NORMAL", "reconnect")
        print("Verifying identity, payment history and cooperative close after restart", flush=True)
        page.get_by_text("Close channel", exact=True).click()
        edit("close", rate=3)
        approve("Cooperative close requested", channel_id)
        for _ in range(30):
            if json.loads(btc("getrawmempool")):
                break
            time.sleep(1)
        assert json.loads(btc("getrawmempool"))
        mine(12)
        until(lambda n: not n["channels"] or n["channels"][0]["state"] in ["CLOSING", "CLOSED"], "settlement")
        until(lambda n: n["confirmed"] > 3300000, "on-chain return")
    mobile()
    assert not errors and not external, (len(errors), len(external))
    browser.close()
    print("Validated", stage, "and mobile layout", flush=True)
