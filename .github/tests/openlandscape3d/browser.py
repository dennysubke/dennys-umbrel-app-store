"""Use the distributed planner in a clean Chromium profile."""
import json
import sys
from playwright.sync_api import expect, sync_playwright


def exercise(context, origin):
    errors, external = [], []
    page = context.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: external.append(r.url) if
            r.url.startswith(("http:", "https:")) and not r.url.startswith(origin + "/") else None)

    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def export(label):
        button("Export ▾").click()
        with page.expect_download(timeout=60000) as dl:
            button(label).click()
        return dl.value.path()

    page.goto("/", wait_until="networkidle")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    expect(page.get_by_role("button", name="Allow analytics")).to_have_count(0)
    button("Open the Northeast back yard sample").click()
    expect(page.locator("svg[aria-label^='Site plan']")).to_be_visible(timeout=30000)
    title = page.get_by_label("Site name", exact=True)
    title.fill("Orchard garden")
    title.blur()
    page.get_by_role("radio", name="10", exact=True).click()
    page.locator(".month input").fill("10")
    expect(page.locator(".save.saved")).to_be_visible()
    page.reload(wait_until="networkidle")
    expect(title).to_have_value("Orchard garden")
    expect(page.locator(".month input")).to_have_value("10")
    page.get_by_role("tab", name="3D", exact=True).click()
    expect(page.locator(".viewer canvas")).to_be_visible(timeout=30000)
    png = export("3D image (PNG)").read_bytes()
    assert png.startswith(b"\x89PNG") and len(png) > 5000
    button("Schedules").click()
    page.get_by_role("tab", name="Bloom calendar").click()
    expect(page.get_by_text("Plants in bloom", exact=True)).to_be_visible()
    button("Close").click()
    assert len(export("Plant schedule (CSV)").read_text().splitlines()) > 10
    plan = json.loads(export("OpenPlan3D JSON").read_text())
    assert plan["openplanPrepared"] and plan["openlandscape3d"]["name"] == "Orchard garden"
    project = export("OpenLandscape3D project file")
    data = json.loads(project.read_text())
    assert data["name"] == "Orchard garden" and data["scenario"]["year"] == 10
    assert len(data["plants"]) > 100 and data["areas"]
    page.get_by_role("link", name="All sites").click()
    expect(page.get_by_role("link", name="Open Orchard garden")).to_be_visible()
    # Dismiss the replacement prompt so the import must create a second copy.
    page.once("dialog", lambda d: d.dismiss())
    page.locator("#import-file").set_input_files({
        "name": "garden.json", "mimeType": "application/json", "buffer": project.read_bytes()
    })
    expect(title).to_have_value("Orchard garden (imported)")
    assert not errors and not external, (errors, external)
    print("Verified 2D and 3D views, save/reload, bloom calendar, CSV, PNG, both JSON formats, import and local requests")


if __name__ == "__main__":
    dashboard = "https://" + sys.argv[1]
    origin = dashboard + ":13031"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1500, "height": 760})
        api = context.request
        for path in ["/", "/manifest.webmanifest", "/favicon.svg"]:
            assert api.get(path, max_redirects=0).status == 302, path
        assert api.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read().strip()},
                        headers={"Origin": dashboard}).ok
        exercise(context, origin)
        browser.close()
