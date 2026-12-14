"""Use an unfunded ephemeral wallet. Never print credentials or payment data."""
import hashlib
from pathlib import Path
import sys
import time

from playwright.sync_api import sync_playwright, expect

domain, phase, folder = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:9741"
files = Path(folder)
install = phase == "install"
initial = (files / "initial").read_text()
changed = (files / "changed").read_text()


def success(response):
    assert response.ok, f"Unexpected response {response.status}"
    return response.json()


def check_icons(page, api):
    root = Path("denny-phoenixd/hooks/branding")
    icons = {"/phoenix-green/" + f.relative_to(root).as_posix(): f
             for f in root.rglob("*") if f.suffix in (".svg", ".png")}
    links = page.locator('link[rel~="icon"], link[rel="apple-touch-icon"]')
    hrefs = set(links.evaluate_all("els => els.map(el => el.getAttribute('href'))"))
    assert {"/phoenix-green/favicon.svg", "/phoenix-green/apple-touch-icon.png"} <= hrefs
    manifest = success(api.get("/manifest.json"))
    sources = {item["src"] for item in manifest["icons"]}
    assert sources and (hrefs | sources) <= icons.keys()
    for path in hrefs | sources | {"/favicon.ico", "/favicon.svg"}:
        expected = icons[path] if path in icons else root / path[1:]
        response = api.get(path)
        assert response.ok and response.headers["content-type"].startswith("image/"), path
        assert response.body() == expected.read_bytes(), path
    print("Verified Phoenix tab, shortcut and home screen icons", flush=True)


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(base_url=origin, locale="en-US")
    api = ctx.request
    for path in ["/", "/api/auth/status", "/api/node/info", "/api/auth/seed", "/ws"]:
        assert api.get(origin + path, max_redirects=0).status in (302, 303, 307, 401, 403)
    assert api.post(base + "/trpc/user.login", data={"password": (files / "owner").read_text()},
                    headers={"Origin": base}).ok
    same = {"Origin": origin}
    status = success(api.get("/api/auth/status"))
    assert status["setupCompleted"] and status["hasPassword"] and not status["authenticated"]
    assert api.get("/api/node/balance").status == 401
    assert api.get("/ws", headers=same).status == 401
    assert api.post("/api/auth/login", headers={"Origin": "https://other.invalid"},
                    data={"password": "untrusted"}).status == 403
    assert api.post("/api/auth/login", headers=same,
                    data={"password": "wrong" if install else initial}).status == 401

    page = ctx.new_page()
    foreign = []
    page.on("request", lambda r: foreign.append(r.resource_type) if
            "/api/" in r.url and not r.url.startswith((origin + "/", "https://mempool.space/",
            "https://api.coingecko.com/")) else None)
    page.on("pageerror", lambda e: print("Browser error", e.name, flush=True))
    page.goto("/", wait_until="domcontentloaded")
    field = page.get_by_placeholder("Password", exact=True).first
    expect(field).to_be_visible(timeout=30000)
    expect(field).to_have_attribute("type", "password")
    expect(field).to_have_attribute("inputmode", "text")
    expect(page.locator("form:has(#search_query) button[type=submit]")).to_have_css(
        "background-color", "rgb(166, 241, 140)")
    with page.expect_websocket(timeout=30000) as event:
        field.fill(initial if install else changed)
        field.press("Enter")
    assert event.value.url == f"wss://{domain}:9741/ws"
    expect(field).not_to_be_visible(timeout=15000)
    assert success(api.get("/api/auth/status"))["authenticated"]
    assert any(c["name"] == "phoenixd_session" and c["secure"] and c["httpOnly"]
               and c["sameSite"] == "Strict" for c in ctx.cookies())
    assert page.evaluate("""() => new Promise(resolve => {
        const ws = new WebSocket('wss://'+location.host+'/ws');
        ws.onopen = () => {ws.close(); resolve(true)};
        ws.onerror = () => resolve(false);
    })""")
    print("Both logins and the local WebSocket work over HTTPS", flush=True)

    for path in ["setup/reset", "auth/remove-password", "docker/containers",
                 "phoenixd/test-connection", "apps-gateway/test", "tailscale/enable"]:
        assert api.post("/api/" + path, data={}, headers=same).status == 403
    assert api.post("/api/auth/seed", data={"password": "wrong"}, headers=same).status == 401
    seed = api.post("/api/auth/seed", data={"password": initial if install else changed}, headers=same)
    assert "no-store" in seed.headers["cache-control"]
    words = success(seed)["seed"]
    assert len(words.split()) == 12
    fingerprint = hashlib.sha256(words.encode()).hexdigest()
    del words, seed
    if install:
        (files / "fingerprint").write_text(fingerprint)
        success(api.post("/api/auth/change-password", data={"currentPassword": initial,
                "newPassword": changed}, headers=same))
        success(api.post("/api/contacts", data={"name": "North",
                "addresses": [{"type": "lightning_address", "address": "north@example.invalid"}]},
                headers=same))
    else:
        assert (files / "fingerprint").read_text() == fingerprint
        assert success(api.get("/api/contacts"))[0]["name"] == "North"
    print("Verified seed access, password protection and storage", flush=True)

    for _ in range(50):
        info = api.get("/api/node/info")
        if info.ok:
            break
        time.sleep(2)
    node = success(info)
    assert node["chain"] == "mainnet" and len(node["nodeId"]) == 66
    assert success(api.get("/api/node/balance"))["balanceSat"] == 0
    assert success(api.get("/api/node/channels")) == []
    # Check the package stylesheet through Umbrel, including the compact dashboard.
    hero = page.locator("main .hero-card:visible")
    expect(hero.locator('a[href$="/receive"] button')).to_have_css(
        "background-color", "rgb(166, 241, 140)", timeout=20000)
    expect(page.locator(".premium-bg").first).to_have_css("background-color", "rgb(14, 18, 20)")
    page.set_viewport_size({"width": 390, "height": 844})
    expect(hero).to_be_visible()
    assert "rgb(11, 48, 38)" in hero.evaluate("el => getComputedStyle(el).backgroundImage")
    page.set_viewport_size({"width": 1280, "height": 720})
    print("Checked Phoenix Green on desktop and mobile", flush=True)
    if install:
        (files / "node").write_text(node["nodeId"])
        invoice = success(api.post("/api/phoenixd/createinvoice", data={"description": "Unpaid CI test",
                          "amountSat": 1000, "expirySeconds": 120}, headers=same))
        assert invoice["serialized"].lower().startswith("lnbc")
    else:
        assert (files / "node").read_text() == node["nodeId"]
    page.goto("/receive", wait_until="domcontentloaded")
    expect(page.locator("main")).to_contain_text("Receive", timeout=25000)
    check_icons(page, api)
    assert not foreign
    print("Connected to the real daemon without transferring funds", flush=True)
    success(api.post("/api/auth/logout", data={}, headers=same))
    assert api.get("/api/node/info").status == 401
    browser.close()
