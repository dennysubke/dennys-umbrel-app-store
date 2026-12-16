"""Exercise a fresh Umbrel install and a second login after container recreation."""
import sys
import time
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

domain, phase = sys.argv[1:]
password, secret = sys.stdin.read().splitlines()
origin = f"https://{domain}:7938"
dashboard = f"https://{domain}"
email = "owner@example.org"
identifier = "umbrel-gps-fixture"
ports = {"osmand": 15055, "gps103": 15001, "gt06": 15023, "teltonika": 15027}

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server", "--enable-unsafe-swiftshader"])
    context = browser.new_context(base_url=origin, locale="en-US")
    client = context.request
    for route in ["/", "/api/server", "/api/users", "/api/socket"]:
        assert client.get(route, max_redirects=0).status == 302, route
    assert client.post(dashboard + "/trpc/user.login", data={"password": password},
                       headers={"Origin": dashboard}).ok
    assert client.get("/api/health").text() == "OK"
    server = client.get("/api/server").json()
    assert server["newServer"] == (phase == "install")
    assert server["version"] == "6.18.1" and not server["geocoderEnabled"]
    if phase == "install":
        first = client.post("/api/users", data={"name": "Owner", "email": email, "password": secret})
        assert first.ok and first.json()["administrator"]
    page = context.new_page()
    # Local mapping UI and data should load independently of public tile services.
    page.route("https://tiles.openfreemap.org/**", lambda route: route.abort())
    page.goto("/", wait_until="domcontentloaded")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    page.locator('input[name="email"]').fill(email)
    page.locator('input[name="password"]').fill(secret)
    page.locator('button[type="submit"]').click()
    expect(page.get_by_placeholder("Search Devices")).to_be_visible(timeout=30000)
    assert client.get("/api/session").json()["administrator"]
    protocols = client.get("/api/protocols").json()
    assert {p["protocol"]: p["port"] for p in protocols if p["transport"] != "DISABLED"} == ports
    if phase == "install":
        device = client.post("/api/devices", data={"name": "Test van", "uniqueId": identifier})
        assert device.ok
        with urlopen(f"http://127.0.0.1:15055/?id={identifier}&lat=51.5&lon=-0.12&timestamp={int(time.time())}", timeout=15) as result:
            assert result.status == 200
    devices = client.get("/api/devices").json()
    assert len(devices) == 1 and devices[0]["uniqueId"] == identifier
    for attempt in range(40):
        positions = client.get("/api/positions").json()
        if positions:
            break
        time.sleep(1)
    assert len(positions) == 1
    point = positions[0]
    assert point["protocol"] == "osmand" and point["deviceId"] == devices[0]["id"]
    assert abs(point["latitude"] - 51.5) < 1e-6 and abs(point["longitude"] + 0.12) < 1e-6
    page.reload(wait_until="domcontentloaded")
    expect(page.get_by_text("Test van", exact=True).first).to_be_visible(timeout=30000)
    # Check that the HTTPS gateway also upgrades the authenticated live socket.
    assert page.evaluate("""positionId => new Promise(resolve => {
        const ws = new WebSocket('/api/socket');
        const timer = setTimeout(() => { ws.close(); resolve(false); }, 15000);
        ws.onmessage = event => {
            const points = JSON.parse(event.data).positions || [];
            if (points.some(p => p.id === positionId)) {
                clearTimeout(timer);
                ws.close();
                resolve(true);
            }
        };
        ws.onerror = () => { clearTimeout(timer); resolve(false); };
    })""", point["id"])
    print("Verified HTTPS login, device, GPS position and WebSocket after", phase)
    browser.close()
