"""Use the Umbrel gateway, the generated Dreeve password and a synthetic GPX track."""
import sys

from playwright.sync_api import expect, sync_playwright


domain, phase = sys.argv[1:]
base = "https://" + domain
origin = base + ":28394"
owner, password = (sys.stdin.readline().strip() for _ in range(2))
track = b"""<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="CI" xmlns="http://www.topografix.com/GPX/1/1">
  <trk><name>Orchard Circuit</name><type>running</type><trkseg>
    <trkpt lat="50.90" lon="3.40"><ele>20</ele><time>2026-03-16T08:00:00Z</time></trkpt>
    <trkpt lat="50.91" lon="3.40"><ele>30</ele><time>2026-03-16T08:06:00Z</time></trkpt>
    <trkpt lat="50.91" lon="3.41"><ele>25</ele><time>2026-03-16T08:10:00Z</time></trkpt>
    <trkpt lat="50.90" lon="3.41"><ele>22</ele><time>2026-03-16T08:16:00Z</time></trkpt>
    <trkpt lat="50.90" lon="3.40"><ele>20</ele><time>2026-03-16T08:20:00Z</time></trkpt>
  </trkseg></trk>
</gpx>"""

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--no-proxy-server"])
    context = browser.new_context(base_url=origin, locale="en-US")
    api = context.request
    for path in ("/", "/admin/login", "/admin/upload", "/dashboard", "/files/test.gpx"):
        r = api.get(path, max_redirects=0)
        assert r.status in (301, 302, 303, 307, 308) and "/app-auth" in r.headers["location"], path
    assert api.post(base + "/trpc/user.login", data={"password": owner}, headers={"Origin": base}).ok
    page = context.new_page()
    page.set_default_timeout(30000)
    page.goto("/", wait_until="domcontentloaded")
    if phase == "restart":
        expect(page.locator("body")).to_contain_text("Orchard Circuit")
        page.goto("/admin/upload", wait_until="domcontentloaded")
    expect(page.locator("#username")).to_be_visible()
    page.fill("#username", "admin")
    page.fill("#password", password)
    page.click("form button[type=submit]")
    if phase == "install":
        page.fill("#firstName", "Jamie")
        page.fill("#lastName", "Brooks")
        page.fill("#birthday", "1992-03-16")
        page.click("form button[type=submit]")
        page.wait_for_url("**/admin/settings/general")
        page.goto("/admin/upload", wait_until="domcontentloaded")
        page.set_input_files("#file-input", {"name": "orchard.gpx", "mimeType": "application/gpx+xml", "buffer": track})
        page.click("#upload-btn")
        expect(page.locator("#file-count")).to_contain_text("uploaded")
        print("Saved profile and uploaded a GPX track through the browser")
    else:
        expect(page.locator("#file-input")).to_be_attached()
        page.goto("/admin/settings/general", wait_until="domcontentloaded")
        expect(page.locator("#firstName")).to_have_value("Jamie")
        print("Dashboard, profile and administrator credentials survived a restart")
    browser.close()
