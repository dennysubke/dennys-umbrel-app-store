"""Exercise the shipped planner in a clean browser profile."""
import json
import sys
from playwright.sync_api import expect, sync_playwright


def exercise(context, origin):
    errors, external = [], []
    page = context.new_page()
    page.set_default_timeout(60000)
    page.on("pageerror", lambda e: errors.append(str(e)))
    context.on("request", lambda r: external.append(r.url) if
               r.url.startswith(("http:", "https:")) and not r.url.startswith(origin + "/") else None)

    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def tab(name):
        page.get_by_role("tab", name=name, exact=True).click()

    def export(label):
        button("Export ▾").click()
        with page.expect_download(timeout=60000) as dl:
            page.locator(".dropdown button").filter(has_text=label).click()
        return dl.value.path()

    page.goto("/", wait_until="networkidle")
    assert page.evaluate("window.isSecureContext && location.origin") == origin
    button("Start a new kitchen").click()
    button("Metric").click()
    button("Open plan").click()
    page.locator(".form select").select_option("eu")
    button("Next: layout →").click()
    page.locator(".layout").filter(has_text="L + island").click()
    button("Next: style →").click()
    page.locator(".stylecard").filter(has_text="Farmhouse").click()
    button("Open in the planner →").click()
    expect(page.locator("svg[aria-label='Floor plan']")).to_be_visible(timeout=60000)
    expect(page.locator(".viewer canvas")).to_be_visible(timeout=60000)
    tab("3D")
    button("Open doors").click()
    png = export("3D image (PNG)").read_bytes()
    assert png.startswith(b"\x89PNG") and len(png) > 5000
    glb = export("3D model (GLB)").read_bytes()
    assert glb[:4] == b"glTF" and int.from_bytes(glb[8:12], "little") == len(glb)
    tab("Elevation")
    expect(page.locator("svg[aria-label='Wall elevation'] .unit").first).to_be_visible()
    page.get_by_title("Design checks").click()
    expect(page.locator(".drawer")).to_contain_text("Design checks")
    button("Close").click()
    title = page.get_by_label("Kitchen name", exact=True)
    title.fill("Island kitchen")
    title.blur()
    expect(page.locator(".save.saved")).to_be_visible()
    page.reload(wait_until="networkidle")
    expect(title).to_have_value("Island kitchen", timeout=60000)
    tab("2D")
    button("Item list").click()
    expect(page.get_by_role("dialog")).to_contain_text("€")
    button("Close").click()
    csv = export("Item list (CSV)").read_text()
    assert len(csv.splitlines()) > 10 and "Line total (EUR)" in csv and "Total (estimate)" in csv
    plan = json.loads(export("OpenPlan3D JSON").read_text())
    assert plan["openplanPrepared"] and plan["openkitchen3d"]["name"] == "Island kitchen"
    project = export("OpenKitchen3D project")
    data = json.loads(project.read_text())
    assert data["name"] == "Island kitchen" and data["kitchen"]["currency"] == "EUR"
    assert len(data["kitchen"]["cabinets"]) == len(plan["openkitchen3d"]["cabinets"]) > 5
    assert data["kitchen"]["style"]["front"] == "sage"
    page.get_by_title("All kitchens").click()
    expect(page.get_by_role("link", name="Island kitchen", exact=True)).to_be_visible()
    page.locator("input[type=file]").set_input_files({
        "name": "island.json", "mimeType": "application/json", "buffer": project.read_bytes()
    })
    expect(title).to_have_value("Island kitchen (imported)", timeout=60000)
    tab("2D")
    assert not errors and not external, (errors, external)
    print("Verified kitchen creation, 2D, 3D, elevations, checks, save/reload, CSV, PNG, GLB, both JSON formats, import and local requests")


if __name__ == "__main__":
    dashboard = "https://" + sys.argv[1]
    origin = dashboard + ":13032"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-proxy-server", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        context = browser.new_context(base_url=origin, locale="en-US", viewport={"width": 1400, "height": 720})
        api = context.request
        for path in ["/", "/inter.woff2", "/favicon.svg"]:
            assert api.get(path, max_redirects=0).status == 302, path
        assert api.post(dashboard + "/trpc/user.login", data={"password": sys.stdin.read().strip()},
                        headers={"Origin": dashboard}).ok
        exercise(context, origin)
        browser.close()
