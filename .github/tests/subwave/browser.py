"""Exercise the actual Umbrel login and the SUB/WAVE wizard on a disposable station."""
from base64 import b64encode
import re
import sys
import time

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
base = f"https://{domain}"
origin = f"{base}:28385"
owner, admin = (sys.stdin.readline().strip() for _ in range(2))
headers = {"Authorization": "Basic " + b64encode(f"admin:{admin}".encode()).decode()}
expect.set_options(timeout=30000)
station = "Harbour Studio"

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ["/", "/onboarding", "/api/health", "/stream.mp3", "/admin"]:
        response = api.get(path, max_redirects=0, timeout=10000)
        assert response.status in (301, 302, 303, 307, 308) and "/app-auth" in response.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    assert api.get("/api/health").ok
    assert api.get("/api/listener-auth/").status == 404
    assert api.get("/api/admin-auth").status == 401
    assert api.get("/api/admin-auth", headers=headers).status == 204
    print("Both authentication layers verified")
    page = context.new_page()
    page.goto("/", wait_until="domcontentloaded")
    if phase == "create":
        expect(page).to_have_url(re.compile(r"/onboarding"))
        page.get_by_placeholder("username", exact=True).fill("admin")
        page.get_by_placeholder("password", exact=True).fill(admin)
        page.locator('button[type="submit"]').click()
        expect(page.locator("h1").first).to_contain_text("1 of")
        print("First launch opened the setup wizard and accepted the Umbrel password")
        # Use the built-in synthetic library. No hosted model or account needed.
        result = api.post("/api/onboarding/save", headers=headers, data={
            "station": station,
            "music": {"mode": "router", "merge": False, "sources": [{"plugin": "mock", "config": {}}]},
        }, timeout=60000)
        assert result.ok and result.json()["ok"], f"Demo library setup failed ({result.status})"
    status = api.get("/api/onboarding/status").json()
    assert not status["needsSetup"] and status["musicMode"] == "router"
    assert api.get("/api/settings", headers=headers).json()["values"]["station"] == station
    print("Demo library and station name verified")
    page.goto("/listen", wait_until="domcontentloaded")
    assert api.get("/admin").ok
    # Read a real chunk from the live response, then close it, never buffer an entire radio stream.
    for attempt in range(20):
        data = page.evaluate("""async () => {
          const aborter = new AbortController()
          const timer = setTimeout(()=>aborter.abort(), 7000)
          try {
            const res = await fetch('/stream.mp3', {signal: aborter.signal})
            const mime = res.headers.get('content-type') || ''
            if (!res.ok || !mime.includes('audio/mpeg')) return [res.status, mime, 0]
            const reader = res.body.getReader()
            let size = 0
            while (size < 8192) {
              const {value, done} = await reader.read()
              if (done) break
              size += value.byteLength
            }
            return [res.status, mime, size]
          } catch { return [0, 'waiting', 0] }
          finally { clearTimeout(timer); aborter.abort() }
        }""")
        if data[2] >= 8192:
            break
        time.sleep(3)
    assert data[2] >= 8192, data
    print("Live audio through Umbrel over HTTPS", data)
    browser.close()
