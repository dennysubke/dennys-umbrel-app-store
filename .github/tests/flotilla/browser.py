"""Run Flotilla with a disposable identity and intercept all relay traffic."""
import json
import os
import secrets
import sys
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

local = sys.argv[1] == "localhost"
dashboard = f"https://{sys.argv[1]}"
origin = "http://127.0.0.1:4828" if local else dashboard + ":18281"
expect.set_options(timeout=20000)
subscriptions = set()
errors = []
wasm = []
blocked = []


def relay(ws):
    def receive(packet):
        data = json.loads(packet)
        if data[0] == "REQ":
            subscriptions.add(ws.url)
            ws.send(json.dumps(["EOSE", data[1]]))
        elif data[0] == "EVENT":
            ws.send(json.dumps(["OK", data[1]["id"], True, ""]))

    ws.on_message(receive)


def request(route):
    url = route.request.url
    if url.startswith(origin + "/"):
        route.continue_()
    else:
        blocked.append(urlsplit(url).hostname)
        route.abort()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("TEST_CHROME") if local else None)
    context = browser.new_context(base_url=origin, viewport={"width": 1440, "height": 900})
    client = context.request
    if not local:
        assert client.get("/", max_redirects=0).status in (302, 303, 307, 308, 401, 403)
        assert client.post(dashboard + "/trpc/user.login",
                           data={"password": sys.stdin.read()}, headers={"Origin": dashboard}).ok

    html = client.get("/").text()
    assert "plausible.coracle.social" not in html and "app.flotilla.social" not in html
    assert "MIT License" in client.get("/LICENSE.txt").text()
    assert client.get("/_app/immutable/missing.js").status == 404
    assert client.post("/home", data="test").status == 405
    assert client.get("/manifest.webmanifest").json()["name"] == "Flotilla"
    assert client.get("/icon.png").headers["content-type"] == "image/png"

    context.route_web_socket("**/*", relay)
    context.route("**/*", request)
    page = context.new_page()
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("response", lambda r: wasm.append((r.status, r.headers.get("content-type")))
            if r.url.endswith(".wasm") else None)

    def click(label):
        page.get_by_role("button", name=label, exact=True).first.click()

    page.goto("/")
    assert page.evaluate("window.isSecureContext && !!crypto.subtle")
    expect(page.locator('link[rel="manifest"]')).to_have_attribute("href", "/manifest.webmanifest")
    click("Log in")
    click("More ways to log in")
    expect(page.get_by_text("Log in with Remote Signer", exact=True)).to_be_visible()
    click("Log in with Key")
    page.get_by_placeholder("Your private key").fill(secrets.token_hex(32))
    click("Log in")
    expect(page.get_by_text("Browse spaces", exact=True)).to_be_visible()
    page.wait_for_function("() => Boolean(window.app?.get().repository.repositories?.sqlite)")
    identity = page.evaluate("window.app.get().user.pubkey")
    assert len(identity) == 64 and (200, "application/wasm") in wasm, wasm
    page.get_by_text("Browse spaces", exact=True).click()
    expect(page.get_by_placeholder("Search for spaces...")).to_be_visible()
    click("Add Space")
    page.get_by_text("Join a space", exact=True).first.click()
    expect(page.get_by_text("Invite Link*", exact=True)).to_be_visible()
    assert subscriptions, "Expected Nostr relay subscriptions"
    page.evaluate("window.app.get().repository.pendingWrites()")
    page.goto("/settings/profile")
    expect(page.get_by_text("Signer Status", exact=True)).to_be_visible()
    page.evaluate("window.app.get().repository.pendingWrites()")
    page.reload()
    expect(page.get_by_text("Logged in with private key", exact=True)).to_be_visible()
    assert page.evaluate("window.app.get().user.pubkey") == identity
    assert not {"plausible.coracle.social", "hosting.coracle.social", "dufflepud.coracle.social"}.intersection(blocked), blocked
    assert not errors, errors
    print("Verified HTTPS context, login, SQLite, relay subscriptions, invite form and session restore.")
    browser.close()
