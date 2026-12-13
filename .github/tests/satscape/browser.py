"""Exercise the actual UI on an isolated regtest chain, including via Umbrel HTTPS."""
import json
import os
import subprocess
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

origin = os.environ["SATSCAPE_ORIGIN"]
local = origin == "http://127.0.0.1:18800"
dashboard = origin.rsplit(":", 1)[0]
state = Path(os.environ["RUNNER_TEMP"]) / "satscape-test.json"
install = sys.argv[1] == "install"


def btc(*args):
    cmd = ["./tmp/btc"] if local else [
        "docker", "exec", "satscape-host", "docker", "exec", "bitcoin_app_1",
        "bitcoin-cli", "-datadir=/data/bitcoin", "-regtest", "-rpcconnect=127.0.0.1", "-rpcport=8332"]
    return subprocess.check_output(cmd + list(args), text=True).strip()


assert json.loads(btc("getblockchaininfo"))["chain"] == "regtest"
expect.set_options(timeout=18000)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("TEST_CHROME") if local else None)
    context = browser.new_context(base_url=origin, locale="en-US", reduced_motion="no-preference")
    client = context.request
    if not local:
        for path in ["/", "/api/state", "/api/widget"]:
            assert client.get(path, max_redirects=0).status == 302
        assert client.post(dashboard + "/trpc/user.login", data={"password": "disposable-satscape-host"},
                           headers={"Origin": dashboard}).ok
    errors, external = [], []
    page = context.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: external.append(r.url) if not r.url.startswith(origin + "/") else None)
    page.goto("/")
    expect(page.locator("#sourceText")).to_have_text("Local node")
    expect(page.locator("#mine")).to_be_hidden()
    expect(page.locator("#dock .tile")).to_have_count(10)
    page.wait_for_function("Array.from(document.querySelectorAll('.tile img')).every(i => i.naturalWidth > 0)")
    assert client.get("/server/server.mjs").status == 404
    assert client.get("/api/tx/invalid").status == 404
    assert client.post("/api/state", data={}).status == 405
    node = client.get("/api/state").json()
    assert node["chain"] == "regtest" and (local or node["zmq"]) and node["status"] == "live"
    widget = client.get("/api/widget").json()
    assert widget["type"] == "four-stats" and len(widget["items"]) == 4
    assert widget["items"][2]["text"] == str(node["height"])

    if install:
        txid = btc("-named", "sendtoaddress", "address=" + btc("getnewaddress"), "amount=0.01", "fee_rate=13")
        expect(page.locator("#poolText")).to_have_text("1 TX")
        tx = client.get("/api/tx/" + txid).json()
        assert tx["id"] == txid and tx["rate"] >= 12 and tx["fee"] > 0
        assert client.get("/api/widget").json()["items"][0]["text"] == "1"
    else:
        txid, height = json.loads(state.read_text())
    page.locator("#search").click()
    page.locator("#query").fill(txid)
    page.locator("#results .result").first.click()
    expect(page.locator("#tracking")).to_be_visible()
    if install:
        expect(page.locator("#tracking")).to_contain_text("sat/vB")
        for tile in page.locator("#dock .tile").all():
            name = tile.inner_text()
            tile.click()
            expect(tile).to_have_attribute("aria-current", "true")
            expect(page.locator("#title")).to_have_text(name)
            expect(page.locator("#tracking")).to_contain_text(txid[:7])
        page.locator("#detail").click()
        expect(page.locator(".detail")).to_have_text(txid)
        expect(page.locator("#content")).to_contain_text("Observed in the mempool")
        page.locator("#closeDialog").click()
        btc("generatetoaddress", "1", btc("getnewaddress"))
        height = int(btc("getblockcount"))
        state.write_text(json.dumps([txid, height]))
    expect(page.locator("#tracking")).to_contain_text("Confirmed")
    expect(page.locator("#tracking")).to_contain_text("#" + str(height))
    assert client.get("/api/tx/" + txid).json()["confirmed"] == height
    page.locator("#detail").click()
    expect(page.locator(".detail")).to_have_text(txid)
    expect(page.locator("#content")).to_contain_text("Confirmed in block")
    page.locator("#closeDialog").click()
    page.locator("#block").click()
    expect(page.locator("#results .result")).to_have_count(6)
    page.locator("#results .result").first.click()
    expect(page.locator("#modalHeading")).to_have_text("Block #" + str(height))
    page.locator("#visit").click()
    expect(page.locator("#title")).to_have_text("BlockSpace")
    page.locator("#source").click()
    page.locator("#source-demo").click()
    expect(page.locator("#tracking")).to_be_hidden()
    page.locator("#mine").click()
    expect(page.locator("#banner")).to_be_visible()
    assert client.get("/api/widget").json()["items"][2]["text"] == str(height)
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator("#pause").click()
    expect(page.locator("#pause")).to_have_attribute("aria-label", "Resume animation")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.evaluate("document.querySelector('#view').getContext('2d').getImageData(5,5,1,1).data[3]") == 255
    assert not errors and not external, (errors, external)
    print("Verified local data, tracking, blocks, widget, simulation and mobile layout", sys.argv[1])
    browser.close()
