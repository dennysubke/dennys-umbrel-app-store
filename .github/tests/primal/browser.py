"""Exercise the actual Primal client without a personal account or a wallet."""
import json
import os
import sys
import time
from playwright.sync_api import expect, sync_playwright

local = sys.argv[1] == "localhost"
dashboard = f"https://{sys.argv[1]}"
origin = "http://127.0.0.1:4827" if local else dashboard + ":18271"
cache = "wss://cache2.primal.net/v1"
npub = "npub1zyg3zyg3zyg3zyg3zyg3zyg3zyg3zyg3zyg3zyg3zyg3zyg3zygse4sl3h"
expect.set_options(timeout=18000)
methods = set()


def respond(ws):
    def request(packet):
        data = json.loads(packet)
        if data[0] != "REQ" or ws.url != cache:
            return
        sid, params = data[1:3]
        method = params["cache"][0]
        methods.add(method)

        def event(kind, content, event_id="22" * 32):
            ws.send(json.dumps(["EVENT", sid, {
                "id": event_id, "pubkey": "33" * 32, "sig": "44" * 64, "kind": kind,
                "created_at": int(time.time()) - 90, "tags": [],
                "content": content if isinstance(content, str) else json.dumps(content),
            }]))

        if method in ("get_home_feeds", "get_reads_feeds"):
            event(10000100, [{"name": "Trending", "enabled": True, "spec": '{"id":"trending","hours":24}'}])
        elif method == "multi_kind_mega_feed_directive":
            event(0, {"name": "test_author", "display_name": "Test Author"}, "55" * 32)
            event(1, "A local test note for the Umbrel feed")
            event(10000113, {"order_by": "created_at", "elements": ["22" * 32],
                             "since": int(time.time()) - 90, "until": int(time.time()) - 90})
        ws.send(json.dumps(["EOSE", sid]))

    ws.on_message(request)


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("TEST_CHROME") if local else None)
    context = browser.new_context(base_url=origin, viewport={"width": 1440, "height": 900})
    client = context.request
    if not local:
        assert client.get("/", max_redirects=0).status in (302, 303, 307, 308, 401, 403)
        assert client.post(dashboard + "/trpc/user.login",
                           data={"password": sys.stdin.read()}, headers={"Origin": dashboard}).ok

    assert "MIT License" in client.get("/LICENSE.txt").text()
    assert client.get("/assets/missing.js").status == 404
    assert client.post("/home", data="test").status == 405
    assert client.get("/manifest.webmanifest").json()["name"] == "Primal"
    assert client.get("/imageCacheWorker.js").ok
    errors = []
    context.route_web_socket("**/*", respond)
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/")
                  else route.abort())
    page = context.new_page()
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto("/")
    page.wait_for_url("**/home")
    assert page.evaluate("window.isSecureContext")
    expect(page.get_by_text("A local test note for the Umbrel feed").first).to_be_visible()
    assert {"set_primal_protocol", "get_home_feeds", "multi_kind_mega_feed_directive"} <= methods
    page.get_by_role("button", name="Get Started", exact=True).first.click()
    page.get_by_text("Advanced login options").click()
    expect(page.get_by_role("tab", name="Browser Extension")).to_be_visible()
    expect(page.get_by_role("tab", name="Remote Signer")).to_be_visible()
    page.get_by_role("tab", name="Npub Login").click()
    page.get_by_placeholder("npub1...").fill(npub)
    page.get_by_role("dialog").get_by_text("Login", exact=True).last.click()
    expect(page.get_by_placeholder("npub1...")).to_be_hidden()
    # Primal polls for a browser extension four times, 500 ms apart.
    # A late guest fallback must not undo an explicit read-only login.
    page.wait_for_timeout(2400)
    assert page.evaluate("() => [localStorage.loginType, localStorage.pubkey]") == ["npub", "11" * 32]
    page.goto("/settings/network")
    expect(page.get_by_text(cache, exact=True).first).to_be_visible()
    page.reload()
    expect(page.get_by_text("Connected caching service", exact=True)).to_be_visible()
    assert page.evaluate("() => [localStorage.loginType, localStorage.pubkey]") == ["npub", "11" * 32]
    page.goto("/search")
    expect(page.get_by_text("Search kind", exact=True)).to_be_visible()
    assert not errors, errors
    print("Verified guest feed, public-key login, refresh, network settings and search.")
    if not local:
        # Keep the public availability probe separate from the deterministic
        # test. Request only the names of the public default feeds.
        live = browser.new_context(base_url=origin, storage_state={"cookies": context.cookies(), "origins": []})
        probe = live.new_page()
        probe.goto("/LICENSE.txt")
        assert probe.url == origin + "/LICENSE.txt"
        status = probe.evaluate("""url => new Promise(resolve => {
            const ws = new WebSocket(url)
            const done = outcome => { resolve(outcome); ws.close() }
            const timer = setTimeout(() => done("timeout"), 15000)
            ws.onopen = () => ws.send(JSON.stringify(["REQ", "umbrel_guest", {cache: ["get_home_feeds"]}]))
            ws.onerror = () => done("connection error")
            ws.onmessage = event => {
                const [type, id, result] = JSON.parse(event.data)
                if (id === "umbrel_guest" && type === "EVENT" && JSON.parse(result.content).length) {
                    clearTimeout(timer)
                    done("public feed list received")
                }
            }
        })""", cache)
        print("Primal live cache from the local HTTPS origin:", status)
        if status != "public feed list received":
            print("::warning::Public cache unavailable during the independent live check.")
        live.close()
    browser.close()
