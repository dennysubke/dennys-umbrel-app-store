"""Exercise the actual UI on an isolated regtest chain, including via Umbrel HTTPS."""
import json
import os
import subprocess
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

origin = os.environ["STREET_ORIGIN"]
local = origin == "http://127.0.0.1:18800"
dashboard = origin.rsplit(":", 1)[0]
state = Path(os.environ["RUNNER_TEMP"]) / "street-test.json"
install = sys.argv[1] == "install"


def btc(*args):
    cmd = ["./tmp/btc"] if local else [
        "docker", "exec", "street-host", "docker", "exec", "bitcoin_app_1",
        "bitcoin-cli", "-datadir=/data/bitcoin", "-regtest", "-rpcconnect=127.0.0.1", "-rpcport=8332"]
    return subprocess.check_output(cmd + list(args), text=True).strip()


assert json.loads(btc("getblockchaininfo"))["chain"] == "regtest"
expect.set_options(timeout=18000)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("TEST_CHROME") if local else None)
    context = browser.new_context(base_url=origin, locale="en-US", reduced_motion="no-preference")
    client = context.request
    if not local:
        for path in ["/", "/api/street", "/api/widget"]:
            assert client.get(path, max_redirects=0).status == 302
        assert client.post(dashboard + "/trpc/user.login", data={"password": "disposable-street-host"},
                           headers={"Origin": dashboard}).ok
    errors, external = [], []
    page = context.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: external.append(r.url) if not r.url.startswith(origin + "/") else None)
    page.goto("/")
    expect(page.locator("#connection")).to_have_text("Live")
    expect(page.locator("#network")).to_have_text("Regtest")
    expect(page.locator("#transport")).to_have_text("RPC + ZMQ")
    assert client.get("/server.mjs").status == 404
    assert client.get("/api/tx/invalid").status == 404
    assert client.post("/api/street", data={}).status == 405
    assert client.get("/assets/LICENSE").ok
    assert client.get("/api/widget").json()["type"] == "four-stats"
    if install:
        txid = btc("-named", "sendtoaddress", "address=" + btc("getnewaddress"), "amount=0.01", "fee_rate=13")
        expect(page.locator('[data-key="' + txid + '"]')).to_be_visible()
        tx = client.get("/api/tx/" + txid).json()
        assert tx["id"] == txid and tx["rate"] >= 12 and tx["fee"] > 0
        assert client.get("/api/widget").json()["items"][0]["text"] != "0"
        page.locator('[data-key="' + txid + '"]').click()
        expect(page.locator("#content")).to_contain_text("In your mempool")
        page.locator("#close").click()
        page.locator("#query").fill(txid)
        page.locator("#query").press("Enter")
        expect(page.locator("#content code")).to_have_text(txid)
        # A dialog's queued close event must not cancel the next search.
        # Close and reopen within the same turn, before the next animation frame.
        page.evaluate("""() => {
            document.querySelector('#close').click()
            document.querySelector('#search').requestSubmit()
        }""")
        expect(page.locator("#content code")).to_have_text(txid)
        btc("generatetoaddress", "1", btc("getnewaddress"))
        height = int(btc("getblockcount"))
        expect(page.locator("#message")).to_contain_text("departed")
        expect(page.locator("#content")).to_contain_text("Confirmed in block")
        page.locator("#close").click()
        state.write_text(json.dumps([txid, height]))
    else:
        txid, height = json.loads(state.read_text())
        page.locator("#query").fill(txid)
        page.locator("#query").press("Enter")
        expect(page.locator("#content")).to_contain_text("Confirmed in block")
        page.locator("#close").click()
    assert client.get("/api/tx/" + txid).json()["confirmed"] == height
    page.locator("#blocks").click()
    expect(page.locator("#feed .row")).to_have_count(6)
    page.locator("#feed .row").first.click()
    expect(page.locator("#heading")).to_have_text(f"Block #{height:,}")
    page.locator("#close").click()
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator("#expand").click()
    page.locator("#pause").click()
    expect(page.locator("#pause")).to_have_attribute("aria-label", "Resume animation")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.evaluate("document.querySelector('#street').getContext('2d').getImageData(5,5,1,1).data[3]") == 255
    assert not errors and not external, (errors, external)
    print("Verified local-only assets, live API, transaction confirmation, mobile layout and blocks", sys.argv[1])
    browser.close()
